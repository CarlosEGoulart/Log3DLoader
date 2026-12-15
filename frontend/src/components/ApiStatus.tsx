import type { ApiErrorDetail } from "../api/types";
import { useI18n } from "../i18n/provider";
import { localizedErrorReason } from "./apiErrors";

interface ApiStatusProps {
  loading: boolean;
  loadingMessage?: string;
  errors: ApiErrorDetail[];
  errorMessage?: string;
  success: boolean;
  successMessage: string;
}

function ErrorDetail({ detail }: { detail: ApiErrorDetail }) {
  const { t } = useI18n();
  return (
    <li>
      <strong>{detail.field}</strong>: {localizedErrorReason(detail, t)}{" "}
      <code>[{detail.code}]</code>
      {detail.value !== undefined && detail.value !== null ? (
        <code> ({String(detail.value)})</code>
      ) : null}
    </li>
  );
}

export function ApiStatus({
  loading,
  loadingMessage,
  errors,
  errorMessage,
  success,
  successMessage,
}: ApiStatusProps) {
  const { t } = useI18n();
  return (
    <div className="api-status" aria-live="polite">
      {loading ? <p role="status">{loadingMessage ?? t.loading}</p> : null}
      {errors.length > 0 ? (
        <div className="api-status__error" role="alert">
          <p>{errorMessage ?? t.error}</p>
          <ul>
            {errors.map((detail) => (
              <ErrorDetail detail={detail} key={`${detail.field}:${detail.code}`} />
            ))}
          </ul>
        </div>
      ) : null}
      {success ? <p className="api-status__success" role="status">{successMessage}</p> : null}
    </div>
  );
}
