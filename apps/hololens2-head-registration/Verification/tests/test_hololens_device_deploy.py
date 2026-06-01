from __future__ import annotations

import importlib.util
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace


ROOT = Path(__file__).resolve().parents[2]
DEPLOY_ENTRY = ROOT / "Verification" / "deploy_hololens_app.py"


def load_deploy_entry():
    if not DEPLOY_ENTRY.exists():
        raise AssertionError(f"Missing HoloLens deploy entry: {DEPLOY_ENTRY}")
    spec = importlib.util.spec_from_file_location("deploy_hololens_app", DEPLOY_ENTRY)
    module = importlib.util.module_from_spec(spec)
    assert spec and spec.loader
    sys.modules["deploy_hololens_app"] = module
    spec.loader.exec_module(module)
    return module


class HoloLensDeviceDeployTests(unittest.TestCase):
    def test_deploy_config_requires_explicit_device_package_and_app_identity(self) -> None:
        deploy_hololens_app = load_deploy_entry()
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            package = root / "MarkerlessHeadRegistration.appxbundle"
            package.write_bytes(b"appx")

            cases = (
                (
                    dict(device_portal_url="", username="operator", password="pw", package_path=package, package_family_name="Pkg", app_id="App", process_image_name="App.exe"),
                    "device_portal_url",
                ),
                (
                    dict(device_portal_url="https://192.168.1.100", username="", password="pw", package_path=package, package_family_name="Pkg", app_id="App", process_image_name="App.exe"),
                    "username",
                ),
                (
                    dict(device_portal_url="https://192.168.1.100", username="operator", password="", package_path=package, package_family_name="Pkg", app_id="App", process_image_name="App.exe"),
                    "password",
                ),
                (
                    dict(device_portal_url="https://192.168.1.100", username="operator", password="pw", package_path=root / "missing.appxbundle", package_family_name="Pkg", app_id="App", process_image_name="App.exe"),
                    "package_path",
                ),
                (
                    dict(device_portal_url="https://192.168.1.100", username="operator", password="pw", package_path=package, package_family_name="", app_id="App", process_image_name="App.exe"),
                    "package_family_name",
                ),
                (
                    dict(device_portal_url="https://192.168.1.100", username="operator", password="pw", package_path=package, package_family_name="Pkg", app_id="", process_image_name="App.exe"),
                    "app_id",
                ),
                (
                    dict(device_portal_url="https://192.168.1.100", username="operator", password="pw", package_path=package, package_family_name="Pkg", app_id="App", process_image_name=""),
                    "process_image_name",
                ),
            )
            for kwargs, expected_error in cases:
                with self.subTest(expected_error=expected_error):
                    with self.assertRaisesRegex(deploy_hololens_app.HoloLensDeployError, expected_error):
                        deploy_hololens_app.validate_deploy_config(
                            deploy_hololens_app.HoloLensDeployConfig(**kwargs)
                        )

    def test_deploy_uploads_package_waits_for_install_finds_package_and_starts_app(self) -> None:
        deploy_hololens_app = load_deploy_entry()
        with tempfile.TemporaryDirectory() as temp_dir:
            package = Path(temp_dir) / "MarkerlessHeadRegistration.appxbundle"
            package.write_bytes(b"appx")
            client = RecordingPortalClient(
                state_responses=[
                    PortalResponse(204),
                    PortalResponse(200, {"status": "Completed"}),
                ],
                packages_response=PortalResponse(
                    200,
                    {
                        "InstalledPackages": [
                            {
                                "Name": "MarkerlessHeadRegistration",
                                "PackageFamilyName": "MarkerlessHeadRegistration_12345",
                                "PackageFullName": "MarkerlessHeadRegistration_1.0.0.0_ARM64__12345",
                            }
                        ]
                    },
                ),
                start_response=PortalResponse(200, {}),
                processes_response=PortalResponse(
                    200,
                    {
                        "Processes": [
                            {
                                "ImageName": "MarkerlessHeadRegistration.exe",
                                "ProcessId": 42,
                            }
                        ]
                    },
                ),
            )

            record = deploy_hololens_app.deploy_and_start_app(
                deploy_hololens_app.HoloLensDeployConfig(
                    device_portal_url="https://192.168.1.100",
                    username="operator",
                    password="pw",
                    package_path=package,
                    package_family_name="MarkerlessHeadRegistration_12345",
                    app_id="App",
                    process_image_name="MarkerlessHeadRegistration.exe",
                    install_poll_count=2,
                ),
                portal_client=client,
            )

        self.assertEqual(
            [
                ("post_package", "/api/app/packagemanager/package", {"package": "MarkerlessHeadRegistration.appxbundle"}, package),
                ("get", "/api/app/packagemanager/state", {}),
                ("get", "/api/app/packagemanager/state", {}),
                ("get", "/api/app/packagemanager/packages", {}),
                (
                    "post",
                    "/api/taskmanager/app",
                    {
                        "package": deploy_hololens_app.hex64_encode("MarkerlessHeadRegistration_1.0.0.0_ARM64__12345"),
                        "appid": deploy_hololens_app.hex64_encode("App"),
                    },
                ),
                ("get", "/api/resourcemanager/processes", {}),
            ],
            client.calls,
        )
        payload = record.to_dict()
        self.assertEqual("MarkerlessHeadRegistration_1.0.0.0_ARM64__12345", payload["package_full_name"])
        self.assertEqual("MarkerlessHeadRegistration_12345", payload["package_family_name"])
        self.assertEqual("App", payload["app_id"])
        self.assertEqual("MarkerlessHeadRegistration.exe", payload["process_image_name"])
        self.assertEqual(42, payload["process_id"])

    def test_deploy_rejects_install_that_never_finishes(self) -> None:
        deploy_hololens_app = load_deploy_entry()
        with tempfile.TemporaryDirectory() as temp_dir:
            package = Path(temp_dir) / "MarkerlessHeadRegistration.appxbundle"
            package.write_bytes(b"appx")
            client = RecordingPortalClient(state_responses=[PortalResponse(204), PortalResponse(204)])

            with self.assertRaisesRegex(deploy_hololens_app.HoloLensDeployError, "install state"):
                deploy_hololens_app.deploy_and_start_app(
                    deploy_hololens_app.HoloLensDeployConfig(
                        device_portal_url="https://192.168.1.100",
                        username="operator",
                        password="pw",
                        package_path=package,
                        package_family_name="MarkerlessHeadRegistration_12345",
                        app_id="App",
                        process_image_name="MarkerlessHeadRegistration.exe",
                        install_poll_count=2,
                    ),
                    portal_client=client,
                )

        self.assertNotIn("post", [call[0] for call in client.calls])

    def test_deploy_rejects_missing_installed_package(self) -> None:
        deploy_hololens_app = load_deploy_entry()
        with tempfile.TemporaryDirectory() as temp_dir:
            package = Path(temp_dir) / "MarkerlessHeadRegistration.appxbundle"
            package.write_bytes(b"appx")
            client = RecordingPortalClient(
                state_responses=[PortalResponse(200, {"status": "Completed"})],
                packages_response=PortalResponse(200, {"InstalledPackages": []}),
            )

            with self.assertRaisesRegex(deploy_hololens_app.HoloLensDeployError, "installed package"):
                deploy_hololens_app.deploy_and_start_app(
                    deploy_hololens_app.HoloLensDeployConfig(
                        device_portal_url="https://192.168.1.100",
                        username="operator",
                        password="pw",
                        package_path=package,
                        package_family_name="MarkerlessHeadRegistration_12345",
                        app_id="App",
                        process_image_name="MarkerlessHeadRegistration.exe",
                    ),
                    portal_client=client,
                )

        self.assertNotIn("post", [call[0] for call in client.calls])


class PortalResponse:
    def __init__(self, status_code: int, body: dict | None = None) -> None:
        self.status_code = status_code
        self.body = body

    def json(self) -> dict:
        if self.body is None:
            return {}
        return self.body


class RecordingPortalClient:
    def __init__(
        self,
        *,
        state_responses: list[PortalResponse] | None = None,
        packages_response: PortalResponse | None = None,
        start_response: PortalResponse | None = None,
        processes_response: PortalResponse | None = None,
    ) -> None:
        self.calls: list[tuple] = []
        self.state_responses = list(state_responses or [])
        self.packages_response = packages_response or PortalResponse(200, {"InstalledPackages": []})
        self.start_response = start_response or PortalResponse(200, {})
        self.processes_response = processes_response or PortalResponse(200, {"Processes": []})

    def post_package(self, path: str, query: dict[str, str], package_path: Path) -> PortalResponse:
        self.calls.append(("post_package", path, query, package_path))
        return PortalResponse(200, {})

    def get(self, path: str, query: dict[str, str] | None = None) -> PortalResponse:
        self.calls.append(("get", path, query or {}))
        if path.endswith("/state"):
            return self.state_responses.pop(0)
        if path.endswith("/processes"):
            return self.processes_response
        return self.packages_response

    def post(self, path: str, query: dict[str, str] | None = None) -> PortalResponse:
        self.calls.append(("post", path, query or {}))
        return self.start_response


if __name__ == "__main__":
    unittest.main()
