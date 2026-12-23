import { useEffect, useRef, useState, type ChangeEvent } from "react";
import { previewLoadPlan } from "../api/client";
import { LoadPlanImportError, type LoadPlanIssue, type ValidatedComposition } from "../api/types";
import { useI18n } from "../i18n/provider";

interface Props {
  revision: number;
  onApply: (preview: ValidatedComposition) => void;
}

export function ImportControl({ revision, onApply }: Props) {
  const { t } = useI18n();
  const [preview, setPreview] = useState<ValidatedComposition | null>(null);
  const [issues, setIssues] = useState<LoadPlanIssue[]>([]);
  const [loading, setLoading] = useState(false);
  const [applied, setApplied] = useState(false);
  const serial = useRef(0);
  const controller = useRef<AbortController | null>(null);
  const applyingRevision = useRef(false);

  function clear() {
    serial.current += 1;
    controller.current?.abort();
    controller.current = null;
    setPreview(null);
    setIssues([]);
    setLoading(false);
    setApplied(false);
  }

  useEffect(() => () => controller.current?.abort(), []);

  useEffect(() => {
    if (applyingRevision.current) {
      applyingRevision.current = false;
      return;
    }
    clear();
  }, [revision]);

  async function selectFile(event: ChangeEvent<HTMLInputElement>) {
    const file = event.currentTarget.files?.[0];
    event.currentTarget.value = ""; // Permit reselecting the same filename.
    clear();
    if (!file) return;
    const request = serial.current;
    const abort = new AbortController();
    controller.current = abort;
    setLoading(true);
    try {
      const result = await previewLoadPlan(file, abort.signal);
      if (request === serial.current) setPreview(result);
    } catch (error) {
      if (request !== serial.current) return;
      setIssues(error instanceof LoadPlanImportError ? error.issues : [{
        sheet: null, cell: null, code: "network_error",
        reason: error instanceof Error ? error.message : "network_error",
      }]);
    } finally {
      if (request === serial.current) setLoading(false);
    }
  }

  function explain(issue: LoadPlanIssue) {
    switch (issue.code) {
      case "file_too_large": return t.importTooLarge;
      case "zip_too_large": return t.importZipTooLarge;
      case "too_many_rows": return t.importTooManyRows;
      case "invalid_workbook": return t.importInvalidWorkbook;
      case "invalid_cell": return t.importInvalidCell;
      case "network_error": return t.importNetworkError;
      default: return issue.reason;
    }
  }

  function apply() {
    if (!preview || loading) return;
    const chosen = preview;
    clear();
    applyingRevision.current = true;
    onApply(chosen);
    setApplied(true);
  }

  return (
    <section className="panel import-control" aria-labelledby="import-title">
      <h2 id="import-title">{t.importTitle}</h2>
      <label>
        {t.importSelect}
        <input
          type="file"
          accept=".xlsx,application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
          aria-describedby="import-feedback"
          onChange={selectFile}
        />
      </label>
      <div id="import-feedback" aria-live="polite">
        {loading ? <p role="status">{t.importLoading}</p> : null}
        {issues.length ? (
          <div role="alert" className="api-status__error">
            <p>{t.importError}</p>
            <ul>
              {issues.map((issue, index) => (
                <li key={`${issue.sheet}-${issue.cell}-${issue.code}-${index}`}>
                  {issue.sheet ? `${issue.sheet}${issue.cell ? `!${issue.cell}` : ""}: ` : ""}
                  {issue.code}: {explain(issue)}
                </li>
              ))}
            </ul>
          </div>
        ) : null}
        {applied ? <p role="status" className="api-status__success">{t.importApplied}</p> : null}
        {!loading && !preview && !issues.length && !applied ? (
          <p className="empty-state">{t.importEmpty}</p>
        ) : null}
      </div>
      {preview ? (
        <div className="import-preview">
          <h3>{t.importContainer}</h3>
          <p><strong>{preview.container_template.id}</strong> · {preview.container_template.length_cm} ×{" "}
            {preview.container_template.width_cm} × {preview.container_template.height_cm} cm ·{" "}
            {preview.container_template.max_payload_kg} kg</p>
          <h3>{t.importCargo}</h3>
          {preview.cargo_items.length ? (
            <ul>
              {preview.cargo_items.map((item) => (
                <li key={item.id}>
                  <strong>{item.id}</strong> — {item.quantity} {t.importPieces}
                  {" · "}{item.length_cm} × {item.width_cm} × {item.height_cm} cm
                  {" · "}{item.allowed_orientations.join(", ")}
                </li>
              ))}
            </ul>
          ) : <p className="empty-state">{t.importEmptyCargo}</p>}
          <button type="button" onClick={apply}>{t.importApply}</button>
        </div>
      ) : null}
      {(loading || preview || issues.length > 0) ? (
        <button type="button" onClick={clear}>{t.importCancel}</button>
      ) : null}
    </section>
  );
}
