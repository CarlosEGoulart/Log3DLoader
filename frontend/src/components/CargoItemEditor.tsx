import { type FormEvent, useEffect, useState } from "react";
import {
  ORIENTATIONS,
  type ApiErrorDetail,
  type CargoItem,
  type Orientation,
} from "../api/types";
import { useI18n } from "../i18n/provider";
import { findFieldError, localizedErrorReason } from "./apiErrors";

const EMPTY_ITEM: CargoItem = {
  id: "",
  length_cm: 100,
  width_cm: 80,
  height_cm: 60,
  unit_weight_kg: 10,
  quantity: 1,
  allowed_orientations: [...ORIENTATIONS],
  allow_items_above: false,
  allow_items_below: false,
  loading_order: 1,
};

interface CargoItemEditorProps {
  editing: CargoItem | null;
  itemIndex: number;
  errors: ApiErrorDetail[];
  onSave: (item: CargoItem) => void;
  onCancel: () => void;
  onDraftChange?: () => void;
}

export function CargoItemEditor({
  editing,
  itemIndex,
  errors,
  onSave,
  onCancel,
  onDraftChange,
}: CargoItemEditorProps) {
  const { t } = useI18n();
  const [draft, setDraft] = useState<CargoItem>(editing ?? EMPTY_ITEM);

  useEffect(() => {
    setDraft(editing ?? EMPTY_ITEM);
  }, [editing]);

  function updateNumber(
    field: "length_cm" | "width_cm" | "height_cm" | "unit_weight_kg" | "quantity" | "loading_order",
    value: string,
  ) {
    onDraftChange?.();
    setDraft((current) => ({ ...current, [field]: Number(value) }));
  }

  function errorState(field: keyof CargoItem) {
    const detail = findFieldError(errors, `cargo_items.${itemIndex}.${field}`);
    return {
      detail,
      describedBy: detail ? `cargo-${itemIndex}-${field}-error` : undefined,
    };
  }

  function toggleOrientation(orientation: Orientation) {
    onDraftChange?.();
    setDraft((current) => {
      const selected = current.allowed_orientations.includes(orientation);
      const next = selected
        ? current.allowed_orientations.filter((value) => value !== orientation)
        : [...current.allowed_orientations, orientation];
      return { ...current, allowed_orientations: next };
    });
  }

  function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    onSave({ ...draft, allowed_orientations: [...draft.allowed_orientations] });
    setDraft(EMPTY_ITEM);
  }

  return (
    <form className="cargo-editor" onSubmit={submit} aria-label={t.cargoTitle}>
      <div className="form-grid">
        <label>
          {t.itemId}
          <input
            aria-invalid={Boolean(errorState("id").detail)}
            aria-describedby={errorState("id").describedBy}
            value={draft.id}
            onChange={(event) => {
              onDraftChange?.();
              setDraft((current) => ({ ...current, id: event.target.value }));
            }}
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
            onChange={(event) => updateNumber("length_cm", event.target.value)}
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
            onChange={(event) => updateNumber("width_cm", event.target.value)}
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
            onChange={(event) => updateNumber("height_cm", event.target.value)}
          />
        </label>
        <label>
          {t.unitWeight}
          <input
            aria-invalid={Boolean(errorState("unit_weight_kg").detail)}
            aria-describedby={errorState("unit_weight_kg").describedBy}
            step="any"
            type="number"
            value={draft.unit_weight_kg}
            onChange={(event) => updateNumber("unit_weight_kg", event.target.value)}
          />
        </label>
        <label>
          {t.quantity}
          <input
            aria-invalid={Boolean(errorState("quantity").detail)}
            aria-describedby={errorState("quantity").describedBy}
            step="1"
            type="number"
            value={draft.quantity}
            onChange={(event) => updateNumber("quantity", event.target.value)}
          />
        </label>
        <label>
          {t.loadingOrder}
          <input
            aria-invalid={Boolean(errorState("loading_order").detail)}
            aria-describedby={`stop-group-help${errorState("loading_order").describedBy
              ? ` ${errorState("loading_order").describedBy}` : ""}`}
            min="1"
            step="1"
            type="number"
            value={draft.loading_order}
            onChange={(event) => updateNumber("loading_order", event.target.value)}
          />
        </label>
      </div>
      <p id="stop-group-help">{t.stopGroupHelp}</p>
      {(["id", "length_cm", "width_cm", "height_cm", "unit_weight_kg", "quantity", "loading_order"] as const).map(
        (field) => {
          const detail = errorState(field).detail;
          if (!detail) return null;
          return (
            <p
              className="field-error"
              id={`cargo-${itemIndex}-${field}-error`}
              key={field}
              role="alert"
            >
              <strong>{field}</strong>: {localizedErrorReason(detail, t)}
            </p>
          );
        },
      )}
      <fieldset
        aria-describedby="orientation-help"
        aria-required="true"
        aria-invalid={Boolean(errorState("allowed_orientations").detail)}
      >
        <legend>{t.orientations}</legend>
        <p id="orientation-help">{t.orientationHelp}</p>
        <div className="orientation-grid">
          {ORIENTATIONS.map((orientation) => (
            <label key={orientation}>
              <input
                checked={draft.allowed_orientations.includes(orientation)}
                onChange={() => toggleOrientation(orientation)}
                type="checkbox"
                value={orientation}
              />
              {orientation}
            </label>
          ))}
        </div>
      </fieldset>
      {errorState("allowed_orientations").detail ? (
        <p className="field-error" id={`cargo-${itemIndex}-allowed_orientations-error`} role="alert">
          {localizedErrorReason(errorState("allowed_orientations").detail!, t)}
        </p>
      ) : null}
      <div className="checkbox-row">
        <label>
          <input
            checked={draft.allow_items_above}
            onChange={(event) => {
              onDraftChange?.();
              setDraft((current) => ({ ...current, allow_items_above: event.target.checked }));
            }}
            type="checkbox"
          />
          {t.allowAbove}
        </label>
        <label>
          <input
            checked={draft.allow_items_below}
            onChange={(event) => {
              onDraftChange?.();
              setDraft((current) => ({ ...current, allow_items_below: event.target.checked }));
            }}
            type="checkbox"
          />
          {t.allowBelow}
        </label>
      </div>
      <div className="button-row">
        <button type="submit">
          {editing ? t.saveItem : t.addItem}
        </button>
        {editing ? <button onClick={onCancel} type="button">{t.cancel}</button> : null}
      </div>
    </form>
  );
}
