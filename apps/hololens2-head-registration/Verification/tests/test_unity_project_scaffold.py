from __future__ import annotations

import json
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
UNITY_CLIENT = ROOT / "UnityClient"
PROJECT_VERSION = UNITY_CLIENT / "ProjectSettings" / "ProjectVersion.txt"
MANIFEST = UNITY_CLIENT / "Packages" / "manifest.json"


class UnityProjectScaffoldTests(unittest.TestCase):
    def test_unity_project_version_matches_selected_upstream_app(self) -> None:
        self.assertTrue(PROJECT_VERSION.exists(), PROJECT_VERSION)
        text = PROJECT_VERSION.read_text(encoding="utf-8")

        self.assertIn("m_EditorVersion: 2020.3.46f1", text)
        self.assertIn("m_EditorVersionWithRevision: 2020.3.46f1 (18bc01a066b4)", text)

    def test_unity_manifest_declares_hololens_openxr_and_ui_dependencies(self) -> None:
        self.assertTrue(MANIFEST.exists(), MANIFEST)
        payload = json.loads(MANIFEST.read_text(encoding="utf-8"))
        dependencies = payload["dependencies"]

        expected = {
            "com.microsoft.mixedreality.openxr": "file:MixedReality/com.microsoft.mixedreality.openxr-1.7.2.tgz",
            "com.unity.xr.openxr": "1.8.2",
            "com.unity.ugui": "1.0.0",
            "com.unity.test-framework": "1.1.33",
            "com.unity.ide.visualstudio": "2.0.17",
            "com.unity.modules.ui": "1.0.0",
            "com.unity.modules.xr": "1.0.0",
            "com.unity.modules.jsonserialize": "1.0.0",
            "com.unity.modules.unitywebrequest": "1.0.0",
        }
        for package, version in expected.items():
            with self.subTest(package=package):
                self.assertEqual(version, dependencies.get(package))

    def test_manifest_file_dependencies_exist_inside_unity_client(self) -> None:
        dependencies = json.loads(MANIFEST.read_text(encoding="utf-8"))["dependencies"]

        for package, version in dependencies.items():
            if not isinstance(version, str) or not version.startswith("file:"):
                continue
            package_path = (MANIFEST.parent / version.removeprefix("file:")).resolve()
            with self.subTest(package=package):
                self.assertTrue(package_path.exists(), package_path)
                self.assertTrue(str(package_path).startswith(str((UNITY_CLIENT / "Packages").resolve())))

    def test_manifest_does_not_depend_on_upstream_demo_assets(self) -> None:
        dependencies = json.loads(MANIFEST.read_text(encoding="utf-8"))["dependencies"]

        forbidden = (
            "com.microsoft.mixedreality.toolkit.examples",
            "com.microsoft.mixedreality.toolkit.standardassets",
            "com.microsoft.mixedreality.toolkit.tools",
        )
        for package in forbidden:
            with self.subTest(package=package):
                self.assertNotIn(package, dependencies)


if __name__ == "__main__":
    unittest.main()
