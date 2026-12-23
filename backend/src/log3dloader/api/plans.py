"""Versioned local plan API."""

from __future__ import annotations

from fastapi import APIRouter, Depends, Query, Request

from log3dloader.storage.plans import PlanRepository, StoredPlan

from .mappers import composition_to_domain, composition_to_response
from .schemas import (
    ApiErrorResponse,
    PlanCreateRequest,
    PlanNameRequest,
    PlanRenameRequest,
    PlanResponse,
    PlanSaveRequest,
)


router = APIRouter(prefix="/api/v1/plans", tags=["plans"])
ERRORS = {
    404: {"model": ApiErrorResponse},
    409: {"model": ApiErrorResponse},
    422: {"model": ApiErrorResponse},
}


def _repo(request: Request) -> PlanRepository:
    return PlanRepository(request.app.state.database_path)


def _response(plan: StoredPlan) -> PlanResponse:
    return PlanResponse(
        id=plan.id,
        name=plan.name,
        composition=composition_to_response(plan.composition),
        revision=plan.revision,
        created_at=plan.created_at,
        updated_at=plan.updated_at,
    )


@router.get("", response_model=list[PlanResponse], responses=ERRORS)
def list_plans(repo: PlanRepository = Depends(_repo)) -> list[PlanResponse]:
    return [_response(plan) for plan in repo.list()]


@router.post(
    "", response_model=PlanResponse, status_code=201, responses=ERRORS
)
def create_plan(
    request: PlanCreateRequest, repo: PlanRepository = Depends(_repo)
) -> PlanResponse:
    return _response(repo.create(request.name, composition_to_domain(request.composition)))


@router.get("/{plan_id}", response_model=PlanResponse, responses=ERRORS)
def get_plan(
    plan_id: str, repo: PlanRepository = Depends(_repo)
) -> PlanResponse:
    return _response(repo.get(plan_id))


@router.put("/{plan_id}", response_model=PlanResponse, responses=ERRORS)
def save_plan(
    plan_id: str, request: PlanSaveRequest, repo: PlanRepository = Depends(_repo)
) -> PlanResponse:
    return _response(repo.save(
        plan_id,
        composition_to_domain(request.composition),
        expected_revision=request.expected_revision,
    ))


@router.patch("/{plan_id}/name", response_model=PlanResponse, responses=ERRORS)
def rename_plan(
    plan_id: str, request: PlanRenameRequest, repo: PlanRepository = Depends(_repo)
) -> PlanResponse:
    return _response(repo.rename(
        plan_id, request.name, expected_revision=request.expected_revision
    ))


@router.post(
    "/{plan_id}/duplicate", response_model=PlanResponse,
    status_code=201, responses=ERRORS,
)
def duplicate_plan(
    plan_id: str, request: PlanNameRequest, repo: PlanRepository = Depends(_repo)
) -> PlanResponse:
    return _response(repo.duplicate(plan_id, request.name))


@router.delete("/{plan_id}", status_code=204, responses=ERRORS)
def delete_plan(
    plan_id: str,
    expected_revision: int = Query(ge=1),
    repo: PlanRepository = Depends(_repo),
) -> None:
    repo.delete(plan_id, expected_revision=expected_revision)
