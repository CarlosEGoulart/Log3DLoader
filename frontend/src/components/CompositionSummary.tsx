import type { CompositionTotals } from "../api/types";
import { useI18n } from "../i18n/provider";

export function CompositionSummary({ totals }: { totals?: CompositionTotals }) {
  const { t } = useI18n();
  if (!totals) return null;
  return (
    <section className="summary" aria-labelledby="summary-title">
      <h2 id="summary-title">{t.summaryTitle}</h2>
      <dl>
        <div><dt>{t.cargoTypes}</dt><dd>{totals.cargo_type_count}</dd></div>
        <div><dt>{t.pieces}</dt><dd>{totals.piece_count}</dd></div>
        <div><dt>{t.totalWeight}</dt><dd>{totals.total_weight_kg}</dd></div>
        <div><dt>{t.totalVolume}</dt><dd>{totals.total_volume_cm3}</dd></div>
      </dl>
    </section>
  );
}
