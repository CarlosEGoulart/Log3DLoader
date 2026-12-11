#!/usr/bin/env python3
"""Verify that each specification's GitHub issue exists and identifies that spec."""
from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
import urllib.error
import urllib.request
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Protocol


SPEC_DIRECTORY = re.compile(r"^\d{3}-[a-z0-9][a-z0-9-]*$", re.IGNORECASE)
ISSUE_REFERENCE = re.compile(
    r"^\s*-\s+\*\*Issue:\*\*\s+\[#(?P<number>\d+)\]"
    r"\((?P<url>https://github\.com/[^/]+/[^/]+/issues/(?P<url_number>\d+))\)\s*$",
    re.MULTILINE,
)
REPOSITORY_MARKER = re.compile(
    r"<!--\s*log3dloader-repository:\s*(?P<repository>https://github\.com/[^/\s]+/[^/\s]+)\s*-->"
)


class Response(Protocol):
    @property
    def status(self) -> int: ...

    def json(self) -> Any: ...


class Transport(Protocol):
    def request(
        self,
        method: str,
        path: str,
        payload: dict[str, Any] | None = None,
    ) -> Response: ...


@dataclass(frozen=True)
class GitHubResponse:
    status: int
    payload: Any

    def json(self) -> Any:
        return self.payload


class GitHubTransport:
    def __init__(self, repository: str, token: str):
        self.repository = repository
        self.token = token

    def request(
        self,
        method: str,
        path: str,
        payload: dict[str, Any] | None = None,
    ) -> Response:
        data = None if payload is None else json.dumps(payload, ensure_ascii=False).encode("utf-8")
        headers = {
            "Authorization": f"Bearer {self.token}",
            "Accept": "application/vnd.github+json",
            "X-GitHub-Api-Version": "2022-11-28",
            "User-Agent": "Log3DLoader-spec-governance",
        }
        if data is not None:
            headers["Content-Type"] = "application/json"
        request = urllib.request.Request(
            f"https://api.github.com/repos/{self.repository}{path}",
            data=data,
            headers=headers,
            method=method,
        )
        try:
            with urllib.request.urlopen(request, timeout=30) as response:
                return GitHubResponse(response.status, json.load(response))
        except urllib.error.HTTPError as error:
            detail = error.read().decode("utf-8", errors="replace")
            return GitHubResponse(error.code, {"message": detail})


def _repository(root: Path) -> str | None:
    index = root / "specs" / "README.md"
    if not index.is_file():
        return None
    match = REPOSITORY_MARKER.search(index.read_text(encoding="utf-8"))
    return match.group("repository") if match else None


def collect_spec_issues(root: Path) -> dict[str, int]:
    root = Path(root).resolve()
    specs_root = root / "specs"
    result: dict[str, int] = {}
    if not specs_root.is_dir():
        return result
    for spec_directory in sorted(specs_root.iterdir()):
        if not spec_directory.is_dir() or not SPEC_DIRECTORY.match(spec_directory.name):
            continue
        spec_path = spec_directory / "spec.md"
        if not spec_path.is_file():
            continue
        match = ISSUE_REFERENCE.search(spec_path.read_text(encoding="utf-8"))
        if match:
            result[spec_directory.name[:3]] = int(match.group("number"))
    return result


def validate_remote_issues(root: Path, transport: Transport) -> list[str]:
    root = Path(root).resolve()
    repository_url = _repository(root)
    if not repository_url:
        return ["specs/README.md: repositório ausente para verificação remota."]
    repository = repository_url.removeprefix("https://github.com/")
    errors: list[str] = []

    for spec_id, issue_number in collect_spec_issues(root).items():
        response = transport.request("GET", f"/issues/{issue_number}")
        if response.status == 404:
            errors.append(f"SPEC {spec_id}: a issue #{issue_number} não existe no GitHub.")
            continue
        if response.status < 200 or response.status >= 300:
            errors.append(
                f"SPEC {spec_id}: falha ao consultar a issue #{issue_number} "
                f"(HTTP {response.status})."
            )
            continue
        issue = response.json()
        if not isinstance(issue, dict):
            errors.append(f"SPEC {spec_id}: resposta inválida para a issue #{issue_number}.")
            continue
        title = issue.get("title") or ""
        if not title.startswith(f"[SPEC {spec_id}]"):
            errors.append(
                f"SPEC {spec_id}: o título da issue #{issue_number} não começa com "
                f"'[SPEC {spec_id}]'."
            )
        marker = f"<!-- log3dloader-spec-id: {spec_id} -->"
        if marker not in (issue.get("body") or ""):
            errors.append(
                f"SPEC {spec_id}: a issue #{issue_number} não contém o marcador esperado "
                f"'{marker}'."
            )
    return errors


def resolve_token() -> str:
    for variable in ("GH_TOKEN", "GITHUB_TOKEN"):
        value = os.environ.get(variable)
        if value:
            return value
    completed = subprocess.run(
        ["git", "credential", "fill"],
        input=b"protocol=https\nhost=github.com\n\n",
        stdout=subprocess.PIPE,
        stderr=subprocess.DEVNULL,
        check=False,
    )
    if completed.returncode == 0:
        for line in completed.stdout.decode("utf-8", errors="replace").splitlines():
            if line.startswith("password="):
                return line.split("=", 1)[1]
    raise RuntimeError(
        "GitHub token unavailable. Set GH_TOKEN or GITHUB_TOKEN, or configure Git Credential Manager."
    )


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--root",
        type=Path,
        default=Path(__file__).resolve().parents[2],
        help="Raiz do repositório.",
    )
    args = parser.parse_args(argv)
    repository_url = _repository(args.root.resolve())
    if not repository_url:
        print("ERRO: specs/README.md não declara o repositório.", file=sys.stderr)
        return 1
    repository = repository_url.removeprefix("https://github.com/")
    transport = GitHubTransport(repository, resolve_token())
    errors = validate_remote_issues(args.root, transport)
    if errors:
        for error in errors:
            print(f"ERRO: {error}", file=sys.stderr)
        return 1
    print("OK: issues remotas das especificações válidas.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
