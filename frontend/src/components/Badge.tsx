import type { Category, TicketStatus } from "../api/types";
import { CATEGORY_LABELS, STATUS_LABELS } from "../api/types";

export function CategoryBadge({ value }: { value: Category }) {
  return (
    <span className="inline-flex rounded border border-slate-200 bg-white px-2 py-0.5 text-xs text-slate-700">
      {CATEGORY_LABELS[value]}
    </span>
  );
}

export function StatusBadge({ value }: { value: TicketStatus }) {
  const pending = value === "pending_review";
  return (
    <span
      className={`inline-flex rounded px-2 py-0.5 text-xs ${
        pending
          ? "bg-amber-100 text-amber-900"
          : value === "resolved"
            ? "bg-slate-200 text-slate-700"
            : "bg-emerald-50 text-emerald-800"
      }`}
    >
      {STATUS_LABELS[value]}
    </span>
  );
}

export function Confidence({ value }: { value: number }) {
  const pct = Math.round(value * 100);
  const low = value < 0.7;
  return (
    <span className={low ? "font-medium text-amber-800" : "text-slate-700"}>
      {pct}%
    </span>
  );
}
