import { useEffect, useState } from "react";
import { api } from "../api/client";
import type { StatsResponse } from "../api/types";
import { CATEGORY_LABELS, STATUS_LABELS } from "../api/types";
import { EmptyState, ErrorState, LoadingState } from "../components/States";

function Bars({
  data,
  labels,
}: {
  data: Record<string, number>;
  labels: Record<string, string>;
}) {
  const max = Math.max(1, ...Object.values(data));
  return (
    <ul className="space-y-3">
      {Object.entries(data).map(([key, count]) => (
        <li key={key}>
          <div className="mb-1 flex justify-between text-sm">
            <span>{labels[key] ?? key}</span>
            <span className="text-slate-500">{count}</span>
          </div>
          <div className="h-2 rounded bg-slate-100">
            <div
              className="h-2 rounded bg-slate-800"
              style={{ width: `${(count / max) * 100}%` }}
            />
          </div>
        </li>
      ))}
    </ul>
  );
}

export function StatsPage() {
  const [stats, setStats] = useState<StatsResponse | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    api
      .stats()
      .then(setStats)
      .catch((err: unknown) => setError(err instanceof Error ? err.message : "Failed to load stats"))
      .finally(() => setLoading(false));
  }, []);

  if (loading) return <LoadingState />;
  if (error) return <ErrorState message={error} />;
  if (!stats || stats.total === 0) {
    return <EmptyState label="No tickets yet, so there are no aggregates to show." />;
  }

  return (
    <div className="space-y-6">
      <div>
        <h2 className="text-xl font-semibold">Analytics</h2>
        <p className="text-sm text-slate-500">Counts from PostgreSQL, not a second model call.</p>
      </div>
      <p className="text-3xl font-semibold">{stats.total}</p>
      <p className="text-sm text-slate-500">Total tickets</p>
      <div className="grid gap-6 md:grid-cols-2">
        <section className="rounded-lg border border-slate-200 bg-white p-5">
          <h3 className="mb-4 text-sm font-semibold uppercase tracking-wide text-slate-500">
            By category
          </h3>
          <Bars data={stats.by_category} labels={CATEGORY_LABELS} />
        </section>
        <section className="rounded-lg border border-slate-200 bg-white p-5">
          <h3 className="mb-4 text-sm font-semibold uppercase tracking-wide text-slate-500">
            By status
          </h3>
          <Bars data={stats.by_status} labels={STATUS_LABELS} />
        </section>
      </div>
    </div>
  );
}
