import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / ".agents" / "scripts"))

from validate_issue_links import collect_spec_issues, validate_remote_issues


class FakeResponse:
    def __init__(self, payload, status=200):
        self.payload = payload
        self.status = status

    def json(self):
        return self.payload


class FakeTransport:
    def __init__(self, issues=None):
        self.issues = issues or {}
        self.requested = []

    def request(self, method, path, payload=None):
        self.requested.append((method, path))
        number = int(path.rsplit("/", 1)[1])
        if number not in self.issues:
            return FakeResponse({"message": "Not Found"}, status=404)
        return FakeResponse(self.issues[number])


class ValidateIssueLinksTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        specs = self.root / "specs"
        spec_dir = specs / "001-bootstrap"
        spec_dir.mkdir(parents=True)
        url = "https://github.com/owner/repository/issues/7"
        (specs / "README.md").write_text(
            "<!-- log3dloader-repository: https://github.com/owner/repository -->\n",
            encoding="utf-8",
        )
        (spec_dir / "spec.md").write_text(
            f"- **Issue:** [#7]({url})\n", encoding="utf-8"
        )
        (spec_dir / "plan.md").write_text(
            f"- **Issue:** [#7]({url})\n", encoding="utf-8"
        )

    def test_collects_issue_for_each_specification(self):
        issues = collect_spec_issues(self.root)
        self.assertEqual({"001": 7}, issues)

    def test_valid_remote_issue_has_no_errors(self):
        transport = FakeTransport(
            {
                7: {
                    "number": 7,
                    "title": "[SPEC 001] Bootstrap",
                    "body": "<!-- log3dloader-spec-id: 001 -->",
                }
            }
        )
        self.assertEqual([], validate_remote_issues(self.root, transport))

    def test_missing_remote_issue_is_rejected(self):
        errors = validate_remote_issues(self.root, FakeTransport())
        self.assertTrue(any("não existe" in error.casefold() for error in errors))

    def test_title_must_identify_the_specification(self):
        transport = FakeTransport(
            {
                7: {
                    "number": 7,
                    "title": "Bootstrap",
                    "body": "<!-- log3dloader-spec-id: 001 -->",
                }
            }
        )
        errors = validate_remote_issues(self.root, transport)
        self.assertTrue(any("título" in error.casefold() for error in errors))

    def test_marker_must_identify_the_specification(self):
        transport = FakeTransport(
            {
                7: {
                    "number": 7,
                    "title": "[SPEC 001] Bootstrap",
                    "body": "<!-- log3dloader-spec-id: 999 -->",
                }
            }
        )
        errors = validate_remote_issues(self.root, transport)
        self.assertTrue(any("marcador" in error.casefold() for error in errors))


if __name__ == "__main__":
    unittest.main()
