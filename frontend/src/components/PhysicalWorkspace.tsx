import { useEffect, useRef, useState } from "react";
import { validatePlacements } from "../api/client";
import {
  ApiError,
  type ApiErrorDetail,
  type CargoEntry,
  type ContainerTemplate,
  type Orientation,
  type PhysicalValidation,
  type PhysicalViolation,
  type PieceRef,
  type Placement,
} from "../api/types";
import { localizedErrorReason } from "./apiErrors";
import { PackingWorkspace } from "./PackingWorkspace";
import { UnloadingWorkspace } from "./UnloadingWorkspace";
import { useI18n } from "../i18n/provider";

interface Props {
  container: ContainerTemplate;
  entries: CargoEntry[];
  revision: number;
}

interface Editor {
  key: string;
  orientation: Orientation;
  x_mm: string;
  y_mm: string;
  z_mm: string;
  supports: string[];
}

function pieceKey(ref: PieceRef): string {
  return JSON.stringify([ref.cargo_item_id, ref.piece_index]);
}

function pieceLabel(ref: PieceRef): string {
  return `${ref.cargo_item_id} #${ref.piece_index}`;
}

function piecesOf(entries: CargoEntry[]): PieceRef[] {
  return entries.flatMap(({ item }) =>
    Array.from({ length: item.quantity }, (_, index) => ({
      cargo_item_id: item.id, piece_index: index + 1,
    })),
  );
}

function localizedViolation(
  violation: PhysicalViolation,
  t: ReturnType<typeof useI18n>["t"],
): string {
  const reasons: Record<string, string> = {
    piece_unplaced: t.pieceUnplaced,
    unknown_piece: t.violationUnknownPiece,
    duplicate_placement: t.violationDuplicatePlacement,
    unknown_container: t.violationUnknownContainer,
    piece_over_payload: t.violationPieceOverPayload,
    total_over_payload: t.violationTotalOverPayload,
    orientation_not_allowed: t.violationOrientationNotAllowed,
    out_of_bounds: t.violationOutOfBounds,
    collision: t.violationCollision,
    duplicate_support: t.violationDuplicateSupport,
    self_support: t.violationSelfSupport,
    unknown_support: t.violationUnknownSupport,
    support_unplaced: t.violationSupportUnplaced,
    support_not_in_contact: t.violationSupportNotInContact,
    stacking_forbidden: t.violationStackingForbidden,
    insufficient_support: t.violationInsufficientSupport,
    support_cycle: t.violationSupportCycle,
  };
  return reasons[violation.code] ?? t.violationOther;
}

function Views({
  report, selected, t,
}: {
  report: PhysicalValidation;
  selected: string | null;
  t: ReturnType<typeof useI18n>["t"];
}) {
  const limits = report.container_template;
  const length = Number(limits.length_cm) * 10;
  const width = Number(limits.width_cm) * 10;
  const height = Number(limits.height_cm) * 10;
  const flagged = new Set(report.violations.flatMap((violation) => [
    ...(violation.piece ? [pieceKey(violation.piece)] : []),
    ...violation.related_pieces.map(pieceKey),
  ]));
  const pieces = report.cargo_items.flatMap((item) =>
    Array.from({ length: item.quantity }, (_, index) => ({
      cargo_item_id: item.id, piece_index: index + 1,
    })),
  );
  return (
    <div className="physical-views">
      {([
        { name: t.planView, cross: width, axis: "y_mm" as const, extent: "y_mm" as const },
        { name: t.elevationView, cross: height, axis: "z_mm" as const, extent: "z_mm" as const },
      ]).map((view) => (
        <figure key={view.name}>
          <figcaption>{view.name}</figcaption>
          <svg role="img" aria-label={view.name} viewBox="0 0 1000 300" preserveAspectRatio="none">
            <rect x="0" y="0" width="1000" height="300" fill="#eff6ff" stroke="#475569" />
            {report.placements.map((placement) => {
              const key = pieceKey(placement.piece);
              const y = view.axis === "z_mm"
                ? 300 - (placement.z_mm + placement.dimensions.z_mm) / view.cross * 300
                : placement.y_mm / view.cross * 300;
              return (
                <rect
                  key={key}
                  x={placement.x_mm / length * 1000}
                  y={y}
                  width={placement.dimensions.x_mm / length * 1000}
                  height={placement.dimensions[view.extent] / view.cross * 300}
                  fill={flagged.has(key) ? "#fecaca" : "#93c5fd"}
                  stroke={selected === key ? "#172554" : "#334155"}
                  strokeWidth={selected === key ? 6 : 2}
                />
              );
            })}
          </svg>
        </figure>
      ))}
      <div className="physical-legend">
        {pieces.map((ref) => {
          const placement = report.placements.find((candidate) => pieceKey(candidate.piece) === pieceKey(ref));
          return (
            <p key={pieceKey(ref)} className={selected === pieceKey(ref) ? "physical-selected" : ""}>
              {pieceLabel(ref)} — {placement
                ? `X ${placement.x_mm}, Y ${placement.y_mm}, Z ${placement.z_mm} mm; ${placement.dimensions.x_mm} × ${placement.dimensions.y_mm} × ${placement.dimensions.z_mm} mm`
                : t.notPlaced.toLowerCase()}
            </p>
          );
        })}
      </div>
    </div>
  );
}

export function PhysicalWorkspace({ container, entries, revision }: Props) {
  const { t } = useI18n();
  const pieces = piecesOf(entries);
  const [placements, setPlacements] = useState<Record<string, Placement>>({});
  const [editor, setEditor] = useState<Editor | null>(null);
  const [report, setReport] = useState<PhysicalValidation | null>(null);
  const [errors, setErrors] = useState<ApiErrorDetail[]>([]);
  const [loading, setLoading] = useState(false);
  const [selected, setSelected] = useState<string | null>(null);
  const serial = useRef(0);
  const controller = useRef<AbortController | null>(null);

  useEffect(() => () => controller.current?.abort(), []);

  useEffect(() => {
    serial.current += 1;
    controller.current?.abort();
    setLoading(false);
    setReport(null);
    setErrors([]);
    setEditor(null);
    setSelected(null);
    const keys = new Set(piecesOf(entries).map(pieceKey));
    setPlacements((current) => Object.fromEntries(
      Object.entries(current).filter(([key]) => keys.has(key)),
    ));
  }, [revision, entries]);

  function invalidate() {
    serial.current += 1;
    controller.current?.abort();
    setLoading(false);
    setReport(null);
    setErrors([]);
    setSelected(null);
  }

  function startEdit(ref: PieceRef) {
    invalidate();
    const previous = placements[pieceKey(ref)];
    const item = entries.find((entry) => entry.item.id === ref.cargo_item_id)?.item;
    setEditor({
      key: pieceKey(ref),
      orientation: previous?.orientation ?? item?.allowed_orientations[0] ?? "standard_0",
      x_mm: String(previous?.x_mm ?? 0),
      y_mm: String(previous?.y_mm ?? 0),
      z_mm: String(previous?.z_mm ?? 0),
      supports: previous?.supports.map(pieceKey) ?? [],
    });
  }

  function savePlacement(ref: PieceRef) {
    if (!editor) return;
    invalidate();
    setPlacements((current) => ({
      ...current,
      [pieceKey(ref)]: {
        piece: ref,
        container_index: 1,
        orientation: editor.orientation,
        x_mm: Number(editor.x_mm),
        y_mm: Number(editor.y_mm),
        z_mm: Number(editor.z_mm),
        supports: pieces.filter((candidate) => editor.supports.includes(pieceKey(candidate))),
      },
    }));
    setEditor(null);
  }

  async function validate() {
    const request = ++serial.current;
    controller.current?.abort();
    const abort = new AbortController();
    controller.current = abort;
    setLoading(true);
    setReport(null);
    setErrors([]);
    try {
      const response = await validatePlacements({
        container_template: container,
        cargo_items: entries.map(({ item }) => item),
        placements: pieces.flatMap((ref) =>
          placements[pieceKey(ref)] ? [placements[pieceKey(ref)]] : [],
        ),
      }, abort.signal);
      if (request === serial.current) setReport(response);
    } catch (error) {
      if (request !== serial.current) return;
      setErrors(error instanceof ApiError && error.details.length > 0
        ? error.details
        : [{ field: "placements", code: "network_error", reason: String(error) }]);
    } finally {
      if (request === serial.current) setLoading(false);
    }
  }

  return (
    <section className="panel physical-workspace" aria-labelledby="physical-title">
      <h2 id="physical-title">{t.workspaceTitle}</h2>
      {pieces.length === 0 ? <p className="empty-state">{t.emptyPieces}</p> : (
        <table className="physical-table">
          <thead><tr><th>{t.pieces}</th><th>{t.dimensions}</th><th>{t.editPlacement}</th></tr></thead>
          <tbody>{pieces.map((ref) => {
            const key = pieceKey(ref);
            const placement = placements[key];
            return (
              <tr key={key} aria-selected={selected === key}>
                <td>{pieceLabel(ref)}</td>
                <td>{placement ? `${placement.x_mm}, ${placement.y_mm}, ${placement.z_mm} mm` : t.notPlaced}</td>
                <td><button type="button" aria-label={`${t.editPlacement} ${pieceLabel(ref)}`}
                  onClick={() => startEdit(ref)}>{t.editPlacement}</button></td>
              </tr>
            );
          })}</tbody>
        </table>
      )}
      {editor && (() => {
        const ref = pieces.find((piece) => pieceKey(piece) === editor.key);
        if (!ref) return null;
        const label = pieceLabel(ref);
        const item = entries.find((entry) => entry.item.id === ref.cargo_item_id)?.item;
        return (
          <form className="physical-editor" aria-label={`${t.editPlacement} ${label}`}
            onSubmit={(event) => { event.preventDefault(); savePlacement(ref); }}>
            <h3>{t.editPlacement} {label}</h3>
            <div className="form-grid">
              <label>{t.orientation} — {label}
                <select value={editor.orientation} onChange={(event) =>
                  setEditor({ ...editor, orientation: event.target.value as Orientation })}>
                  {item?.allowed_orientations.map((orientation) =>
                    <option key={orientation} value={orientation}>{orientation}</option>)}
                </select>
              </label>
              {(["x_mm", "y_mm", "z_mm"] as const).map((axis) => (
                <label key={axis}>{axis[0].toUpperCase()} (mm) — {label}
                  <input type="number" required step="1" value={editor[axis]}
                    onChange={(event) => setEditor({ ...editor, [axis]: event.target.value })} />
                </label>
              ))}
            </div>
            <fieldset className="physical-supports">
              <legend>{t.supports}</legend>
              {pieces.filter((piece) => pieceKey(piece) !== editor.key).map((candidate) => (
                <label key={pieceKey(candidate)}>
                  <input type="checkbox" checked={editor.supports.includes(pieceKey(candidate))}
                    onChange={(event) => setEditor({
                      ...editor,
                      supports: event.target.checked
                        ? [...editor.supports, pieceKey(candidate)]
                        : editor.supports.filter((support) => support !== pieceKey(candidate)),
                    })} />
                  {t.support} {pieceLabel(candidate)}
                </label>
              ))}
            </fieldset>
            <div className="button-row">
              <button type="submit">{t.savePlacement} {label}</button>
              {placements[editor.key] && <button type="button"
                onClick={() => {
                  invalidate();
                  setPlacements((current) => {
                    const updated = { ...current };
                    delete updated[editor.key];
                    return updated;
                  });
                  setEditor(null);
                }}>{t.removePlacement} {label}</button>}
            </div>
          </form>
        );
      })()}
      <button type="button" disabled={loading} onClick={validate}>
        {loading ? t.validatingPlacements : t.validatePlacements}
      </button>
      <div aria-live="polite">
        {loading && <p role="status">{t.validatingPlacements}</p>}
        {report && <p role="status" className={report.valid ? "physical-valid" : "physical-invalid"}>
          {report.valid ? t.placementsValid : t.placementsInvalid}
        </p>}
        {errors.length > 0 && <div role="alert" className="api-status__error">
          <p>{t.placementsError}</p>
          {errors.map((error) =>
            <p key={`${error.field}:${error.code}`}>
              {error.field}: {localizedErrorReason(error, t)} [{error.code}]
              {error.value !== undefined && error.value !== null ? ` (${String(error.value)})` : ""}
            </p>)}
        </div>}
      </div>
      {report && (
        <>
          {report.violations.length > 0 && (
            <div className="physical-violations">
              {report.violations.map((violation, index) => (
                <div key={`${violation.field}:${violation.code}:${index}`}>
                  <button type="button" onClick={() => setSelected(violation.piece ? pieceKey(violation.piece) : null)}>
                    {violation.piece ? <span>{pieceLabel(violation.piece)} — </span> : null}
                    <span>{localizedViolation(violation, t)}</span>
                  </button>{" "}
                  <code>{violation.code}</code> <small>{violation.field}</small>
                </div>
              ))}
            </div>
          )}
          <Views report={report} selected={selected} t={t} />
        </>
      )}
      <PackingWorkspace
        container={container}
        entries={entries}
        revision={revision}
        onPacked={(placements) => {
          invalidate();
          setPlacements(Object.fromEntries(placements.map((placement) => [
            pieceKey(placement.piece),
            {
              piece: placement.piece,
              container_index: placement.container_index,
              orientation: placement.orientation,
              x_mm: placement.x_mm,
              y_mm: placement.y_mm,
              z_mm: placement.z_mm,
              supports: placement.supports,
            },
          ])));
        }}
      />
      <UnloadingWorkspace
        container={container}
        entries={entries}
        placements={pieces.flatMap((ref) => placements[pieceKey(ref)] ? [placements[pieceKey(ref)]] : [])}
        revision={revision}
        onSelect={(ref) => setSelected(pieceKey(ref))}
      />
    </section>
  );
}
