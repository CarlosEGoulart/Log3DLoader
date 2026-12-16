#!/usr/bin/env python3
"""Create or reuse the canonical GitHub issue for a specification."""
from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import urllib.error
import urllib.request
from dataclasses import dataclass
from typing import Any, Callable, Protocol


SPEC_ID = re.compile(r"^\d{3}$")
REPOSITORY = re.compile(r"^[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+$")
ISSUE_MARKER = "<!-- log3dloader-spec-id: {spec_id} -->"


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
    ) -> GitHubResponse:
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
            raise RuntimeError(
                f"GitHub API request failed ({error.code}): {detail}"
            ) from error


def build_issue_body(
    *,
    spec_id: str,
    title: str,
    objective: str,
    scope: list[str],
    out_of_scope: list[str],
    acceptance_criteria: list[str],
    artifacts: list[str],
    dependencies: str,
    frontend_delivery: str = "",
) -> str:
    sections = [
        ISSUE_MARKER.format(spec_id=spec_id),
        f"# [SPEC {spec_id}] {title}",
        "## Objetivo",
        objective.strip(),
        "## Escopo",
    ]
    sections.extend(f"- {item}" for item in scope)
    sections.append("## Fora de escopo")
    sections.extend(f"- {item}" for item in out_of_scope)
    sections.append("## Critérios de aceite")
    sections.extend(f"- [ ] {item}" for item in acceptance_criteria)
    sections.append("## Artefatos previstos")
    sections.extend(f"- `{item}`" for item in artifacts)
    sections.append("## Dependências")
    sections.append(dependencies.strip() or "Nenhuma.")
    sections.append("## Entrega frontend da vertical slice")
    if frontend_delivery.strip():
        sections.append(frontend_delivery.strip())
    elif spec_id != "001":
        sections.append(
            "A interface frontend executável correspondente é parte desta mesma especificação."
        )
    else:
        sections.append("Não aplicável à especificação bootstrap.")
    sections.append("## Resultado da verificação")
    sections.append("A ser preenchido durante a execução e na PR.")
    return "\n\n".join(sections) + "\n"


def find_existing_issue(issues: list[dict[str, Any]], spec_id: str) -> dict[str, Any] | None:
    marker = ISSUE_MARKER.format(spec_id=spec_id)
    canonical_title = f"[SPEC {spec_id}]"
    for issue in issues:
        if marker in (issue.get("body") or ""):
            return issue
        if (issue.get("title") or "").startswith(canonical_title):
            return issue
    return None


def update_existing_issue(
    *,
    transport: Transport,
    issue_number: int,
    spec_id: str,
    title: str,
    body: str,
) -> dict[str, Any]:
    response = transport.request(
        "PATCH",
        f"/issues/{issue_number}",
        {"title": f"[SPEC {spec_id}] {title}", "body": body},
    )
    payload = response.json()
    if not isinstance(payload, dict) or "number" not in payload:
        raise RuntimeError("GitHub did not return the updated issue number.")
    return payload


def create_or_reuse_issue(
    *,
    transport: Transport,
    repository: str,
    spec_id: str,
    title: str,
    objective: str,
    scope: list[str],
    out_of_scope: list[str],
    acceptance_criteria: list[str],
    artifacts: list[str],
    dependencies: str,
    frontend_delivery: str = "",
    update_existing: bool = False,
) -> dict[str, Any]:
    listed = transport.request("GET", "/issues?state=all&per_page=100")
    issues = listed.json() if isinstance(listed.json(), list) else []
    existing = find_existing_issue(issues, spec_id)

    body = build_issue_body(
        spec_id=spec_id,
        title=title,
        objective=objective,
        scope=scope,
        out_of_scope=out_of_scope,
        acceptance_criteria=acceptance_criteria,
        artifacts=artifacts,
        dependencies=dependencies,
        frontend_delivery=frontend_delivery,
    )
    if existing:
        if not update_existing:
            return existing
        return update_existing_issue(
            transport=transport,
            issue_number=int(existing["number"]),
            spec_id=spec_id,
            title=title,
            body=body,
        )

    created = transport.request(
        "POST",
        "/issues",
        {"title": f"[SPEC {spec_id}] {title}", "body": body},
    )
    payload = created.json()
    if not isinstance(payload, dict) or "number" not in payload:
        raise RuntimeError("GitHub did not return the created issue number.")
    return payload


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


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repository", required=True, help="owner/repository")
    parser.add_argument("--spec-id", required=True, help="Three-digit specification identifier")
    parser.add_argument("--title", required=True)
    parser.add_argument("--objective", required=True)
    parser.add_argument("--scope", action="append", default=[])
    parser.add_argument("--out-of-scope", action="append", default=[])
    parser.add_argument("--acceptance-criterion", action="append", default=[])
    parser.add_argument("--artifact", action="append", default=[])
    parser.add_argument("--dependencies", default="")
    parser.add_argument(
        "--frontend-delivery",
        default="",
        help="Frontend executável incluído na própria vertical slice.",
    )
    parser.add_argument(
        "--update-existing",
        action="store_true",
        help="Atualiza a issue canônica existente sem duplicá-la.",
    )
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    if not SPEC_ID.match(args.spec_id):
        raise SystemExit("--spec-id must contain exactly three digits")
    if not REPOSITORY.match(args.repository):
        raise SystemExit("--repository must use owner/repository format")
    transport = GitHubTransport(args.repository, resolve_token())
    issue = create_or_reuse_issue(
        transport=transport,
        repository=args.repository,
        spec_id=args.spec_id,
        title=args.title,
        objective=args.objective,
        scope=args.scope,
        out_of_scope=args.out_of_scope,
        acceptance_criteria=args.acceptance_criterion,
        artifacts=args.artifact,
        dependencies=args.dependencies,
        frontend_delivery=args.frontend_delivery,
        update_existing=args.update_existing,
    )
    print(json.dumps({"number": issue["number"], "url": issue["html_url"]}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
