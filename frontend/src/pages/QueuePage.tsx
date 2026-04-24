import { FormEvent, useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { api } from "../api/client";
import type { Category, TicketStatus, TicketSummary } from "../api/types";
import { CATEGORY_LABELS, STATUS_LABELS } from "../api/types";
import { CategoryBadge, Confidence, StatusBadge } from "../components/Badge";
import { EmptyState, ErrorState, LoadingState } from "../components/States";

export function QueuePage() {
  const [items, setItems] = useState<TicketSummary[]>([]);
  const [total, setTotal] = useState(0);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [category, setCategory] = useState<Category | "">("");
  const [status, setStatus] = useState<TicketStatus | "">("");
  const [q, setQ] = useState("");

  async function load(next?: { category?: Category | ""; status?: TicketStatus | ""; q?: string }) {
    setLoading(true);
    setError(null);
    try {
      const data = await api.listTickets({
        category: next?.category ?? category,
        status: next?.status ?? status,
        q: next?.q ?? q,
      });
      setItems(data.items);
      setTotal(data.total);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load tickets");
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    void load();
    // initial load only
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  function onFilter(event: FormEvent) {
    event.preventDefault();
    void load();
  }

  return (
    <div className="space-y-6">
      <div className="flex items-end justify-between gap-4">
        <div>
          <h2 className="text-xl font-semibold">Queue</h2>
          <p className="text-sm text-slate-500">{total} ticket{total === 1 ? "" : "s"}</p>
        </div>
        <Link
          to="/new"
          className="rounded-md bg-slate-900 px-3 py-2 text-sm text-white hover:bg-slate-800"
        >
          New ticket
        </Link>
      </div>

      <form onSubmit={onFilter} className="grid gap-3 rounded-lg border border-slate-200 bg-white p-4 md:grid-cols-4">
        <label className="text-sm">
          <span className="mb-1 block text-slate-500">Category</span>
          <select
            className="w-full rounded-md border border-slate-300 px-2 py-1.5"
            value={category}
            onChange={(e) => setCategory(e.target.value as Category | "")}
          >
            <option value="">All</option>
            {Object.entries(CATEGORY_LABELS).map(([value, label]) => (
              <option key={value} value={value}>
                {label}
              </option>
            ))}
          </select>
        </label>
        <label className="text-sm">
          <span className="mb-1 block text-slate-500">Status</span>
          <select
            className="w-full rounded-md border border-slate-300 px-2 py-1.5"
            value={status}
            onChange={(e) => setStatus(e.target.value as TicketStatus | "")}
          >
            <option value="">All</option>
            {Object.entries(STATUS_LABELS).map(([value, label]) => (
              <option key={value} value={value}>
                {label}
              </option>
            ))}
          </select>
        </label>
        <label className="text-sm md:col-span-1">
          <span className="mb-1 block text-slate-500">Search</span>
          <input
            className="w-full rounded-md border border-slate-300 px-2 py-1.5"
            value={q}
            onChange={(e) => setQ(e.target.value)}
            placeholder="Subject or body"
          />
        </label>
        <div className="flex items-end">
          <button
            type="submit"
            className="w-full rounded-md border border-slate-300 px-3 py-1.5 text-sm hover:bg-slate-50"
          >
            Apply filters
          </button>
        </div>
      </form>

      {error && <ErrorState message={error} />}
      {loading && <LoadingState />}
      {!loading && !error && items.length === 0 && (
        <EmptyState label="No tickets yet. Submit one or run the seed script." />
      )}
      {!loading && items.length > 0 && (
        <div className="overflow-hidden rounded-lg border border-slate-200 bg-white">
          <table className="w-full text-left text-sm">
            <thead className="bg-slate-50 text-xs uppercase tracking-wide text-slate-500">
              <tr>
                <th className="px-4 py-3 font-medium">Subject</th>
                <th className="px-4 py-3 font-medium">Customer</th>
                <th className="px-4 py-3 font-medium">Category</th>
                <th className="px-4 py-3 font-medium">Status</th>
                <th className="px-4 py-3 font-medium">Confidence</th>
              </tr>
            </thead>
            <tbody>
              {items.map((ticket) => (
                <tr key={ticket.id} className="border-t border-slate-100 hover:bg-slate-50">
                  <td className="px-4 py-3">
                    <Link to={`/tickets/${ticket.id}`} className="font-medium text-slate-900 hover:underline">
                      {ticket.subject}
                    </Link>
                    <p className="max-w-md truncate text-xs text-slate-500">{ticket.summary}</p>
                  </td>
                  <td className="px-4 py-3 text-slate-600">{ticket.customer_name}</td>
                  <td className="px-4 py-3">
                    <CategoryBadge value={ticket.category} />
                  </td>
                  <td className="px-4 py-3">
                    <StatusBadge value={ticket.status} />
                  </td>
                  <td className="px-4 py-3">
                    <Confidence value={ticket.confidence} />
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
}
