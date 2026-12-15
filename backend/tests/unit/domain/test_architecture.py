import re
import unittest
from pathlib import Path


BACKEND_ROOT = Path(__file__).resolve().parents[3]
CORE_ROOT = BACKEND_ROOT / "src" / "log3dloader"
DOMAIN_ROOT = CORE_ROOT / "domain"


class DomainArchitectureTests(unittest.TestCase):
    def test_domain_does_not_import_framework_or_oracle_dependencies(self):
        self.assertTrue(DOMAIN_ROOT.is_dir(), f"Missing domain package: {DOMAIN_ROOT}")
        forbidden = re.compile(
            r"\b(fastapi|pydantic|react|cargoloader|pier2pier|erp|solver)\b",
            re.IGNORECASE,
        )
        for path in DOMAIN_ROOT.glob("*.py"):
            text = path.read_text(encoding="utf-8")
            imports = "\n".join(
                line for line in text.splitlines() if line.startswith(("import ", "from "))
            )
            self.assertIsNone(forbidden.search(imports), f"Forbidden import in {path.name}")

    def test_domain_does_not_import_http_models(self):
        self.assertTrue(DOMAIN_ROOT.is_dir(), f"Missing domain package: {DOMAIN_ROOT}")
        for path in DOMAIN_ROOT.glob("*.py"):
            text = path.read_text(encoding="utf-8")
            self.assertNotIn("pydantic", text.casefold(), f"Pydantic leaked into {path.name}")

    def test_core_has_no_vehicle_terms(self):
        self.assertTrue(CORE_ROOT.is_dir(), f"Missing core package: {CORE_ROOT}")
        forbidden = re.compile(r"\b(vehicle|truck|van|trailer)\b", re.IGNORECASE)
        for path in CORE_ROOT.rglob("*.py"):
            text = path.read_text(encoding="utf-8")
            self.assertIsNone(forbidden.search(text), f"Forbidden term in {path.name}")


if __name__ == "__main__":
    unittest.main()
