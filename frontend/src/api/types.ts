export const ORIENTATIONS = [
  "standard_0",
  "standard_90",
  "turn_up_0",
  "turn_up_90",
  "turn_side_0",
  "turn_side_90",
] as const;

export type Orientation = (typeof ORIENTATIONS)[number];

export interface ContainerTemplate {
  id: string;
  length_cm: number;
  width_cm: number;
  height_cm: number;
  max_payload_kg: number;
}

export interface ValidatedContainerTemplate {
  id: string;
  length_cm: string;
  width_cm: string;
  height_cm: string;
  max_payload_kg: string;
}

export interface CargoItem {
  id: string;
  length_cm: number;
  width_cm: number;
  height_cm: number;
  unit_weight_kg: number;
  quantity: number;
  allowed_orientations: Orientation[];
  allow_items_above: boolean;
  allow_items_below: boolean;
  loading_order: number;
}

export interface OrientationDimensions {
  orientation: Orientation;
  x_mm: number;
  y_mm: number;
  z_mm: number;
}

export interface ValidatedCargoItem {
  id: string;
  length_cm: string;
  width_cm: string;
  height_cm: string;
  unit_weight_kg: string;
  quantity: number;
  allowed_orientations: Orientation[];
  allow_items_above: boolean;
  allow_items_below: boolean;
  loading_order: number;
  orientation_dimensions: OrientationDimensions[];
}

export interface CompositionTotals {
  cargo_type_count: number;
  piece_count: number;
  total_weight_kg: string;
  total_volume_cm3: string;
}

export interface ValidatedComposition {
  container_template: ValidatedContainerTemplate;
  cargo_items: ValidatedCargoItem[];
  totals: CompositionTotals;
}

export interface LoadPlanIssue {
  sheet: string | null;
  cell: string | null;
  code: string;
  reason: string;
}

export class LoadPlanImportError extends Error {
  constructor(readonly issues: LoadPlanIssue[]) {
    super("load_plan_import_failed");
    this.name = "LoadPlanImportError";
  }
}

export interface PieceRef {
  cargo_item_id: string;
  piece_index: number;
}

export interface Placement {
  piece: PieceRef;
  container_index: number;
  orientation: Orientation;
  x_mm: number;
  y_mm: number;
  z_mm: number;
  supports: PieceRef[];
}

export interface PhysicalViolation {
  code: string;
  reason: string;
  field: string;
  piece: PieceRef | null;
  related_pieces: PieceRef[];
}

export interface ValidatedPlacement extends Placement {
  dimensions: { x_mm: number; y_mm: number; z_mm: number };
}

export interface PhysicalValidation extends ValidatedComposition {
  valid: boolean;
  placements: ValidatedPlacement[];
  violations: PhysicalViolation[];
}

export interface UnloadingDependency {
  piece: PieceRef;
  target: PieceRef;
}

export interface UnloadingGroup {
  loading_order: number;
  pieces: PieceRef[];
}

export interface UnloadingValidation extends ValidatedComposition {
  unloading_groups: UnloadingGroup[];
  coverage: "complete" | "partial";
  valid: boolean;
  violations: PhysicalViolation[];
}

export interface PackedContainer {
  index: number;
  total_weight_kg: string;
  placements: ValidatedPlacement[];
}

export interface OutsidePiece {
  piece: PieceRef;
  code: string;
}

export interface PackingProof {
  budget: number;
  explored: number;
  completed: boolean;
}

export interface PackingResult extends ValidatedComposition {
  containers: PackedContainer[];
  outside: OutsidePiece[];
  optimality: "not_proven" | "proven";
  proof: PackingProof;
}

export interface CargoEntry {
  key: string;
  item: CargoItem;
}

export interface StoredPlan {
  id: string;
  name: string;
  composition: ValidatedComposition;
  revision: number;
  created_at: string;
  updated_at: string;
}

export interface ApiErrorDetail {
  field: string;
  code: string;
  reason: string;
  value?: unknown;
}

export class ApiError extends Error {
  readonly code: string;
  readonly details: ApiErrorDetail[];

  constructor(
    code: string,
    message: string,
    details: ApiErrorDetail[] = [],
  ) {
    super(message);
    this.name = "ApiError";
    this.code = code;
    this.details = details;
  }
}
