import hashlib
import re
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
SKILL_DIR = ROOT / ".agents" / "skills" / "reverse-engineer-anything"


class SkillBundleTests(unittest.TestCase):
    def test_skill_contains_required_entrypoint_and_references(self):
        expected = {
            "SKILL.md",
            "LICENSE",
            "SOURCE.md",
            "references/android-applications.md",
            "references/connection-and-recovery.md",
            "references/evidence-workflows.md",
            "references/javascript-applications.md",
            "references/native-and-artifacts.md",
            "references/runtime-observation.md",
        }
        actual = {
            path.relative_to(SKILL_DIR).as_posix()
            for path in SKILL_DIR.rglob("*")
            if path.is_file()
        }
        self.assertEqual(expected, actual)

    def test_skill_frontmatter_has_discovery_metadata(self):
        text = (SKILL_DIR / "SKILL.md").read_text(encoding="utf-8")
        self.assertTrue(text.startswith("---\n"))
        self.assertRegex(text, r"(?m)^name:\s*reverse-engineer-anything\s*$")
        self.assertRegex(text, r"(?m)^description:\s*\S+")
        self.assertRegex(text, r'(?m)^\s*version:\s*["\']?42["\']?\s*$')
        self.assertRegex(text, r"(?m)^\s*tool_count:\s*207\s*$")

    def test_skill_has_no_machine_specific_absolute_paths(self):
        forbidden = re.compile(r"(?:[A-Za-z]:\\Users\\|/home/[^/\s]+/)")
        for path in SKILL_DIR.rglob("*.md"):
            text = path.read_text(encoding="utf-8")
            self.assertIsNone(forbidden.search(text), f"Absolute path found in {path.name}")

    def test_relative_reference_links_resolve(self):
        text = (SKILL_DIR / "SKILL.md").read_text(encoding="utf-8")
        links = re.findall(r"\[[^\]]+\]\((references/[^)]+)\)", text)
        self.assertGreaterEqual(len(links), 5)
        for link in links:
            relative_path = link.split("#", 1)[0]
            self.assertTrue((SKILL_DIR / relative_path).is_file(), f"Broken reference: {link}")

    def test_source_manifest_contains_matching_sha256(self):
        source = (SKILL_DIR / "SOURCE.md").read_text(encoding="utf-8")
        match = re.search(
            r"`([^`]+)`\s*\|\s*`([0-9a-f]{64})`",
            source,
        )
        self.assertIsNotNone(match)
        relative_path, expected_digest = match.groups()
        actual_digest = hashlib.sha256((SKILL_DIR / relative_path).read_bytes()).hexdigest()
        self.assertEqual(expected_digest, actual_digest)

    def test_mit_license_is_present(self):
        text = (SKILL_DIR / "LICENSE").read_text(encoding="utf-8")
        self.assertIn("MIT License", text)
        self.assertIn("Copyright (c) 2026 morluto", text)


if __name__ == "__main__":
    unittest.main()
