#!/usr/bin/env python3
"""Validate the one-issue-per-specification invariant."""
from __future__ import annotations

import argparse
import re
import sys
from dataclasses import dataclass
from pathlib import Path


SPEC_DIRECTORY = re.compile(r"^\d{3}-[a-z0-9][a-z0-9-]*$", re.IGNORECASE)
ISSUE_REFERENCE = re.compile(
    r"^\s*-\s+\*\*Issue:\*\*\s+\[#(?P<number>\d+)\]"
    r"\((?P<url>https://github\.com/[^/]+/[^/]+/issues/(?P<url_number>\d+))\)\s*$",
    re.MULTILINE,
)
REPOSITORY_MARKER = re.compile(
    r"<!--\s*log3dloader-repository:\s*(?P<repository>https://github\.com/[^/\s]+/[^/\s]+)\s*-->"
)
INDEX_ROW = re.compile(
    r"^\|\s*(?P<number>\d{3})\s*\|\s*\[#(?P<issue>\d+)\]"
    r"\((?P<url>https://github\.com/[^/]+/[^/]+/issues/(?P<url_number>\d+))\)",
    re.MULTILINE,
)


@dataclass(frozen=True)
class IssueReference:
    number: int
    url: str


@dataclass(frozen=True)
class IndexEntry:
    number: int
    issue_number: int
    url: str


def extract_issue_reference(text: str, source: str, errors: list[str]) -> IssueReference | None:
    matches = list(ISSUE_REFERENCE.finditer(text))
    if len(matches) != 1:
        errors.append(
            f"{source}: deve conter exatamente uma referência de issue no formato "
            "'- **Issue:** [#N](URL)'."
        )
        return None
    match = matches[0]
    number = int(match.group("number"))
    url = match.group("url")
    if number != int(match.group("url_number")):
        errors.append(f"{source}: o número da issue não coincide com o número na URL.")
    return IssueReference(number=number, url=url)


def extract_repository(text: str, errors: list[str]) -> str | None:
    match = REPOSITORY_MARKER.search(text)
    if not match:
        errors.append(
            "specs/README.md: deve declarar o repositório no marcador "
            "'<!-- log3dloader-repository: URL -->'."
        )
        return None
    return match.group("repository")


def extract_index_entries(text: str) -> list[IndexEntry]:
    entries: list[IndexEntry] = []
    for match in INDEX_ROW.finditer(text):
        entries.append(
            IndexEntry(
                number=int(match.group("number")),
                issue_number=int(match.group("issue")),
                url=match.group("url"),
            )
        )
    return entries


def validate(root: Path) -> list[str]:
    root = Path(root).resolve()
    specs_root = root / "specs"
    index_path = specs_root / "README.md"
    errors: list[str] = []

    if not specs_root.is_dir():
        return [f"{specs_root}: diretório de especificações ausente."]
    if not index_path.is_file():
        return [f"{index_path}: índice de especificações ausente."]

    index_text = index_path.read_text(encoding="utf-8")
    repository = extract_repository(index_text, errors)
    index_entries = extract_index_entries(index_text)
    index_by_number = {entry.number: entry for entry in index_entries}

    spec_directories = sorted(
        path for path in specs_root.iterdir() if path.is_dir() and SPEC_DIRECTORY.match(path.name)
    )
    if not spec_directories:
        errors.append("specs/: nenhuma especificação encontrada.")

    used_issues: dict[int, str] = {}
    for spec_directory in spec_directories:
        spec_path = spec_directory / "spec.md"
        plan_path = spec_directory / "plan.md"
        for required_path in (spec_path, plan_path):
            if not required_path.is_file():
                errors.append(f"{required_path}: arquivo obrigatório ausente.")

        spec_reference = None
        plan_reference = None
        if spec_path.is_file():
            spec_reference = extract_issue_reference(
                spec_path.read_text(encoding="utf-8"),
                str(spec_path.relative_to(root)),
                errors,
            )
        if plan_path.is_file():
            plan_reference = extract_issue_reference(
                plan_path.read_text(encoding="utf-8"),
                str(plan_path.relative_to(root)),
                errors,
            )

        if spec_reference and plan_reference:
            if spec_reference.number != plan_reference.number:
                errors.append(
                    f"{spec_directory.name}: o número da issue em spec.md e plan.md não coincide."
                )
            if spec_reference.url != plan_reference.url:
                errors.append(
                    f"{spec_directory.name}: a URL da issue em spec.md e plan.md não coincide."
                )

        reference = spec_reference or plan_reference
        if reference:
            if repository and not reference.url.startswith(f"{repository}/issues/"):
                errors.append(
                    f"{spec_directory.name}: a issue pertence a outro repositório; "
                    f"esperado {repository}."
                )
            previous = used_issues.get(reference.number)
            if previous:
                errors.append(
                    f"{spec_directory.name}: a issue #{reference.number} já é reutilizada por "
                    f"{previous}; uma issue não pode atender a duas especificações."
                )
            else:
                used_issues[reference.number] = spec_directory.name

        prefix = spec_directory.name[:3]
        index_entry = index_by_number.get(int(prefix))
        if not index_entry:
            errors.append(f"{spec_directory.name}: especificação ausente do índice.")
            continue
        if reference:
            if index_entry.issue_number != reference.number:
                errors.append(
                    f"{spec_directory.name}: o número da issue no índice não coincide com a spec."
                )
            if index_entry.url != reference.url:
                errors.append(f"{spec_directory.name}: a URL da issue no índice não coincide com a spec.")

    indexed_numbers = {entry.number for entry in index_entries}
    for spec_directory in spec_directories:
        number = int(spec_directory.name[:3])
        if number not in indexed_numbers:
            errors.append(f"{spec_directory.name}: especificação ausente do índice.")

    return errors


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--root",
        type=Path,
        default=Path(__file__).resolve().parents[2],
        help="Raiz do repositório (padrão: raiz calculada a partir do script).",
    )
    args = parser.parse_args(argv)
    errors = validate(args.root)
    if errors:
        for error in errors:
            print(f"ERRO: {error}", file=sys.stderr)
        return 1
    print("OK: rastreabilidade das especificações válida.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
