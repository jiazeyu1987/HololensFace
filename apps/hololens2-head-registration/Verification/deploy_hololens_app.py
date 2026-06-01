#!/usr/bin/env python
"""Fail-fast HoloLens Device Portal deploy and launch wrapper."""

from __future__ import annotations

import argparse
import base64
from dataclasses import dataclass
import json
import math
import os
from pathlib import Path
import ssl
import sys
from typing import Any
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode, urlparse
from urllib.request import (
    HTTPPasswordMgrWithDefaultRealm,
    HTTPBasicAuthHandler,
    HTTPSHandler,
    Request,
    build_opener,
)


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_PACKAGE = ROOT / "UnityClientBuild" / "AppPackages" / "MarkerlessHeadRegistration.appxbundle"
PACKAGE_SUFFIXES = (".appxbundle", ".msixbundle", ".appx", ".msix")
PACKAGE_ARCHITECTURES = {"x86", "x64", "arm", "arm64", "neutral"}


class DevicePortalDeployError(RuntimeError):
    """Raised when HoloLens deployment or app launch cannot produce required evidence."""


@dataclass(frozen=True)
class DevicePortalResponse:
    status_code: int
    json_body: Any | None = None
    text: str = ""


@dataclass(frozen=True)
class DevicePortalDeployConfig:
    portal_url: str
    username: str
    password: str
    package_path: Path
    package_family_name: str
    app_id: str
    process_image_name: str
    install_poll_count: int = 20
    timeout_seconds: float = 30.0


@dataclass(frozen=True)
class HoloLensDeployConfig:
    device_portal_url: str
    username: str
    password: str
    package_path: Path
    package_family_name: str
    app_id: str
    process_image_name: str
    install_poll_count: int = 20
    timeout_seconds: float = 30.0


@dataclass(frozen=True)
class DevicePortalDeployRecord:
    portal_url: str
    package_path: Path
    package_family_name: str
    package_full_name: str
    app_id: str
    process_image_name: str
    process_id: int
    installed: bool
    launched: bool
    running: bool

    def to_dict(self) -> dict[str, Any]:
        return {
            "portal_url": self.portal_url,
            "package_path": self.package_path.as_posix(),
            "package_family_name": self.package_family_name,
            "package_full_name": self.package_full_name,
            "app_id": self.app_id,
            "process_image_name": self.process_image_name,
            "process_id": self.process_id,
            "installed": self.installed,
            "launched": self.launched,
            "running": self.running,
        }


class DevicePortalHttpClient:
    def __init__(self, portal_url: str, username: str, password: str, *, timeout_seconds: float) -> None:
        self.portal_url = portal_url.rstrip("/")
        self.timeout_seconds = timeout_seconds
        password_mgr = HTTPPasswordMgrWithDefaultRealm()
        password_mgr.add_password(None, self.portal_url, username, password)
        auth_handler = HTTPBasicAuthHandler(password_mgr)
        https_handler = HTTPSHandler(context=ssl.create_default_context())
        self._opener = build_opener(auth_handler, https_handler)

    def post_package(self, path: str, query: dict[str, str], package_path: Path) -> DevicePortalResponse:
        boundary = "----DrMaHoloLensDevicePortalBoundary"
        content_type = f"multipart/form-data; boundary={boundary}"
        body = _multipart_file_body(boundary, "package", package_path)
        return self._request(
            "POST",
            path,
            query=query,
            body=body,
            headers={"Content-Type": content_type},
        )

    def get(self, path: str) -> DevicePortalResponse:
        return self._request("GET", path)

    def post(self, path: str, query: dict[str, str]) -> DevicePortalResponse:
        return self._request("POST", path, query=query)

    def _request(
        self,
        method: str,
        path: str,
        *,
        query: dict[str, str] | None = None,
        body: bytes | None = None,
        headers: dict[str, str] | None = None,
    ) -> DevicePortalResponse:
        query_text = f"?{urlencode(query)}" if query else ""
        url = f"{self.portal_url}{path}{query_text}"
        request = Request(url, data=body, headers=headers or {}, method=method)
        try:
            with self._opener.open(request, timeout=self.timeout_seconds) as response:
                raw = response.read()
                return DevicePortalResponse(
                    status_code=response.status,
                    json_body=_decode_json(raw),
                    text=raw.decode("utf-8", errors="replace"),
                )
        except HTTPError as exc:
            raw = exc.read()
            return DevicePortalResponse(
                status_code=exc.code,
                json_body=_decode_json(raw),
                text=raw.decode("utf-8", errors="replace"),
            )
        except URLError as exc:
            raise DevicePortalDeployError(f"Device Portal request failed: {exc.reason}") from exc


def run_deploy(
    config: DevicePortalDeployConfig | HoloLensDeployConfig,
    *,
    portal_client: object | None = None,
) -> DevicePortalDeployRecord:
    normalized = _normalize_config(config)
    client = portal_client or DevicePortalHttpClient(
        normalized.portal_url,
        normalized.username,
        normalized.password,
        timeout_seconds=normalized.timeout_seconds,
    )
    upload = client.post_package(
        "/api/app/packagemanager/package",
        {"package": normalized.package_path.name},
        normalized.package_path,
    )
    if upload.status_code != 200:
        raise DevicePortalDeployError(f"Device Portal package upload failed with status {upload.status_code}")
    _wait_for_install_state(client, normalized.install_poll_count)
    installed_package = _require_installed_package(client, normalized.package_family_name)
    launch = client.post(
        "/api/taskmanager/app",
        {
            "appid": _hex64(normalized.app_id),
            "package": _hex64(installed_package["PackageFullName"]),
        },
    )
    if launch.status_code != 200:
        raise DevicePortalDeployError(f"Device Portal app launch failed with status {launch.status_code}")
    process_id = _require_running_process(client, normalized.process_image_name)
    return DevicePortalDeployRecord(
        portal_url=normalized.portal_url,
        package_path=normalized.package_path,
        package_family_name=normalized.package_family_name,
        package_full_name=installed_package["PackageFullName"],
        app_id=normalized.app_id,
        process_image_name=normalized.process_image_name,
        process_id=process_id,
        installed=True,
        launched=True,
        running=True,
    )


def deploy_and_start_app(
    config: DevicePortalDeployConfig | HoloLensDeployConfig,
    *,
    portal_client: object | None = None,
) -> DevicePortalDeployRecord:
    return run_deploy(config, portal_client=portal_client)


def validate_deploy_config(config: DevicePortalDeployConfig | HoloLensDeployConfig) -> DevicePortalDeployConfig:
    return _normalize_config(config)


def _normalize_config(config: DevicePortalDeployConfig | HoloLensDeployConfig) -> DevicePortalDeployConfig:
    if isinstance(config, HoloLensDeployConfig):
        portal_url_value = config.device_portal_url
        portal_label = "device_portal_url"
    else:
        portal_url_value = config.portal_url
        portal_label = "portal_url"
    portal_url = _required_portal_url(portal_url_value, portal_label)
    username = _required_text(config.username, "username")
    password = _required_text(config.password, "password")
    package_path = Path(config.package_path)
    if not package_path.is_file():
        raise DevicePortalDeployError(f"package_path file is required: {package_path}")
    if package_path.suffix.lower() not in PACKAGE_SUFFIXES:
        raise DevicePortalDeployError(f"package_path must be a UWP app package: {package_path}")
    package_family_name = _required_text(config.package_family_name, "package_family_name")
    app_id = _required_text(config.app_id, "app_id")
    process_image_name = _required_text(config.process_image_name, "process_image_name")
    install_poll_count = _positive_integer(config.install_poll_count, "install_poll_count")
    timeout_seconds = _positive_number(config.timeout_seconds, "timeout_seconds")
    return DevicePortalDeployConfig(
        portal_url=portal_url,
        username=username,
        password=password,
        package_path=package_path,
        package_family_name=package_family_name,
        app_id=app_id,
        process_image_name=process_image_name,
        install_poll_count=install_poll_count,
        timeout_seconds=timeout_seconds,
    )


def _wait_for_install_state(client: object, install_poll_count: int) -> None:
    for _ in range(install_poll_count):
        response = client.get("/api/app/packagemanager/state")
        if response.status_code == 204:
            continue
        if response.status_code == 200:
            _require_install_state_accepted(response)
            return
        raise DevicePortalDeployError(f"Device Portal install state failed with status {response.status_code}")
    raise DevicePortalDeployError("Device Portal install state did not complete")


def _require_install_state_accepted(response: object) -> None:
    body = _response_json(response)
    if body is None:
        return
    if not isinstance(body, dict):
        raise DevicePortalDeployError("Device Portal install state evidence must be an object")
    if body.get("Success") is False:
        reason = body.get("Reason") or body.get("Message") or "reported failure"
        raise DevicePortalDeployError(f"Device Portal install state failed: {reason}")
    status = body.get("Status") or body.get("status") or body.get("Deployment")
    if isinstance(status, str) and status.strip().lower() in {"failed", "error", "aborted", "canceled", "cancelled"}:
        raise DevicePortalDeployError(f"Device Portal install state failed: {status}")


def _require_installed_package(client: object, package_family_name: str) -> dict[str, str]:
    response = client.get("/api/app/packagemanager/packages")
    if response.status_code != 200:
        raise DevicePortalDeployError(f"Device Portal package query failed with status {response.status_code}")
    body = _response_json(response)
    if not isinstance(body, dict):
        raise DevicePortalDeployError("Device Portal installed package evidence is required")
    packages = body.get("InstalledPackages")
    if not isinstance(packages, list):
        raise DevicePortalDeployError("Device Portal installed package list is required")
    for item in packages:
        package = _package_record(item)
        if package["PackageFamilyName"] == package_family_name:
            if not package_full_name_matches_family(package["PackageFullName"], package_family_name):
                raise DevicePortalDeployError("PackageFullName must match PackageFamilyName")
            return package
    raise DevicePortalDeployError(f"installed package is required: {package_family_name}")


def _package_record(item: object) -> dict[str, str]:
    if not isinstance(item, dict):
        raise DevicePortalDeployError("Device Portal package record must be an object")
    package_family_name = _required_text(item.get("PackageFamilyName"), "PackageFamilyName")
    package_full_name = _required_text(item.get("PackageFullName"), "PackageFullName")
    return {"PackageFamilyName": package_family_name, "PackageFullName": package_full_name}


def _require_running_process(client: object, process_image_name: str) -> int:
    response = client.get("/api/resourcemanager/processes")
    if response.status_code != 200:
        raise DevicePortalDeployError(f"Device Portal running process query failed with status {response.status_code}")
    body = _response_json(response)
    if not isinstance(body, dict):
        raise DevicePortalDeployError("Device Portal running process evidence is required")
    processes = body.get("Processes")
    if not isinstance(processes, list):
        raise DevicePortalDeployError("Device Portal running process list is required")
    for item in processes:
        if not isinstance(item, dict):
            continue
        if item.get("ImageName") == process_image_name:
            return _process_id(item.get("ProcessId"))
    raise DevicePortalDeployError(f"running process is required: {process_image_name}")


def _process_id(value: object) -> int:
    if isinstance(value, bool) or not isinstance(value, int) or value <= 0:
        raise DevicePortalDeployError("Device Portal running process ProcessId must be positive")
    return value


def package_full_name_matches_family(package_full_name: str, package_family_name: str) -> bool:
    full_name = _required_text(package_full_name, "PackageFullName")
    family_name = _required_text(package_family_name, "PackageFamilyName")
    if "_" not in family_name:
        return False
    package_name, publisher_id = family_name.rsplit("_", 1)
    if not package_name or not publisher_id:
        return False
    prefix = f"{package_name}_"
    suffix = f"_{publisher_id}"
    if not full_name.startswith(prefix) or not full_name.endswith(suffix):
        return False
    middle = full_name[len(prefix) : -len(suffix)]
    parts = middle.split("_")
    if len(parts) != 3:
        return False
    version, architecture, resource_id = parts
    return _valid_package_version(version) and architecture.lower() in PACKAGE_ARCHITECTURES and resource_id == resource_id.strip()


def _valid_package_version(value: str) -> bool:
    parts = value.split(".")
    return len(parts) == 4 and all(_valid_package_version_part(part) for part in parts)


def _valid_package_version_part(value: str) -> bool:
    return value.isdigit() and 0 <= int(value) <= 65535


def _hex64(value: str) -> str:
    text = _required_text(value, "hex64 source")
    return base64.b64encode(text.encode("utf-8")).decode("ascii")


def hex64_encode(value: str) -> str:
    return _hex64(value)


HoloLensDeployError = DevicePortalDeployError


def _response_json(response: object) -> Any | None:
    body = getattr(response, "json_body", None)
    if body is not None:
        return body
    json_method = getattr(response, "json", None)
    if callable(json_method):
        return json_method()
    return None


def _multipart_file_body(boundary: str, field_name: str, file_path: Path) -> bytes:
    file_name = file_path.name
    return b"".join(
        (
            f"--{boundary}\r\n".encode("ascii"),
            f'Content-Disposition: form-data; name="{field_name}"; filename="{file_name}"\r\n'.encode("utf-8"),
            b"Content-Type: application/octet-stream\r\n\r\n",
            file_path.read_bytes(),
            b"\r\n",
            f"--{boundary}--\r\n".encode("ascii"),
        )
    )


def _decode_json(raw: bytes) -> Any | None:
    if not raw:
        return None
    try:
        return json.loads(raw.decode("utf-8"))
    except json.JSONDecodeError:
        return None


def _required_portal_url(value: object, label: str) -> str:
    text = _required_text(value, label).rstrip("/")
    parsed = urlparse(text)
    if parsed.scheme not in {"http", "https"} or not parsed.netloc:
        raise DevicePortalDeployError(f"{label} must be an http or https URL")
    return text


def _required_text(value: object, label: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise DevicePortalDeployError(f"{label} is required")
    return value.strip()


def _positive_integer(value: object, label: str) -> int:
    if isinstance(value, bool) or not isinstance(value, int):
        raise DevicePortalDeployError(f"{label} must be an integer")
    if value <= 0:
        raise DevicePortalDeployError(f"{label} must be positive")
    return value


def _positive_number(value: object, label: str) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise DevicePortalDeployError(f"{label} must be numeric")
    number = float(value)
    if not math.isfinite(number) or number <= 0.0:
        raise DevicePortalDeployError(f"{label} must be positive")
    return number


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Deploy and launch the HoloLens registration app through Device Portal.")
    parser.add_argument("--portal-url", required=True, help="HoloLens Device Portal URL, including scheme.")
    parser.add_argument("--portal-user", required=True, help="Device Portal username.")
    parser.add_argument("--portal-password-env", required=True, help="Environment variable containing the Device Portal password.")
    parser.add_argument("--package", default=str(DEFAULT_PACKAGE), help="Deployable UWP app package path.")
    parser.add_argument("--package-family", required=True, help="Expected installed PackageFamilyName.")
    parser.add_argument("--app-id", required=True, help="UWP app ID/PRAID to launch.")
    parser.add_argument("--process-image-name", required=True, help="Expected running process ImageName after launch.")
    parser.add_argument("--install-polls", default=20, type=int, help="Number of install-state poll attempts.")
    parser.add_argument("--timeout", default=30.0, type=float, help="Device Portal request timeout in seconds.")
    args = parser.parse_args(argv)
    password = os.environ.get(args.portal_password_env, "")
    try:
        record = run_deploy(
            DevicePortalDeployConfig(
                portal_url=args.portal_url,
                username=args.portal_user,
                password=password,
                package_path=Path(args.package),
                package_family_name=args.package_family,
                app_id=args.app_id,
                process_image_name=args.process_image_name,
                install_poll_count=args.install_polls,
                timeout_seconds=args.timeout,
            )
        )
    except DevicePortalDeployError as exc:
        print(str(exc), file=sys.stderr)
        return 2
    print(json.dumps(record.to_dict(), indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
