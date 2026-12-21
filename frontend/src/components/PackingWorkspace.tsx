import { useEffect, useRef, useState } from "react";
import { packComposition } from "../api/client";
import {
  ApiError,
  type ApiErrorDetail,
  type CargoEntry,
  type ContainerTemplate,
  type PackingResult,
  type Placement,
  type PieceRef,
  type ValidatedContainerTemplate,
  type ValidatedPlacement,
} from "../api/types";
import { localizedErrorReason } from "./apiErrors";
import { useI18n } from "../i18n/provider";

interface Props {
  container: ContainerTemplate;
  entries: CargoEntry[];
  revision: number;
  onPacked: (placements: Placement[]) => void;
}

const keyOf = (ref: PieceRef) => JSON.stringify([ref.cargo_item_id, ref.piece_index]);
const labelOf = (ref: PieceRef) => `${ref.cargo_item_id} #${ref.piece_index}`;

function PackingViews({
  placements, limits, t,
}: {
  placements: ValidatedPlacement[];
  limits: ValidatedContainerTemplate;
  t: ReturnType<typeof useI18n>["t"];
}) {
  const length = Number(limits.length_cm) * 10;
  const width = Number(limits.width_cm) * 10;
  const height = Number(limits.height_cm) * 10;
  return (
    <div className="packing-views">
      {([
        { name: t.planView, cross: width, axis: "y_mm" as const, extent: "y_mm" as const },
        { name: t.elevationView, cross: height, axis: "z_mm" as const, extent: "z_mm" as const },
      ]).map((view) => (
        <figure key={view.name}>
          <figcaption>{view.name}</figcaption>
          <svg role="img" aria-label={view.name} viewBox="0 0 1000 300" preserveAspectRatio="none">
            <rect x="0" y="0" width="1000" height="300" fill="#eff6ff" stroke="#475569" />
            {placements.map((placement) => {
              const y = view.axis === "z_mm"
                ? 300 - (placement.z_mm + placement.dimensions.z_mm) / view.cross * 300
                : placement.y_mm / view.cross * 300;
              return (
                <rect
                  key={keyOf(placement.piece)}
                  x={placement.x_mm / length * 1000}
                  y={y}
                  width={placement.dimensions.x_mm / length * 1000}
                  height={placement.dimensions[view.extent] / view.cross * 300}
                  fill="#93c5fd"
                  stroke="#334155"
                  strokeWidth="2"
                />
              );
            })}
          </svg>
        </figure>
      ))}
    </div>
  );
}

export function PackingWorkspace({ container, entries, revision, onPacked }: Props) {
  const { t } = useI18n();
  const [report, setReport] = useState<PackingResult | null>(null);
  const [errors, setErrors] = useState<ApiErrorDetail[] | null>(null);
  const [loading, setLoading] = useState(false);
  const [selected, setSelected] = useState<number | null>(null);
  const serial = useRef(0);
  const controller = useRef<AbortController | null>(null);

  useEffect(() => () => controller.current?.abort(), []);

  useEffect(() => {
    // A previous result only describes the draft that produced it.
    serial.current += 1;
    controller.current?.abort();
    controller.current = null;
    setLoading(false);
    setReport(null);
    setErrors(null);
    setSelected(null);
  }, [container, entries, revision]);

  async function run() {
    const request = ++serial.current;
    controller.current?.abort();
    const abort = new AbortController();
    controller.current = abort;
    setLoading(true);
    setReport(null);
    setErrors(null);
    try {
      const result = await packComposition({
        container_template: container,
        cargo_items: entries.map(({ item }) => item),
      }, abort.signal);
      if (request !== serial.current) return;
      setReport(result);
      setSelected(result.containers[0]?.index ?? null);
      onPacked(result.containers.flatMap((packed) => packed.placements));
    } catch (error) {
      if (request !== serial.current) return;
      setErrors(error instanceof ApiError && error.details.length
        ? error.details
        : [{ field: "packing", code: "network_error", reason: String(error) }]);
    } finally {
      if (request === serial.current) setLoading(false);
    }
  }

  const active = report?.containers.find((packed) => packed.index === selected) ?? null;
  const proofExplanation = report && (
    report.optimality === "proven"
      ? t.packingProofCompleted
      : report.proof.explored === 0
        ? t.packingProofNotAttempted
        : report.proof.explored >= report.proof.budget
          ? t.packingProofExhausted
          : t.packingProofIncomplete
  );

  return (
    <section className="packing-workspace" aria-labelledby="packing-title">
      <h3 id="packing-title">{t.packingTitle}</h3>
      <p>{t.packingDescription}</p>
      {!report && !loading && <p className="empty-state">{t.packingEmpty}</p>}
      <button type="button" disabled={loading} onClick={run}>
        {loading ? t.packingLoading : t.packingRun}
      </button>
      <div aria-live="polite">
        {loading && <p role="status">{t.packingLoading}</p>}
        {report && <div>
          <p role="status">{t.packingComplete}</p>
          <div className={`packing-proof packing-proof--${report.optimality}`}>
            <p role="status">
              {report.optimality === "proven"
                ? t.packingOptimalityProven
                : t.packingOptimalityNotProven}
            </p>
            <p>{t.packingProofSearch}{report.proof.explored}{t.packingProofOf}{report.proof.budget}{t.packingProofExplored}</p>
            <p>{proofExplanation}</p>
          </div>
          {report.containers.length > 1 && (
            <label>{t.packingContainer}
              <select
                value={selected ?? ""}
                onChange={(event) => setSelected(Number(event.target.value))}
              >
                {report.containers.map((packed) =>
                  <option key={packed.index} value={packed.index}>
                    {t.packingContainer} {packed.index}
                  </option>)}
              </select>
            </label>
          )}
          {active && <>
            <p>{`${t.packingContainer} ${active.index}: ${active.placements.length} ${t.packingPieces}; ${t.packingWeight} ${active.total_weight_kg} kg`}</p>
            <ul aria-label={`${t.packingContainer} ${active.index}`}>
              {active.placements.map((placement) =>
                <li key={keyOf(placement.piece)}>
                  {labelOf(placement.piece)} — {placement.x_mm}, {placement.y_mm}, {placement.z_mm} mm
                </li>)}
            </ul>
            <PackingViews
              placements={active.placements}
              limits={report.container_template}
              t={t}
            />
          </>}
          {report.outside.length > 0 && (
            <ul aria-label={t.packingOutside}>
              {report.outside.map((unplaced) =>
                <li key={keyOf(unplaced.piece)}>
                  {labelOf(unplaced.piece)} — <span>{t.packingOutsideReason}</span> <code>{unplaced.code}</code>
                </li>)}
            </ul>
          )}
        </div>}
        {errors && <div role="alert" className="api-status__error">
          <p>{t.packingError}</p>
          {errors.map((error) =>
            <p key={`${error.field}:${error.code}`}>
              {error.field}: {localizedErrorReason(error, t)} [{error.code}]
              {error.value !== undefined && error.value !== null ? ` (${String(error.value)})` : ""}
            </p>)}
        </div>}
      </div>
    </section>
  );
}
