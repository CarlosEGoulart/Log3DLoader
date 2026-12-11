import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / ".agents" / "scripts"))

from validate_specs import validate


ISSUE_URL = "https://github.com/CarlosEGoulart/Log3DLoader/issues/1"


class ValidateSpecsTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.specs = self.root / "specs"
        self.spec_dir = self.specs / "001-estrutura-AGENTS"
        self.spec_dir.mkdir(parents=True)
        self.write_spec(self.spec_dir / "spec.md", issue_number=1, issue_url=ISSUE_URL)
        self.write_plan(self.spec_dir / "plan.md", issue_number=1, issue_url=ISSUE_URL)
        self.write_index([(1, ISSUE_URL, "001-estrutura-AGENTS")])

    def write_spec(self, path, issue_number=1, issue_url=ISSUE_URL):
        path.write_text(
            "# Especificação 001\n\n"
            "## Rastreabilidade\n\n"
            f"- **Issue:** [#{issue_number}]({issue_url})\n\n"
            "## Objetivo\n\nBootstrap.\n",
            encoding="utf-8",
        )

    def write_plan(self, path, issue_number=1, issue_url=ISSUE_URL):
        path.write_text(
            "# Plano de execução — 001\n\n"
            "## Rastreabilidade\n\n"
            f"- **Issue:** [#{issue_number}]({issue_url})\n\n"
            "## Etapa 1 — Testes\n\n- [ ] Tarefa\n",
            encoding="utf-8",
        )

    def write_index(self, entries):
        rows = [
            "| # | Issue | Especificação | Objetivo | Dependências | spec.md | plan.md | Estado |",
            "|---|-------|---------------|----------|--------------|---------|---------|-------|",
        ]
        for number, issue_url, directory in entries:
            rows.append(
                f"| {number:03d} | [#{number}]({issue_url}) | [{directory}](./{directory}/) | "
                f"Bootstrap | — | [spec.md](./{directory}/spec.md) | "
                f"[plan.md](./{directory}/plan.md) | Validada |"
            )
        index = self.specs / "README.md"
        index.parent.mkdir(parents=True, exist_ok=True)
        index.write_text(
            "# Especificações\n\n"
            "<!-- log3dloader-repository: https://github.com/CarlosEGoulart/Log3DLoader -->\n\n"
            + "\n".join(rows)
            + "\n",
            encoding="utf-8",
        )

    def test_valid_repository_has_no_errors(self):
        self.assertEqual([], validate(self.root))

    def test_missing_spec_file_is_rejected(self):
        (self.spec_dir / "spec.md").unlink()
        errors = validate(self.root)
        self.assertTrue(any("spec.md" in error for error in errors))

    def test_missing_plan_file_is_rejected(self):
        (self.spec_dir / "plan.md").unlink()
        errors = validate(self.root)
        self.assertTrue(any("plan.md" in error for error in errors))

    def test_missing_issue_reference_is_rejected(self):
        text = (self.spec_dir / "spec.md").read_text(encoding="utf-8")
        (self.spec_dir / "spec.md").write_text(
            text.replace(f"- **Issue:** [#{1}]({ISSUE_URL})\n", ""),
            encoding="utf-8",
        )
        errors = validate(self.root)
        self.assertTrue(any("issue" in error.casefold() for error in errors))

    def test_different_issue_numbers_are_rejected(self):
        self.write_plan(self.spec_dir / "plan.md", issue_number=2, issue_url=ISSUE_URL)
        errors = validate(self.root)
        self.assertTrue(any("não coincide" in error.casefold() for error in errors))

    def test_different_issue_urls_are_rejected(self):
        other_url = "https://github.com/CarlosEGoulart/Log3DLoader/issues/2"
        self.write_plan(self.spec_dir / "plan.md", issue_number=1, issue_url=other_url)
        errors = validate(self.root)
        self.assertTrue(any("url" in error.casefold() for error in errors))

    def test_index_issue_must_match_specification(self):
        self.write_index([(2, ISSUE_URL, "001-estrutura-AGENTS")])
        errors = validate(self.root)
        self.assertTrue(any("índice" in error.casefold() for error in errors))

    def test_issue_cannot_be_reused_by_another_specification(self):
        second = self.specs / "002-outra"
        second.mkdir()
        self.write_spec(second / "spec.md", issue_number=1, issue_url=ISSUE_URL)
        self.write_plan(second / "plan.md", issue_number=1, issue_url=ISSUE_URL)
        self.write_index(
            [
                (1, ISSUE_URL, "001-estrutura-AGENTS"),
                (2, ISSUE_URL, "002-outra"),
            ]
        )
        errors = validate(self.root)
        self.assertTrue(any("reutiliz" in error.casefold() for error in errors))

    def test_issue_from_another_repository_is_rejected(self):
        other_url = "https://github.com/other/repository/issues/1"
        self.write_spec(self.spec_dir / "spec.md", issue_number=1, issue_url=other_url)
        self.write_plan(self.spec_dir / "plan.md", issue_number=1, issue_url=other_url)
        self.write_index([(1, other_url, "001-estrutura-AGENTS")])
        errors = validate(self.root)
        self.assertTrue(any("repositório" in error.casefold() for error in errors))

    def test_index_must_list_every_specification(self):
        self.write_index([])
        errors = validate(self.root)
        self.assertTrue(any("índice" in error.casefold() for error in errors))

    def test_issue_number_must_match_url(self):
        self.write_spec(
            self.spec_dir / "spec.md",
            issue_number=9,
            issue_url=ISSUE_URL,
        )
        errors = validate(self.root)
        self.assertTrue(any("url" in error.casefold() for error in errors))


if __name__ == "__main__":
    unittest.main()
