import { useEffect, useRef, useState } from "react";
import {
  validateComposition,
  validateContainerTemplate,
} from "./api/client";
import {
  ApiError,
  type ApiErrorDetail,
  type CargoEntry,
  type CargoItem,
  type ContainerTemplate,
  type ValidatedComposition,
  type ValidatedContainerTemplate,
} from "./api/types";
import { ApiStatus } from "./components/ApiStatus";
import { CargoItemEditor } from "./components/CargoItemEditor";
import { CargoItemList } from "./components/CargoItemList";
import { CompositionSummary } from "./components/CompositionSummary";
import { ContainerEditor } from "./components/ContainerEditor";
import { ExportControl } from "./components/ExportControl";
import { PhysicalWorkspace } from "./components/PhysicalWorkspace";
import { useI18n } from "./i18n/provider";

const DEFAULT_CONTAINER: ContainerTemplate = {
  id: "CT-1",
  length_cm: 1200,
  width_cm: 240,
  height_cm: 260,
  max_payload_kg: 20000,
};

let nextCargoKey = 1;

function createCargoEntry(item: CargoItem): CargoEntry {
  return { key: `cargo-${nextCargoKey++}`, item };
}

function toErrorDetails(error: unknown, field: string): ApiErrorDetail[] {
  if (error instanceof ApiError && error.details.length > 0) return error.details;
  const code = error instanceof Error ? error.message : "unknown_api_error";
  return [{ field, code, reason: code }];
}

export default function App() {
  const { locale, setLocale, t } = useI18n();
  const [container, setContainer] = useState(DEFAULT_CONTAINER);
  const [canonicalContainer, setCanonicalContainer] =
    useState<ValidatedContainerTemplate | null>(null);
  const [entries, setEntries] = useState<CargoEntry[]>([]);
  const [editingKey, setEditingKey] = useState<string | null>(null);
  const [validated, setValidated] = useState<ValidatedComposition | null>(null);
  const [loading, setLoading] = useState(false);
  const [savingContainer, setSavingContainer] = useState(false);
  const [containerErrors, setContainerErrors] = useState<ApiErrorDetail[]>([]);
  const [compositionErrors, setCompositionErrors] = useState<ApiErrorDetail[]>([]);
  const [containerSuccess, setContainerSuccess] = useState(false);
  const [compositionSuccess, setCompositionSuccess] = useState(false);
  const [physicalRevision, setPhysicalRevision] = useState(0);
  const revisionRef = useRef(0);
  const requestSerialRef = useRef(0);
  const abortRef = useRef<AbortController | null>(null);

  useEffect(() => {
    return () => abortRef.current?.abort();
  }, []);

  function clearStatus() {
    setContainerErrors([]);
    setCompositionErrors([]);
    setContainerSuccess(false);
    setCompositionSuccess(false);
  }

  function invalidateComposition() {
    revisionRef.current += 1;
    setPhysicalRevision((current) => current + 1);
    abortRef.current?.abort();
    setLoading(false);
    setSavingContainer(false);
    setValidated(null);
    clearStatus();
  }

  function changeContainer(draft: ContainerTemplate) {
    invalidateComposition();
    setContainer(draft);
    setCanonicalContainer(null);
  }

  function editingItem(): CargoItem | null {
    return entries.find((entry) => entry.key === editingKey)?.item ?? null;
  }

  function editingIndex(): number {
    const index = entries.findIndex((entry) => entry.key === editingKey);
    return index >= 0 ? index : entries.length;
  }

  async function saveContainer(draft: ContainerTemplate): Promise<void> {
    revisionRef.current += 1;
    const revision = revisionRef.current;
    const serial = ++requestSerialRef.current;
    abortRef.current?.abort();
    setLoading(false);
    const controller = new AbortController();
    abortRef.current = controller;
    setSavingContainer(true);
    clearStatus();
    try {
      const canonical = await validateContainerTemplate(draft, controller.signal);
      if (revision !== revisionRef.current || serial !== requestSerialRef.current) return;
      setCanonicalContainer(canonical);
      setContainerSuccess(true);
    } catch (error) {
      if (revision !== revisionRef.current || serial !== requestSerialRef.current) return;
      setContainerErrors(toErrorDetails(error, "container"));
    } finally {
      if (serial === requestSerialRef.current) {
        setSavingContainer(false);
      }
    }
  }

  function saveItem(item: CargoItem) {
    setEntries((current) => {
      if (!editingKey) return [...current, createCargoEntry(item)];
      return current.map((entry) =>
        entry.key === editingKey ? { ...entry, item } : entry,
      );
    });
    setEditingKey(null);
    invalidateComposition();
  }

  function removeItem(key: string) {
    setEntries((current) => current.filter((entry) => entry.key !== key));
    if (editingKey === key) setEditingKey(null);
    invalidateComposition();
  }

  async function validate() {
    revisionRef.current += 1;
    const revision = revisionRef.current;
    const serial = ++requestSerialRef.current;
    abortRef.current?.abort();
    setSavingContainer(false);
    const controller = new AbortController();
    abortRef.current = controller;
    setLoading(true);
    clearStatus();
    try {
      const result = await validateComposition(
        {
          container_template: container,
          cargo_items: entries.map((entry) => entry.item),
        },
        controller.signal,
      );
      if (revision !== revisionRef.current || serial !== requestSerialRef.current) return;
      setValidated(result);
      setCanonicalContainer(result.container_template);
      setCompositionSuccess(true);
    } catch (error) {
      if (revision !== revisionRef.current || serial !== requestSerialRef.current) return;
      setCompositionErrors(toErrorDetails(error, "composition"));
    } finally {
      if (serial === requestSerialRef.current) {
        setLoading(false);
      }
    }
  }

  return (
    <div className="app-shell">
      <header>
        <div>
          <h1>{t.appTitle}</h1>
          <p>{t.appSubtitle}</p>
        </div>
        <label className="locale-switcher">
          {t.localeLabel}
          <select
            value={locale}
            onChange={(event) => setLocale(event.target.value as "en" | "pt-BR")}
          >
            <option value="en">English</option>
            <option value="pt-BR">Português (Brasil)</option>
          </select>
        </label>
      </header>
      <main>
        <h2 className="page-title">{t.planner}</h2>
        <ContainerEditor
          value={container}
          canonical={canonicalContainer}
          saving={savingContainer}
          errors={[...containerErrors, ...compositionErrors]}
          onChange={changeContainer}
          onSave={saveContainer}
        />
        <ApiStatus
          loading={savingContainer}
          loadingMessage={t.savingContainer}
          errors={containerErrors}
          errorMessage={t.containerError}
          success={containerSuccess}
          successMessage={t.containerSaved}
        />
        <section className="panel" aria-labelledby="cargo-title">
          <h2 id="cargo-title">{t.cargoTitle}</h2>
          <p>{t.cargoDescription}</p>
          <CargoItemEditor
            editing={editingItem()}
            itemIndex={editingIndex()}
            errors={compositionErrors}
            onSave={saveItem}
            onCancel={() => setEditingKey(null)}
          />
          <CargoItemList
            entries={entries}
            validatedItems={validated?.cargo_items}
            onEdit={(key) => {
              setEditingKey(key);
              clearStatus();
            }}
            onRemove={removeItem}
          />
          <button disabled={loading} onClick={validate} type="button">
            {t.validate}
          </button>
          <ApiStatus
            loading={loading}
            errors={compositionErrors}
            success={compositionSuccess}
            successMessage={t.success}
          />
          <ExportControl container={container} entries={entries} revision={physicalRevision} />
        </section>
        <CompositionSummary totals={validated?.totals} />
        <PhysicalWorkspace container={container} entries={entries} revision={physicalRevision} />
      </main>
    </div>
  );
}
