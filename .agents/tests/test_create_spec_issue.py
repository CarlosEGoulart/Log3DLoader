import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / ".agents" / "scripts"))

from create_spec_issue import (
    build_issue_body,
    create_or_reuse_issue,
    find_existing_issue,
)


class FakeResponse:
    def __init__(self, payload, status=201):
        self.payload = payload
        self.status = status

    def json(self):
        return self.payload


class FakeTransport:
    def __init__(self, existing=None):
        self.existing = existing or []
        self.created = []
        self.updated = []
        self.get_paths = []

    def request(self, method, path, payload=None):
        self.get_paths.append((method, path))
        if method == "GET" and path.startswith("/issues"):
            return FakeResponse(self.existing, status=200)
        if method == "POST" and path.endswith("/issues"):
            issue = dict(payload)
            issue["number"] = 42
            issue["html_url"] = "https://github.com/owner/repository/issues/42"
            self.created.append(issue)
            return FakeResponse(issue)
        if method == "PATCH" and path.startswith("/issues/"):
            issue = dict(payload)
            issue["number"] = int(path.rsplit("/", 1)[1])
            issue["html_url"] = f"https://github.com/owner/repository/issues/{issue['number']}"
            self.updated.append(issue)
            return FakeResponse(issue)
        raise AssertionError(f"Unexpected request: {method} {path}")


class CreateSpecIssueTests(unittest.TestCase):
    def test_body_contains_stable_marker_and_acceptance_criteria(self):
        body = build_issue_body(
            spec_id="001",
            title="Bootstrap",
            objective="Criar a base.",
            scope=["Criar AGENTS.md"],
            out_of_scope=["Criar solver"],
            acceptance_criteria=["O validador passa"],
            artifacts=["specs/001-base/spec.md"],
            dependencies="Nenhuma",
        )
        self.assertIn("<!-- log3dloader-spec-id: 001 -->", body)
        self.assertIn("## Critérios de aceite", body)
        self.assertIn("- [ ] O validador passa", body)
        self.assertIn("## Fora de escopo", body)

    def test_non_bootstrap_body_requires_frontend_vertical_slice(self):
        body = build_issue_body(
            spec_id="002",
            title="Editor",
            objective="Entregar a vertical slice.",
            scope=[],
            out_of_scope=[],
            acceptance_criteria=[],
            artifacts=[],
            dependencies="",
        )
        self.assertIn("## Entrega frontend da vertical slice", body)
        self.assertIn("interface frontend executável", body)

    def test_frontend_delivery_can_be_described(self):
        body = build_issue_body(
            spec_id="002",
            title="Editor",
            objective="Entregar a vertical slice.",
            scope=[],
            out_of_scope=[],
            acceptance_criteria=[],
            artifacts=[],
            dependencies="",
            frontend_delivery="Formulário de container e cadastro de cargas.",
        )
        self.assertIn("Formulário de container e cadastro de cargas.", body)

    def test_existing_issue_is_found_by_stable_marker(self):
        existing = [{"number": 7, "body": "<!-- log3dloader-spec-id: 001 -->"}]
        found = find_existing_issue(existing, "001")
        self.assertEqual(7, found["number"])

    def test_existing_issue_is_found_by_canonical_title(self):
        existing = [{"number": 8, "title": "[SPEC 001] Bootstrap", "body": ""}]
        found = find_existing_issue(existing, "001")
        self.assertEqual(8, found["number"])

    def test_create_or_reuse_issue_is_idempotent(self):
        transport = FakeTransport(existing=[{"number": 9, "body": "<!-- log3dloader-spec-id: 001 -->"}])
        result = create_or_reuse_issue(
            transport=transport,
            repository="owner/repository",
            spec_id="001",
            title="Bootstrap",
            objective="Criar a base.",
            scope=[],
            out_of_scope=[],
            acceptance_criteria=[],
            artifacts=[],
            dependencies="",
        )
        self.assertEqual(9, result["number"])
        self.assertEqual([], transport.created)

    def test_existing_issue_can_be_updated_without_creating_duplicate(self):
        transport = FakeTransport(
            existing=[
                {
                    "number": 9,
                    "title": "[SPEC 002] Domínio",
                    "body": "<!-- log3dloader-spec-id: 002 -->",
                    "html_url": "https://github.com/owner/repository/issues/9",
                }
            ]
        )
        result = create_or_reuse_issue(
            transport=transport,
            repository="owner/repository",
            spec_id="002",
            title="Editor vertical",
            objective="Entregar frontend.",
            scope=["Frontend"],
            out_of_scope=[],
            acceptance_criteria=["Frontend"],
            artifacts=[],
            dependencies="",
            frontend_delivery="Formulário.",
            update_existing=True,
        )
        self.assertEqual(9, result["number"])
        self.assertEqual([], transport.created)
        self.assertEqual(1, len(transport.updated))
        self.assertEqual("[SPEC 002] Editor vertical", transport.updated[0]["title"])
        self.assertIn("## Entrega frontend da vertical slice", transport.updated[0]["body"])

    def test_create_or_reuse_issue_creates_missing_issue(self):
        transport = FakeTransport()
        result = create_or_reuse_issue(
            transport=transport,
            repository="owner/repository",
            spec_id="002",
            title="Nova especificação",
            objective="Definir e implementar.",
            scope=[],
            out_of_scope=[],
            acceptance_criteria=["Critério"],
            artifacts=[],
            dependencies="",
            frontend_delivery="",
        )
        self.assertEqual(42, result["number"])
        self.assertEqual(1, len(transport.created))
        self.assertEqual("[SPEC 002] Nova especificação", transport.created[0]["title"])
        self.assertIn("log3dloader-spec-id: 002", transport.created[0]["body"])


if __name__ == "__main__":
    unittest.main()
