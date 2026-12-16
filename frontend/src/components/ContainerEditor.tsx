import { type FormEvent } from "react";
import type {
  ApiErrorDetail,
  ContainerTemplate,
  ValidatedContainerTemplate,
} from "../api/types";
import { useI18n } from "../i18n/provider";
import { findFieldError, localizedErrorReason } from "./apiErrors";

interface ContainerEditorProps {
  value: ContainerTemplate;
  canonical: ValidatedContainerTemplate | null;
  saving: boolean;
  errors: ApiErrorDetail[];
  onChange: (value: ContainerTemplate) => void;
  onSave: (value: ContainerTemplate) => Promise<void>;
}

export function ContainerEditor({
  value,
  canonical,
  saving,
  errors,
  onChange,
  onSave,
}: ContainerEditorProps) {
  const { t } = useI18n();
  const draft = value;

  function update(field: keyof ContainerTemplate, nextValue: string) {
    onChange({
      ...draft,
      [field]: field === "id" ? nextValue : Number(nextValue),
    });
  }

  function errorState(field: keyof ContainerTemplate) {
    const detail = findFieldError(errors, `container_template.${field}`)
      ?? findFieldError(errors, field);
    return {
      detail,
      describedBy: detail ? `${field}-error` : undefined,
    };
  }

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    await onSave(draft);
  }

  return (
    <section className="panel" aria-labelledby="container-title">
      <h2 id="container-title">{t.containerTitle}</h2>
      <p>{t.containerDescription}</p>
      <form onSubmit={submit}>
        <div className="form-grid">
          <label>
            {t.containerId}
            <input
              aria-invalid={Boolean(errorState("id").detail)}
              aria-describedby={errorState("id").describedBy}
              value={draft.id}
              onChange={(event) => update("id", event.target.value)}
            />
          </label>
          <label>
            {t.length}
            <input
              aria-invalid={Boolean(errorState("length_cm").detail)}
              aria-describedby={errorState("length_cm").describedBy}
              step="any"
              type="number"
              value={draft.length_cm}
              onChange={(event) => update("length_cm", event.target.value)}
            />
          </label>
          <label>
            {t.width}
            <input
              aria-invalid={Boolean(errorState("width_cm").detail)}
              aria-describedby={errorState("width_cm").describedBy}
              step="any"
              type="number"
              value={draft.width_cm}
              onChange={(event) => update("width_cm", event.target.value)}
            />
          </label>
          <label>
            {t.height}
            <input
              aria-invalid={Boolean(errorState("height_cm").detail)}
              aria-describedby={errorState("height_cm").describedBy}
              step="any"
              type="number"
              value={draft.height_cm}
              onChange={(event) => update("height_cm", event.target.value)}
            />
          </label>
          <label>
            {t.maxPayload}
            <input
              aria-invalid={Boolean(errorState("max_payload_kg").detail)}
              aria-describedby={errorState("max_payload_kg").describedBy}
              step="any"
              type="number"
              value={draft.max_payload_kg}
              onChange={(event) => update("max_payload_kg", event.target.value)}
            />
          </label>
        </div>
        {(["id", "length_cm", "width_cm", "height_cm", "max_payload_kg"] as const).map(
          (field) => {
            const detail = errorState(field).detail;
            if (!detail) return null;
            return (
              <p
                className="field-error"
                id={`${field}-error`}
                key={field}
                role="alert"
              >
                <strong>{field}</strong>: {localizedErrorReason(detail, t)}
              </p>
            );
          },
        )}
        <button disabled={saving} type="submit">
          {saving ? t.savingContainer : t.saveContainer}
        </button>
      </form>
      {canonical ? (
        <p className="canonical-value" aria-live="polite">
          <strong>{t.canonical}:</strong>{" "}
          {canonical.id} · {canonical.length_cm} × {canonical.width_cm} ×{" "}
          {canonical.height_cm} cm · {canonical.max_payload_kg} kg
        </p>
      ) : null}
    </section>
  );
}
