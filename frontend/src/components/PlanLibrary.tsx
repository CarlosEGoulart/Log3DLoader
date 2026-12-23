import { useEffect, useRef, useState } from "react";
import {
  createPlan, deletePlan, duplicatePlan, getPlan, listPlans, renamePlan, savePlan,
  type ManualDraft,
} from "../api/client";
import { ApiError, type StoredPlan, type ValidatedComposition } from "../api/types";
import { useI18n } from "../i18n/provider";

function manual(composition: ValidatedComposition): ManualDraft {
  return {
    container_template: {
      id: composition.container_template.id,
      length_cm: Number(composition.container_template.length_cm),
      width_cm: Number(composition.container_template.width_cm),
      height_cm: Number(composition.container_template.height_cm),
      max_payload_kg: Number(composition.container_template.max_payload_kg),
    },
    cargo_items: composition.cargo_items.map((item) => ({
      id: item.id,
      length_cm: Number(item.length_cm),
      width_cm: Number(item.width_cm),
      height_cm: Number(item.height_cm),
      unit_weight_kg: Number(item.unit_weight_kg),
      quantity: item.quantity,
      allowed_orientations: [...item.allowed_orientations],
      allow_items_above: item.allow_items_above,
      allow_items_below: item.allow_items_below,
      loading_order: item.loading_order,
    })),
  };
}

function fingerprint(draft: ManualDraft): string {
  return JSON.stringify(draft);
}

interface Props {
  draft: ManualDraft;
  editorDraftDirty: boolean;
  onOpen: (composition: ValidatedComposition) => void;
}

export function PlanLibrary({ draft, editorDraftDirty, onOpen }: Props) {
  const { t } = useI18n();
  const [visible, setVisible] = useState(false);
  const [plans, setPlans] = useState<StoredPlan[]>([]);
  const [active, setActive] = useState<StoredPlan | null>(null);
  const [baseline, setBaseline] = useState<string | null>(null);
  const initial = useRef(fingerprint(draft));
  const draftRef = useRef(draft);
  draftRef.current = draft;
  const editorDirtyRef = useRef(editorDraftDirty);
  editorDirtyRef.current = editorDraftDirty;
  const [name, setName] = useState("");
  const [busy, setBusy] = useState(false);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [success, setSuccess] = useState("");
  const requestId = useRef(0);
  const mounted = useRef(true);
  const listAbort = useRef<AbortController | null>(null);

  useEffect(() => () => {
    mounted.current = false;
    requestId.current += 1;
    listAbort.current?.abort();
  }, []);

  const dirty = editorDraftDirty || fingerprint(draft) !== (baseline ?? initial.current);

  async function refresh() {
    listAbort.current?.abort();
    const controller = new AbortController();
    listAbort.current = controller;
    const serial = ++requestId.current;
    setLoading(true);
    setError("");
    try {
      const result = await listPlans(controller.signal);
      if (mounted.current && serial === requestId.current) setPlans(result);
    } catch (cause) {
      if (mounted.current && serial === requestId.current && !controller.signal.aborted) {
        setError(cause instanceof ApiError && cause.code === "plan_conflict"
          ? t.plansConflict : t.plansError);
      }
    } finally {
      if (mounted.current && serial === requestId.current) setLoading(false);
    }
  }

  async function action(operation: () => Promise<boolean | void>) {
    if (busy || loading) return;
    setBusy(true);
    setError("");
    setSuccess("");
    try {
      const completed = await operation();
      if (mounted.current && completed !== false) setSuccess(t.plansReady);
    } catch (cause) {
      if (mounted.current) setError(
        cause instanceof ApiError && cause.code === "plan_conflict"
          ? t.plansConflict : t.plansError,
      );
    } finally {
      if (mounted.current) setBusy(false);
    }
  }

  function upsert(plan: StoredPlan) {
    setPlans((current) =>
      [...current.filter((item) => item.id !== plan.id), plan]
        .sort((left, right) => left.name.localeCompare(right.name)),
    );
  }

  async function create() {
    const label = name.trim();
    if (!label || editorDraftDirty) return;
    const snapshot = fingerprint(draft);
    await action(async () => {
      const result = await createPlan(label, draft);
      if (!mounted.current) return;
      upsert(result);
      setActive(result);
      setBaseline(snapshot);
      setName("");
    });
  }

  async function save() {
    if (!active || editorDraftDirty) return;
    const snapshot = fingerprint(draft);
    await action(async () => {
      const result = await savePlan(active.id, draft, active.revision);
      if (!mounted.current) return;
      upsert(result);
      setActive(result);
      setBaseline(snapshot);
    });
  }

  async function open(plan: StoredPlan) {
    if (dirty && !window.confirm(t.plansConfirmDiscard)) return;
    const snapshot = fingerprint(draft);
    const editorSnapshot = editorDraftDirty;
    await action(async () => {
      const result = await getPlan(plan.id);
      if (!mounted.current) return;
      if ((snapshot !== fingerprint(draftRef.current)
        || editorSnapshot !== editorDirtyRef.current)
        && !window.confirm(t.plansConfirmDiscard)) return false;
      onOpen(result.composition);
      setActive(result);
      setBaseline(fingerprint(manual(result.composition)));
    });
  }

  async function duplicate(plan: StoredPlan) {
    const label = name.trim();
    if (!label) return;
    await action(async () => {
      const result = await duplicatePlan(plan.id, label);
      if (!mounted.current) return;
      upsert(result);
      setName("");
    });
  }

  async function rename(plan: StoredPlan) {
    const label = name.trim();
    if (!label) return;
    await action(async () => {
      const result = await renamePlan(plan.id, label, plan.revision);
      if (!mounted.current) return;
      upsert(result);
      if (active?.id === plan.id) setActive(result);
      setName("");
    });
  }

  async function remove(plan: StoredPlan) {
    if (!window.confirm(t.plansConfirmDelete)) return;
    await action(async () => {
      await deletePlan(plan.id, plan.revision);
      if (!mounted.current) return;
      setPlans((current) => current.filter((item) => item.id !== plan.id));
      if (active?.id === plan.id) {
        setActive(null);
        setBaseline(null);
        initial.current = fingerprint(draft);
      }
    });
  }

  return (
    <>
      <button
        type="button"
        disabled={busy || loading}
        aria-expanded={visible}
        aria-controls="plan-library"
        onClick={() => {
          if (!visible) void refresh();
          setVisible(!visible);
        }}
      >
        {visible ? t.plansCloseLibrary : t.plansOpenLibrary}
      </button>
      {visible && (
        <section id="plan-library" className="panel plan-library" aria-labelledby="plans-title">
          <h2 id="plans-title">{t.plansTitle}</h2>
          {active && <p>{active.name} · v{active.revision}{dirty ? ` — ${t.plansUnsaved}` : ""}</p>}
          {editorDraftDirty && <p role="status">{t.plansFinishCargo}</p>}
          <div className="button-row">
            <label>{t.plansName}
              <input value={name} maxLength={100} onChange={(event) => setName(event.target.value)} />
            </label>
            <button type="button" disabled={busy || loading || !name.trim() || editorDraftDirty}
              onClick={() => void create()}>
              {t.plansCreate}
            </button>
            <button type="button" disabled={busy || loading || !active || editorDraftDirty}
              onClick={() => void save()}>
              {t.plansSave}
            </button>
            <button type="button" disabled={busy || loading} onClick={() => void refresh()}>
              {t.plansRefresh}
            </button>
          </div>
          {loading && <p role="status">{t.plansLoading}</p>}
          {error && <p role="alert">{error}</p>}
          {success && <p role="status">{success}</p>}
          {!loading && plans.length === 0 && <p className="empty-state">{t.plansEmpty}</p>}
          {plans.length > 0 && (
            <ul className="plan-list">
              {plans.map((plan) => (
                <li key={plan.id}>
                  <strong>{plan.name} · v{plan.revision}</strong>
                  <div className="button-row">
                    <button type="button" disabled={busy || loading}
                      aria-label={`${t.plansOpen} ${plan.name}`} onClick={() => void open(plan)}>
                      {t.plansOpen}
                    </button>
                    <button type="button" disabled={busy || loading || !name.trim()}
                      aria-label={`${t.plansDuplicate} ${plan.name}`} onClick={() => void duplicate(plan)}>
                      {t.plansDuplicate}
                    </button>
                    <button type="button" disabled={busy || loading || !name.trim()}
                      aria-label={`${t.plansRename} ${plan.name}`} onClick={() => void rename(plan)}>
                      {t.plansRename}
                    </button>
                    <button type="button" disabled={busy || loading}
                      aria-label={`${t.plansDelete} ${plan.name}`} onClick={() => void remove(plan)}>
                      {t.plansDelete}
                    </button>
                  </div>
                </li>
              ))}
            </ul>
          )}
        </section>
      )}
    </>
  );
}
