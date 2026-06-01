from __future__ import annotations

import unittest
from pathlib import Path


PACKAGE_ROOT = Path(__file__).resolve().parents[2]
WORKSPACE_ROOT = Path(__file__).resolve().parents[4]
ENVIRONMENT_PATH = PACKAGE_ROOT / "RegistrationService" / "environment.yml"
UPSTREAM_REQUIREMENTS_PATH = WORKSPACE_ROOT / "external" / "HL2SS-Depth-Registration" / "requirements.txt"


def lines(path: Path) -> list[str]:
    return [line.strip() for line in path.read_text(encoding="utf-8").splitlines()]


class RegistrationEnvironmentTests(unittest.TestCase):
    def test_conda_environment_manifest_exists_with_required_runtime(self) -> None:
        content = lines(ENVIRONMENT_PATH)

        self.assertIn("name: hl2ss-head-registration", content)
        self.assertIn("- conda-forge", content)
        self.assertIn("- python=3.9.16", content)
        self.assertIn("- pip", content)
        self.assertIn("- pip:", content)

    def test_environment_manifest_includes_locked_upstream_python_requirements(self) -> None:
        content = lines(ENVIRONMENT_PATH)
        upstream_requirements = [
            line
            for line in lines(UPSTREAM_REQUIREMENTS_PATH)
            if line and not line.startswith("#")
        ]

        for requirement in upstream_requirements:
            with self.subTest(requirement=requirement):
                self.assertIn(f"- {requirement}", content)

        self.assertIn("- open3d==0.16.0", content)
        self.assertIn("- opencv_python==4.7.0.72", content)
        self.assertIn("- numpy==1.24.2", content)


if __name__ == "__main__":
    unittest.main()
