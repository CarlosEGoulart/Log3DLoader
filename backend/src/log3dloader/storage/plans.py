"""Transactional SQLite repository for manual plan drafts."""

from __future__ import annotations

import json
import sqlite3
from contextlib import contextmanager
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Iterator
from uuid import uuid4

from log3dloader.domain.cargo import CargoItem
from log3dloader.domain.composition import CompositionDraft
from log3dloader.domain.container import ContainerTemplate
from log3dloader.domain.orientation import Orientation


class PlanNotFound(Exception):
    """The requested plan has been deleted or does not exist."""


class PlanConflict(Exception):
    """The name or expected revision conflicts with stored data."""


class PlanInvalidName(ValueError):
    """The supplied name is blank, too long, or not text."""


@dataclass(frozen=True, slots=True)
class StoredPlan:
    id: str
    name: str
    composition: CompositionDraft
    revision: int
    created_at: str
    updated_at: str


def _name(value: str) -> str:
    if not isinstance(value, str):
        raise PlanInvalidName("Plan name must be text.")
    name = value.strip()
    if not name or len(name) > 100:
        raise PlanInvalidName("Plan name must contain between 1 and 100 characters.")
    return name


def _payload(composition: CompositionDraft) -> str:
    if not isinstance(composition, CompositionDraft):
        raise ValueError("Composition must be a validated manual draft.")
    return json.dumps(
        {
            "container_template": asdict(composition.container_template),
            "cargo_items": [
                {
                    **asdict(item),
                    "allowed_orientations": sorted(
                        orientation.value for orientation in item.allowed_orientations
                    ),
                }
                for item in composition.cargo_items
            ],
        },
        ensure_ascii=False,
        separators=(",", ":"),
    )


def _restore(value: str) -> CompositionDraft:
    data = json.loads(value)
    return CompositionDraft(
        ContainerTemplate(**data["container_template"]),
        tuple(
            CargoItem(
                **{
                    **item,
                    "allowed_orientations": frozenset(
                        Orientation(value) for value in item["allowed_orientations"]
                    ),
                }
            )
            for item in data["cargo_items"]
        ),
    )


def _plan(row: sqlite3.Row) -> StoredPlan:
    return StoredPlan(
        id=row["id"],
        name=row["name"],
        composition=_restore(row["composition"]),
        revision=row["revision"],
        created_at=row["created_at"],
        updated_at=row["updated_at"],
    )


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


class PlanRepository:
    """One SQLite file per local installation; no process-global connection."""

    def __init__(self, path: str | Path):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with self._connect() as connection:
            connection.execute(
                """
                CREATE TABLE IF NOT EXISTS plans (
                    id TEXT PRIMARY KEY,
                    name TEXT NOT NULL,
                    name_key TEXT NOT NULL UNIQUE,
                    composition TEXT NOT NULL,
                    revision INTEGER NOT NULL CHECK (revision > 0),
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                )
                """
            )

    @contextmanager
    def _connect(self) -> Iterator[sqlite3.Connection]:
        connection = sqlite3.connect(self.path, timeout=10)
        connection.row_factory = sqlite3.Row
        try:
            yield connection
            connection.commit()
        except BaseException:
            connection.rollback()
            raise
        finally:
            connection.close()

    def create(self, name: str, composition: CompositionDraft) -> StoredPlan:
        name = _name(name)
        payload = _payload(composition)
        identifier = str(uuid4())
        timestamp = _now()
        try:
            with self._connect() as connection:
                connection.execute(
                    """
                    INSERT INTO plans
                    (id, name, name_key, composition, revision, created_at, updated_at)
                    VALUES (?, ?, ?, ?, 1, ?, ?)
                    """,
                    (identifier, name, name.casefold(), payload, timestamp, timestamp),
                )
        except sqlite3.IntegrityError as error:
            raise PlanConflict("Plan name already exists.") from error
        return self.get(identifier)

    def get(self, identifier: str) -> StoredPlan:
        with self._connect() as connection:
            row = connection.execute(
                "SELECT * FROM plans WHERE id = ?", (identifier,)
            ).fetchone()
        if row is None:
            raise PlanNotFound(identifier)
        return _plan(row)

    def list(self) -> list[StoredPlan]:
        with self._connect() as connection:
            rows = connection.execute(
                "SELECT * FROM plans ORDER BY name_key, id"
            ).fetchall()
        return [_plan(row) for row in rows]

    def _update(
        self,
        identifier: str,
        expected_revision: int,
        *,
        name: str | None = None,
        composition: CompositionDraft | None = None,
    ) -> StoredPlan:
        # Acquire a write lock before inspecting revision and name to avoid races
        # between independently instantiated repositories.
        try:
            with self._connect() as connection:
                connection.execute("BEGIN IMMEDIATE")
                row = connection.execute(
                    "SELECT * FROM plans WHERE id = ?", (identifier,)
                ).fetchone()
                if row is None:
                    raise PlanNotFound(identifier)
                if row["revision"] != expected_revision:
                    raise PlanConflict("Plan revision is out of date.")
                next_name = _name(name) if name is not None else row["name"]
                next_payload = (
                    _payload(composition)
                    if composition is not None
                    else row["composition"]
                )
                connection.execute(
                    """
                    UPDATE plans
                    SET name = ?, name_key = ?, composition = ?,
                        revision = revision + 1, updated_at = ?
                    WHERE id = ?
                    """,
                    (
                        next_name,
                        next_name.casefold(),
                        next_payload,
                        _now(),
                        identifier,
                    ),
                )
        except sqlite3.IntegrityError as error:
            raise PlanConflict("Plan name already exists.") from error
        return self.get(identifier)

    def save(
        self, identifier: str, composition: CompositionDraft, *, expected_revision: int
    ) -> StoredPlan:
        return self._update(
            identifier, expected_revision, composition=composition
        )

    def rename(
        self, identifier: str, name: str, *, expected_revision: int
    ) -> StoredPlan:
        return self._update(identifier, expected_revision, name=name)

    def duplicate(self, identifier: str, name: str) -> StoredPlan:
        source = self.get(identifier)
        return self.create(name, source.composition)

    def delete(self, identifier: str, *, expected_revision: int) -> None:
        with self._connect() as connection:
            connection.execute("BEGIN IMMEDIATE")
            row = connection.execute(
                "SELECT revision FROM plans WHERE id = ?", (identifier,)
            ).fetchone()
            if row is None:
                raise PlanNotFound(identifier)
            if row["revision"] != expected_revision:
                raise PlanConflict("Plan revision is out of date.")
            connection.execute("DELETE FROM plans WHERE id = ?", (identifier,))
