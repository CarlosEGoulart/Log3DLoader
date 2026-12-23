import {
  ApiError,
  LoadPlanImportError,
  type ApiErrorDetail,
  type CargoItem,
  type ContainerTemplate,
  type PackingResult,
  type PhysicalValidation,
  type Placement,
  type UnloadingDependency,
  type UnloadingValidation,
  type ValidatedComposition,
  type ValidatedContainerTemplate,
  type LoadPlanIssue,
} from "./types";

interface ErrorPayload {
  error?: string;
  details?: ApiErrorDetail[];
}

const XLSX_TYPE = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet";

export async function previewLoadPlan(file: File, signal?: AbortSignal): Promise<ValidatedComposition> {
  const body = new FormData();
  body.append("file", file);
  const response = await fetch("/api/v1/compositions/import/preview", {
    method: "POST",
    body,
    signal,
  });
  if (!response.ok) {
    const payload = await response.json().catch(() => null) as {
      error?: string; details?: LoadPlanIssue[];
    } | null;
    if (payload?.error === "load_plan_import_failed" && Array.isArray(payload.details)) {
      throw new LoadPlanImportError(payload.details);
    }
    throw new LoadPlanImportError([{
      sheet: null, cell: null, code: payload?.error ?? "network_error",
      reason: `Request failed with status ${response.status}`,
    }]);
  }
  return await response.json() as ValidatedComposition;
}

async function parseError(response: Response): Promise<ApiError> {
  const fallback = `Request failed with status ${response.status}`;
  let code = "unknown_api_error";
  let details: ApiErrorDetail[] = [];
  try {
    const payload = (await response.json()) as ErrorPayload;
    code = payload.error ?? code;
    details = payload.details ?? [];
    return new ApiError(code, code, details);
  } catch {
    return new ApiError(code, fallback, details);
  }
}

export async function validateContainerTemplate(
  payload: ContainerTemplate,
  signal?: AbortSignal,
): Promise<ValidatedContainerTemplate> {
  const response = await fetch("/api/v1/container-templates/validate", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
    signal,
  });
  if (!response.ok) throw await parseError(response);
  return (await response.json()) as ValidatedContainerTemplate;
}

export async function validateComposition(
  payload: {
    container_template: ContainerTemplate;
    cargo_items: CargoItem[];
  },
  signal?: AbortSignal,
): Promise<ValidatedComposition> {
  const response = await fetch("/api/v1/compositions/validate", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
    signal,
  });
  if (!response.ok) throw await parseError(response);
  return (await response.json()) as ValidatedComposition;
}

export async function exportComposition(
  payload: {
    container_template: ContainerTemplate;
    cargo_items: CargoItem[];
  },
  signal?: AbortSignal,
): Promise<Blob> {
  const response = await fetch("/api/v1/compositions/export", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
    signal,
  });
  if (!response.ok) throw await parseError(response);
  if (
    response.headers.get("Content-Type")?.split(";")[0].trim().toLowerCase() !== XLSX_TYPE
    || response.headers.get("Content-Disposition") !== 'attachment; filename="load-plan.xlsx"'
  ) {
    throw new Error("invalid_export_response");
  }
  const workbook = await response.blob();
  if (workbook.size === 0) throw new Error("empty_export_response");
  return workbook;
}

export async function validatePlacements(
  payload: {
    container_template: ContainerTemplate;
    cargo_items: CargoItem[];
    placements: Placement[];
  },
  signal?: AbortSignal,
): Promise<PhysicalValidation> {
  const response = await fetch("/api/v1/compositions/validate-placements", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
    signal,
  });
  if (!response.ok) throw await parseError(response);
  return (await response.json()) as PhysicalValidation;
}

export async function validateUnloading(
  payload: {
    container_template: ContainerTemplate;
    cargo_items: CargoItem[];
    placements: Placement[];
    dependencies: UnloadingDependency[];
  },
  signal?: AbortSignal,
): Promise<UnloadingValidation> {
  const response = await fetch("/api/v1/compositions/validate-unloading", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
    signal,
  });
  if (!response.ok) throw await parseError(response);
  return (await response.json()) as UnloadingValidation;
}

export async function packComposition(
  payload: {
    container_template: ContainerTemplate;
    cargo_items: CargoItem[];
  },
  signal?: AbortSignal,
): Promise<PackingResult> {
  const response = await fetch("/api/v1/compositions/pack", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
    signal,
  });
  if (!response.ok) throw await parseError(response);
  return (await response.json()) as PackingResult;
}
