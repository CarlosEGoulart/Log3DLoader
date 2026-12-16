import type { CargoEntry, ValidatedCargoItem } from "../api/types";
import { useI18n } from "../i18n/provider";

interface CargoItemListProps {
  entries: CargoEntry[];
  validatedItems?: ValidatedCargoItem[];
  onEdit: (key: string) => void;
  onRemove: (key: string) => void;
}

export function CargoItemList({
  entries,
  validatedItems = [],
  onEdit,
  onRemove,
}: CargoItemListProps) {
  const { t } = useI18n();

  if (entries.length === 0) return <p className="empty-state">{t.emptyCargo}</p>;

  return (
    <ul className="cargo-list" aria-label={t.cargoTitle}>
      {entries.map((entry, index) => {
        const item = entry.item;
        const validated = validatedItems.find((value) => value.id === item.id);
        return (
          <li key={entry.key}>
            <div className="cargo-list__header">
              <strong>{item.id}</strong>
              <span>
                {item.quantity} × ({item.length_cm} × {item.width_cm} × {item.height_cm} cm)
              </span>
              <span>{item.unit_weight_kg} kg</span>
              <button
                aria-label={`${t.editItem} ${item.id}`}
                onClick={() => onEdit(entry.key)}
                type="button"
              >
                {t.editItem}
              </button>
              <button
                aria-label={`${t.removeItem} ${item.id}`}
                onClick={() => onRemove(entry.key)}
                type="button"
              >
                {t.removeItem}
              </button>
            </div>
            {validated ? (
              <table>
                <caption>{t.dimensions}</caption>
                <thead>
                  <tr>
                    <th scope="col">{t.orientation}</th>
                    <th scope="col">{t.xAxis}</th>
                    <th scope="col">{t.yAxis}</th>
                    <th scope="col">{t.zAxis}</th>
                  </tr>
                </thead>
                <tbody>
                  {validated.orientation_dimensions.map((dimension) => (
                    <tr key={dimension.orientation}>
                      <th scope="row">{dimension.orientation}</th>
                      <td>{dimension.x_mm}</td>
                      <td>{dimension.y_mm}</td>
                      <td>{dimension.z_mm}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            ) : null}
            <span className="visually-hidden">{index + 1}</span>
          </li>
        );
      })}
    </ul>
  );
}
