from __future__ import annotations

import importlib.util
import sys
import tempfile
import unittest
from pathlib import Path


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


class PortalClient:
    def __init__(self, responses: list[object]) -> None:
        self.responses = responses
        self.calls: list[tuple[str, str, dict[str, str], Path | None]] = []

    def post_package(self, path: str, query: dict[str, str], file_path: Path):
        self.calls.append(("POST_PACKAGE", path, dict(query), file_path))
        return self.responses.pop(0)

    def get(self, path: str):
        self.calls.append(("GET", path, {}, None))
        return self.responses.pop(0)

    def post(self, path: str, query: dict[str, str]):
        self.calls.append(("POST", path, dict(query), None))
        return self.responses.pop(0)


class HoloLensDeployEntryTests(unittest.TestCase):
    def test_config_requires_portal_credentials_package_and_identity(self) -> None:
        deploy = load_deploy_entry()
        with tempfile.TemporaryDirectory() as temp_dir:
            package_path = Path(temp_dir) / "MarkerlessHeadRegistration.appxbundle"
            package_path.write_bytes(b"appx")

            with self.assertRaisesRegex(deploy.DevicePortalDeployError, "portal_url"):
                deploy.run_deploy(
                    deploy.DevicePortalDeployConfig(
                        portal_url="",
                        username="operator",
                        password="secret",
                        package_path=package_path,
                        package_family_name="DrMa.MarkerlessHeadRegistration_abc",
                        app_id="App",
                        process_image_name="MarkerlessHeadRegistration.exe",
                    ),
                    portal_client=PortalClient([]),
                )

            with self.assertRaisesRegex(deploy.DevicePortalDeployError, "package_path"):
                deploy.run_deploy(
                    deploy.DevicePortalDeployConfig(
                        portal_url="https://192.168.1.10",
                        username="operator",
                        password="secret",
                        package_path=Path(temp_dir) / "missing.appxbundle",
                        package_family_name="DrMa.MarkerlessHeadRegistration_abc",
                        app_id="App",
                        process_image_name="MarkerlessHeadRegistration.exe",
                    ),
                    portal_client=PortalClient([]),
                )

    def test_run_deploy_uploads_polls_verifies_installed_package_launches_and_verifies_process(self) -> None:
        deploy = load_deploy_entry()
        with tempfile.TemporaryDirectory() as temp_dir:
            package_path = Path(temp_dir) / "MarkerlessHeadRegistration.appxbundle"
            package_path.write_bytes(b"appx")
            responses = [
                deploy.DevicePortalResponse(status_code=200),
                deploy.DevicePortalResponse(status_code=204),
                deploy.DevicePortalResponse(status_code=200, json_body={"Deployment": "Complete"}),
                deploy.DevicePortalResponse(
                    status_code=200,
                    json_body={
                        "InstalledPackages": [
                            {
                                "PackageFamilyName": "DrMa.MarkerlessHeadRegistration_abc",
                                "PackageFullName": "DrMa.MarkerlessHeadRegistration_1.0.0.0_arm64__abc",
                                "PackageRelativeId": "App",
                            }
                        ]
                    },
                ),
                deploy.DevicePortalResponse(status_code=200),
                deploy.DevicePortalResponse(
                    status_code=200,
                    json_body={
                        "Processes": [
                            {
                                "ImageName": "MarkerlessHeadRegistration.exe",
                                "ProcessId": 4812,
                            }
                        ]
                    },
                ),
            ]
            client = PortalClient(responses)

            record = deploy.run_deploy(
                deploy.DevicePortalDeployConfig(
                    portal_url="https://192.168.1.10",
                    username="operator",
                    password="secret",
                    package_path=package_path,
                    package_family_name="DrMa.MarkerlessHeadRegistration_abc",
                    app_id="App",
                    process_image_name="MarkerlessHeadRegistration.exe",
                    install_poll_count=3,
                ),
                portal_client=client,
            )

        self.assertEqual(
            [
                (
                    "POST_PACKAGE",
                    "/api/app/packagemanager/package",
                    {"package": "MarkerlessHeadRegistration.appxbundle"},
                    package_path,
                ),
                ("GET", "/api/app/packagemanager/state", {}, None),
                ("GET", "/api/app/packagemanager/state", {}, None),
                ("GET", "/api/app/packagemanager/packages", {}, None),
                (
                    "POST",
                    "/api/taskmanager/app",
                    {
                        "appid": "QXBw",
                        "package": "RHJNYS5NYXJrZXJsZXNzSGVhZFJlZ2lzdHJhdGlvbl8xLjAuMC4wX2FybTY0X19hYmM=",
                    },
                    None,
                ),
                ("GET", "/api/resourcemanager/processes", {}, None),
            ],
            client.calls,
        )
        payload = record.to_dict()
        self.assertEqual("DrMa.MarkerlessHeadRegistration_abc", payload["package_family_name"])
        self.assertEqual("DrMa.MarkerlessHeadRegistration_1.0.0.0_arm64__abc", payload["package_full_name"])
        self.assertIs(True, payload["launched"])
        self.assertEqual("MarkerlessHeadRegistration.exe", payload["process_image_name"])
        self.assertEqual(4812, payload["process_id"])

    def test_run_deploy_rejects_never_completed_install_before_package_query(self) -> None:
        deploy = load_deploy_entry()
        with tempfile.TemporaryDirectory() as temp_dir:
            package_path = Path(temp_dir) / "MarkerlessHeadRegistration.appxbundle"
            package_path.write_bytes(b"appx")
            client = PortalClient(
                [
                    deploy.DevicePortalResponse(status_code=200),
                    deploy.DevicePortalResponse(status_code=204),
                    deploy.DevicePortalResponse(status_code=204),
                ]
            )

            with self.assertRaisesRegex(deploy.DevicePortalDeployError, "install state"):
                deploy.run_deploy(
                    deploy.DevicePortalDeployConfig(
                        portal_url="https://192.168.1.10",
                        username="operator",
                        password="secret",
                        package_path=package_path,
                        package_family_name="DrMa.MarkerlessHeadRegistration_abc",
                        app_id="App",
                        process_image_name="MarkerlessHeadRegistration.exe",
                        install_poll_count=2,
                    ),
                    portal_client=client,
                )

        self.assertNotIn(("GET", "/api/app/packagemanager/packages", {}, None), client.calls)

    def test_run_deploy_rejects_failed_install_state_before_package_query(self) -> None:
        deploy = load_deploy_entry()
        with tempfile.TemporaryDirectory() as temp_dir:
            package_path = Path(temp_dir) / "MarkerlessHeadRegistration.appxbundle"
            package_path.write_bytes(b"appx")
            client = PortalClient(
                [
                    deploy.DevicePortalResponse(status_code=200),
                    deploy.DevicePortalResponse(
                        status_code=200,
                        json_body={"Success": False, "Reason": "install failed"},
                    ),
                ]
            )

            with self.assertRaisesRegex(deploy.DevicePortalDeployError, "install state"):
                deploy.run_deploy(
                    deploy.DevicePortalDeployConfig(
                        portal_url="https://192.168.1.10",
                        username="operator",
                        password="secret",
                        package_path=package_path,
                        package_family_name="DrMa.MarkerlessHeadRegistration_abc",
                        app_id="App",
                        process_image_name="MarkerlessHeadRegistration.exe",
                    ),
                    portal_client=client,
                )

        self.assertNotIn(("GET", "/api/app/packagemanager/packages", {}, None), client.calls)

    def test_run_deploy_rejects_missing_installed_package_before_launch(self) -> None:
        deploy = load_deploy_entry()
        with tempfile.TemporaryDirectory() as temp_dir:
            package_path = Path(temp_dir) / "MarkerlessHeadRegistration.appxbundle"
            package_path.write_bytes(b"appx")
            client = PortalClient(
                [
                    deploy.DevicePortalResponse(status_code=200),
                    deploy.DevicePortalResponse(status_code=200, json_body={"Deployment": "Complete"}),
                    deploy.DevicePortalResponse(
                        status_code=200,
                        json_body={
                            "InstalledPackages": [
                                {
                                    "PackageFamilyName": "Other.Package_abc",
                                    "PackageFullName": "Other.Package_1.0.0.0_arm64__abc",
                                }
                            ]
                        },
                    ),
                ]
            )

            with self.assertRaisesRegex(deploy.DevicePortalDeployError, "installed package"):
                deploy.run_deploy(
                    deploy.DevicePortalDeployConfig(
                        portal_url="https://192.168.1.10",
                        username="operator",
                        password="secret",
                        package_path=package_path,
                        package_family_name="DrMa.MarkerlessHeadRegistration_abc",
                        app_id="App",
                        process_image_name="MarkerlessHeadRegistration.exe",
                    ),
                    portal_client=client,
                )

        launch_calls = [call for call in client.calls if call[1] == "/api/taskmanager/app"]
        self.assertEqual([], launch_calls)

    def test_run_deploy_rejects_mismatched_package_full_name_before_launch(self) -> None:
        deploy = load_deploy_entry()
        with tempfile.TemporaryDirectory() as temp_dir:
            package_path = Path(temp_dir) / "MarkerlessHeadRegistration.appxbundle"
            package_path.write_bytes(b"appx")
            client = PortalClient(
                [
                    deploy.DevicePortalResponse(status_code=200),
                    deploy.DevicePortalResponse(status_code=200, json_body={"Deployment": "Complete"}),
                    deploy.DevicePortalResponse(
                        status_code=200,
                        json_body={
                            "InstalledPackages": [
                                {
                                    "PackageFamilyName": "DrMa.MarkerlessHeadRegistration_abc",
                                    "PackageFullName": "Other.Package_1.0.0.0_arm64__abc",
                                }
                            ]
                        },
                    ),
                    deploy.DevicePortalResponse(status_code=200),
                    deploy.DevicePortalResponse(
                        status_code=200,
                        json_body={
                            "Processes": [
                                {
                                    "ImageName": "MarkerlessHeadRegistration.exe",
                                    "ProcessId": 4812,
                                }
                            ]
                        },
                    ),
                ]
            )

            with self.assertRaisesRegex(deploy.DevicePortalDeployError, "PackageFullName"):
                deploy.run_deploy(
                    deploy.DevicePortalDeployConfig(
                        portal_url="https://192.168.1.10",
                        username="operator",
                        password="secret",
                        package_path=package_path,
                        package_family_name="DrMa.MarkerlessHeadRegistration_abc",
                        app_id="App",
                        process_image_name="MarkerlessHeadRegistration.exe",
                    ),
                    portal_client=client,
                )

        launch_calls = [call for call in client.calls if call[1] == "/api/taskmanager/app"]
        self.assertEqual([], launch_calls)

    def test_run_deploy_rejects_family_name_shaped_package_full_name_before_launch(self) -> None:
        deploy = load_deploy_entry()
        invalid_full_names = (
            "DrMa.MarkerlessHeadRegistration_abc",
            "DrMa.MarkerlessHeadRegistration__abc",
            "DrMa.MarkerlessHeadRegistration_1.0.0.0__abc",
            "DrMa.MarkerlessHeadRegistration_1.0.0.0_arm64_abc",
        )
        for full_name in invalid_full_names:
            with self.subTest(full_name=full_name):
                with tempfile.TemporaryDirectory() as temp_dir:
                    package_path = Path(temp_dir) / "MarkerlessHeadRegistration.appxbundle"
                    package_path.write_bytes(b"appx")
                    client = PortalClient(
                        [
                            deploy.DevicePortalResponse(status_code=200),
                            deploy.DevicePortalResponse(status_code=200, json_body={"Deployment": "Complete"}),
                            deploy.DevicePortalResponse(
                                status_code=200,
                                json_body={
                                    "InstalledPackages": [
                                        {
                                            "PackageFamilyName": "DrMa.MarkerlessHeadRegistration_abc",
                                            "PackageFullName": full_name,
                                        }
                                    ]
                                },
                            ),
                            deploy.DevicePortalResponse(status_code=200),
                            deploy.DevicePortalResponse(
                                status_code=200,
                                json_body={
                                    "Processes": [
                                        {
                                            "ImageName": "MarkerlessHeadRegistration.exe",
                                            "ProcessId": 4812,
                                        }
                                    ]
                                },
                            ),
                        ]
                    )

                    with self.assertRaisesRegex(deploy.DevicePortalDeployError, "PackageFullName"):
                        deploy.run_deploy(
                            deploy.DevicePortalDeployConfig(
                                portal_url="https://192.168.1.10",
                                username="operator",
                                password="secret",
                                package_path=package_path,
                                package_family_name="DrMa.MarkerlessHeadRegistration_abc",
                                app_id="App",
                                process_image_name="MarkerlessHeadRegistration.exe",
                            ),
                            portal_client=client,
                        )

                launch_calls = [call for call in client.calls if call[1] == "/api/taskmanager/app"]
                self.assertEqual([], launch_calls)

    def test_run_deploy_rejects_launch_failure(self) -> None:
        deploy = load_deploy_entry()
        with tempfile.TemporaryDirectory() as temp_dir:
            package_path = Path(temp_dir) / "MarkerlessHeadRegistration.appxbundle"
            package_path.write_bytes(b"appx")
            client = PortalClient(
                [
                    deploy.DevicePortalResponse(status_code=200),
                    deploy.DevicePortalResponse(status_code=200, json_body={"Deployment": "Complete"}),
                    deploy.DevicePortalResponse(
                        status_code=200,
                        json_body={
                            "InstalledPackages": [
                                {
                                    "PackageFamilyName": "DrMa.MarkerlessHeadRegistration_abc",
                                    "PackageFullName": "DrMa.MarkerlessHeadRegistration_1.0.0.0_arm64__abc",
                                }
                            ]
                        },
                    ),
                    deploy.DevicePortalResponse(status_code=500, text="cannot launch"),
                ]
            )

            with self.assertRaisesRegex(deploy.DevicePortalDeployError, "launch"):
                deploy.run_deploy(
                    deploy.DevicePortalDeployConfig(
                        portal_url="https://192.168.1.10",
                        username="operator",
                        password="secret",
                        package_path=package_path,
                        package_family_name="DrMa.MarkerlessHeadRegistration_abc",
                        app_id="App",
                        process_image_name="MarkerlessHeadRegistration.exe",
                    ),
                    portal_client=client,
                )

    def test_run_deploy_rejects_missing_running_process_after_launch(self) -> None:
        deploy = load_deploy_entry()
        with tempfile.TemporaryDirectory() as temp_dir:
            package_path = Path(temp_dir) / "MarkerlessHeadRegistration.appxbundle"
            package_path.write_bytes(b"appx")
            client = PortalClient(
                [
                    deploy.DevicePortalResponse(status_code=200),
                    deploy.DevicePortalResponse(status_code=200, json_body={"Deployment": "Complete"}),
                    deploy.DevicePortalResponse(
                        status_code=200,
                        json_body={
                            "InstalledPackages": [
                                {
                                    "PackageFamilyName": "DrMa.MarkerlessHeadRegistration_abc",
                                    "PackageFullName": "DrMa.MarkerlessHeadRegistration_1.0.0.0_arm64__abc",
                                }
                            ]
                        },
                    ),
                    deploy.DevicePortalResponse(status_code=200),
                    deploy.DevicePortalResponse(
                        status_code=200,
                        json_body={"Processes": [{"ImageName": "OtherApp.exe", "ProcessId": 991}]},
                    ),
                ]
            )

            with self.assertRaisesRegex(deploy.DevicePortalDeployError, "running process"):
                deploy.run_deploy(
                    deploy.DevicePortalDeployConfig(
                        portal_url="https://192.168.1.10",
                        username="operator",
                        password="secret",
                        package_path=package_path,
                        package_family_name="DrMa.MarkerlessHeadRegistration_abc",
                        app_id="App",
                        process_image_name="MarkerlessHeadRegistration.exe",
                    ),
                    portal_client=client,
                )


if __name__ == "__main__":
    unittest.main()
