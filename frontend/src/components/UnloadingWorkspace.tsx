import { useEffect, useRef, useState, type FormEvent } from "react";
import { validateUnloading } from "../api/client";
import {
  ApiError,
  type ApiErrorDetail,
  type CargoEntry,
  type ContainerTemplate,
  type PhysicalViolation,
  type PieceRef,
  type Placement,
  type UnloadingDependency,
  type UnloadingValidation,
} from "../api/types";
import { useI18n } from "../i18n/provider";
import { localizedErrorReason } from "./apiErrors";

interface Props {
  container: ContainerTemplate;
  entries: CargoEntry[];
  placements: Placement[];
  revision: number;
  onSelect: (piece: PieceRef) => void;
}

const keyOf = (ref: PieceRef) => JSON.stringify([ref.cargo_item_id, ref.piece_index]);
const labelOf = (ref: PieceRef) => `${ref.cargo_item_id} #${ref.piece_index}`;
const optionOf = (ref: PieceRef) => `${ref.cargo_item_id}:${ref.piece_index}`;

function violationLabel(
  violation: PhysicalViolation,
  t: ReturnType<typeof useI18n>["t"],
) {
  switch (violation.code) {
    case "group_order_conflict": return t.unloadingGroupConflict;
    case "unloading_cycle": return t.unloadingCycle;
    case "unknown_dependency_piece":
    case "unknown_support":
    case "unknown_placement_piece": return t.unloadingUnknown;
    case "self_dependency":
    case "self_support": return t.unloadingSelf;
    default: return t.unloadingOther;
  }
}

export function UnloadingWorkspace({ container, entries, placements, revision, onSelect }: Props) {
  const { t } = useI18n();
  const pieces = entries.flatMap(({ item }) =>
    Array.from({ length: item.quantity }, (_, index) => ({
      cargo_item_id: item.id, piece_index: index + 1,
    })));
  const [dependencies, setDependencies] = useState<UnloadingDependency[]>([]);
  const [editing, setEditing] = useState<number | null>(null);
  const [source, setSource] = useState("");
  const [target, setTarget] = useState("");
  const [report, setReport] = useState<UnloadingValidation | null>(null);
  const [errors, setErrors] = useState<ApiErrorDetail[] | null>(null);
  const [loading, setLoading] = useState(false);
  const serial = useRef(0);
  const controller = useRef<AbortController | null>(null);
  const placementSignature = JSON.stringify(placements);

  function invalidate() {
    serial.current += 1;
    controller.current?.abort();
    controller.current = null;
    setLoading(false);
    setReport(null);
    setErrors(null);
  }

  useEffect(() => () => controller.current?.abort(), []);

  useEffect(() => {
    // The API result only describes the exact draft that produced it.
    serial.current += 1;
    controller.current?.abort();
    controller.current = null;
    setLoading(false);
    setReport(null);
    setErrors(null);
    const known = new Set(entries.flatMap(({ item }) =>
      Array.from({ length: item.quantity }, (_, index) =>
        JSON.stringify([item.id, index + 1]))));
    setDependencies((current) => current.filter(({ piece, target: dependencyTarget }) =>
      known.has(keyOf(piece)) && known.has(keyOf(dependencyTarget))));
    setEditing(null);
  }, [container, entries, revision, placementSignature]);

  function openEditor(index: number | null) {
    if (index !== null) {
      setSource(optionOf(dependencies[index].piece));
      setTarget(optionOf(dependencies[index].target));
    } else {
      setSource(pieces[0] ? optionOf(pieces[0]) : "");
      setTarget(pieces[1] ? optionOf(pieces[1]) : "");
    }
    setEditing(index ?? -1);
  }

  function saveDependency(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const piece = pieces.find((candidate) => optionOf(candidate) === source);
    const dependencyTarget = pieces.find((candidate) => optionOf(candidate) === target);
    if (!piece || !dependencyTarget || keyOf(piece) === keyOf(dependencyTarget)) return;
    invalidate();
    const next = { piece, target: dependencyTarget };
    setDependencies((current) => editing !== null && editing >= 0
      ? current.map((candidate, index) => index === editing ? next : candidate)
      : [...current, next]);
    setEditing(null);
  }

  async function validate() {
    const request = ++serial.current;
    controller.current?.abort();
    const abort = new AbortController();
    controller.current = abort;
    setLoading(true);
    setReport(null);
    setErrors(null);
    try {
      const result = await validateUnloading({
        container_template: container,
        cargo_items: entries.map(({ item }) => item),
        placements,
        dependencies,
      }, abort.signal);
      if (request === serial.current) setReport(result);
    } catch (error) {
      if (request !== serial.current) return;
      setErrors(error instanceof ApiError && error.details.length
        ? error.details
        : [{ field: "unloading", code: "network_error", reason: String(error) }]);
    } finally {
      if (request === serial.current) setLoading(false);
    }
  }

  return (
    <section className="unloading-workspace" aria-labelledby="unloading-title">
      <h3 id="unloading-title">{t.unloadingTitle}</h3>
      <p>{t.unloadingDescription}</p>
      {pieces.length === 0 && !report ? <p className="empty-state">{t.unloadingEmpty}</p> : null}
      {pieces.length > 1 && <button type="button" onClick={() => openEditor(null)}>
        {t.unloadingAddDependency}
      </button>}
      {editing !== null && <form onSubmit={saveDependency} className="unloading-editor">
        <div className="form-grid">
          <label>{t.unloadingSource}
            <select value={source} onChange={(event) => setSource(event.target.value)}>
              {pieces.map((piece) => <option key={keyOf(piece)} value={optionOf(piece)}>{labelOf(piece)}</option>)}
            </select>
          </label>
          <label>{t.unloadingTarget}
            <select value={target} onChange={(event) => setTarget(event.target.value)}>
              {pieces.map((piece) => <option key={keyOf(piece)} value={optionOf(piece)}>{labelOf(piece)}</option>)}
            </select>
          </label>
        </div>
        <button type="submit" disabled={source === target}>{t.unloadingSaveDependency}</button>
        <button type="button" onClick={() => setEditing(null)}>{t.cancel}</button>
      </form>}
      {dependencies.length > 0 && <ul aria-label={t.unloadingDependencies}>
        {dependencies.map((dependency, index) => <li key={`${keyOf(dependency.piece)}:${keyOf(dependency.target)}:${index}`}>
          {labelOf(dependency.piece)} → {labelOf(dependency.target)}{" "}
          <button type="button" onClick={() => openEditor(index)}>
            {t.unloadingEditDependency} {labelOf(dependency.piece)} → {labelOf(dependency.target)}
          </button>{" "}
          <button type="button" aria-label={`${t.unloadingRemoveDependency} ${labelOf(dependency.piece)} → ${labelOf(dependency.target)}`}
            onClick={() => {
              invalidate();
              setDependencies((current) => current.filter((_, position) => position !== index));
              setEditing(null);
            }}>{t.unloadingRemoveDependency}</button>
        </li>)}
      </ul>}
      <button type="button" disabled={loading} onClick={validate}>
        {loading ? t.unloadingLoading : t.unloadingValidate}
      </button>
      <div aria-live="polite">
        {loading && <p role="status">{t.unloadingLoading}</p>}
        {report && <div>
          {report.unloading_groups.length === 0
            ? <p role="status">{t.unloadingNoGroups}</p>
            : <>
              {report.coverage === "partial" && <p role="status">{t.unloadingPartial}</p>}
              {report.valid && <p role="status">{t.unloadingValid}</p>}
              {report.coverage === "complete" && !report.valid && <p role="status">{t.unloadingInvalid}</p>}
              <ol aria-label={t.unloadingGroups}>
                {report.unloading_groups.map((group) => <li key={group.loading_order}>
                  {t.unloadingGroup} {group.loading_order}: {group.pieces.map(labelOf).join(", ")}
                </li>)}
              </ol>
            </>}
          {report.violations.length > 0 && <div className="unloading-violations">
            {report.violations.map((violation, index) => <div key={`${violation.field}:${violation.code}:${index}`}>
              <button type="button" onClick={() => violation.piece && onSelect(violation.piece)}
                disabled={!violation.piece}>
                {violation.piece ? <span>{labelOf(violation.piece)} — </span> : null}
                <span>{violationLabel(violation, t)}</span>
              </button>{" "}
              <code>{violation.code}</code> <small>{violation.field}</small>
            </div>)}
          </div>}
        </div>}
        {errors && <div role="alert" className="api-status__error">
          <p>{t.unloadingError}</p>
          {errors.map((error) => <p key={`${error.field}:${error.code}`}>
            {error.field}: {localizedErrorReason(error, t)} [{error.code}]
            {error.value !== undefined && error.value !== null ? ` (${String(error.value)})` : ""}
          </p>)}
        </div>}
      </div>
    </section>
  );
}
