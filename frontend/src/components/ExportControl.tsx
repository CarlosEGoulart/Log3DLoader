import { useEffect, useRef, useState } from "react";
import { exportComposition } from "../api/client";
import {
  ApiError,
  type ApiErrorDetail,
  type CargoEntry,
  type ContainerTemplate,
} from "../api/types";
import { useI18n } from "../i18n/provider";
import { ApiStatus } from "./ApiStatus";

interface Props {
  container: ContainerTemplate;
  entries: CargoEntry[];
  revision: number;
}

const FILENAME = "load-plan.xlsx";

export function ExportControl({ container, entries, revision }: Props) {
  const { t } = useI18n();
  const [loading, setLoading] = useState(false);
  const [errors, setErrors] = useState<ApiErrorDetail[]>([]);
  const [success, setSuccess] = useState(false);
  const serial = useRef(0);
  const controller = useRef<AbortController | null>(null);

  useEffect(() => () => controller.current?.abort(), []);

  useEffect(() => {
    serial.current += 1;
    controller.current?.abort();
    controller.current = null;
    setLoading(false);
    setErrors([]);
    setSuccess(false);
  }, [container, entries, revision]);

  async function download() {
    const request = ++serial.current;
    controller.current?.abort();
    const abort = new AbortController();
    controller.current = abort;
    setLoading(true);
    setErrors([]);
    setSuccess(false);
    try {
      const workbook = await exportComposition({
        container_template: container,
        cargo_items: entries.map(({ item }) => item),
      }, abort.signal);
      if (request !== serial.current) return;
      const url = URL.createObjectURL(workbook);
      const link = document.createElement("a");
      link.href = url;
      link.download = FILENAME;
      try {
        document.body.appendChild(link);
        link.click();
        setSuccess(true);
      } finally {
        link.remove();
        URL.revokeObjectURL(url);
      }
    } catch (error) {
      if (request !== serial.current) return;
      setErrors(error instanceof ApiError && error.details.length
        ? error.details
        : [{ field: "export", code: "network_error", reason: String(error) }]);
    } finally {
      if (request === serial.current) setLoading(false);
    }
  }

  return (
    <div className="export-control">
      <button type="button" onClick={download} disabled={loading}>{t.exportXlsx}</button>
      <ApiStatus
        loading={loading}
        loadingMessage={t.exportLoading}
        errors={errors}
        errorMessage={t.exportError}
        success={success}
        successMessage={t.exportSuccess}
      />
    </div>
  );
}
