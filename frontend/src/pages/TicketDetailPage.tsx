import { useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";
import { api } from "../api/client";
import type { TicketDetail, TicketStatus } from "../api/types";
import { CategoryBadge, Confidence, StatusBadge } from "../components/Badge";
import { ErrorState, LoadingState } from "../components/States";

export function TicketDetailPage() {
  const { id } = useParams<{ id: string }>();
  const [ticket, setTicket] = useState<TicketDetail | null>(null);
  const [draft, setDraft] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);
  const [busy, setBusy] = useState<string | null>(null);

  async function load() {
    if (!id) return;
    setLoading(true);
    setError(null);
    try {
      const data = await api.getTicket(id);
      setTicket(data);
      setDraft(data.latest_draft?.draft_text ?? "");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load ticket");
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    void load();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [id]);

  async function run(label: string, fn: () => Promise<TicketDetail>) {
    setBusy(label);
    setError(null);
    try {
      const data = await fn();
      setTicket(data);
      setDraft(data.latest_draft?.draft_text ?? "");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Action failed");
    } finally {
      setBusy(null);
    }
  }

  if (loading) return <LoadingState />;
  if (error && !ticket) return <ErrorState message={error} />;
  if (!ticket || !id) return null;

  return (
    <div className="space-y-6">
      <Link to="/" className="text-sm text-slate-500 hover:text-slate-800">
        Back to queue
      </Link>
      {error && <ErrorState message={error} />}

      <div className="flex flex-wrap items-start justify-between gap-4">
        <div>
          <h2 className="text-xl font-semibold">{ticket.subject}</h2>
          <p className="text-sm text-slate-500">
            {ticket.customer_name} · {ticket.customer_email}
          </p>
        </div>
        <div className="flex flex-wrap items-center gap-2">
          <CategoryBadge value={ticket.category} />
          <StatusBadge value={ticket.status} />
          <span className="text-sm text-slate-500">
            Confidence <Confidence value={ticket.confidence} />
          </span>
        </div>
      </div>

      <section className="grid gap-6 lg:grid-cols-2">
        <div className="space-y-4 rounded-lg border border-slate-200 bg-white p-5">
          <h3 className="text-sm font-semibold uppercase tracking-wide text-slate-500">
            Original ticket
          </h3>
          <p className="whitespace-pre-wrap text-sm leading-6 text-slate-800">{ticket.body}</p>
          <dl className="grid grid-cols-2 gap-3 text-sm">
            <div>
              <dt className="text-slate-500">Priority</dt>
              <dd className="capitalize">{ticket.priority}</dd>
            </div>
            <div>
              <dt className="text-slate-500">Sentiment</dt>
              <dd className="capitalize">{ticket.sentiment}</dd>
            </div>
            <div className="col-span-2">
              <dt className="text-slate-500">Summary</dt>
              <dd>{ticket.summary}</dd>
            </div>
          </dl>
        </div>

        <div className="space-y-4 rounded-lg border border-slate-200 bg-white p-5">
          <div className="flex items-center justify-between">
            <h3 className="text-sm font-semibold uppercase tracking-wide text-slate-500">
              Draft reply
            </h3>
            <span className="text-xs text-slate-500">
              {ticket.latest_draft
                ? `${ticket.latest_draft.source} · ${ticket.latest_draft.status}`
                : "No draft"}
            </span>
          </div>
          <textarea
            rows={12}
            className="w-full rounded-md border border-slate-300 px-3 py-2 text-sm"
            value={draft}
            onChange={(e) => setDraft(e.target.value)}
          />
          <div className="flex flex-wrap gap-2">
            <button
              type="button"
              disabled={busy !== null}
              onClick={() => run("save", () => api.saveDraft(id, draft))}
              className="rounded-md bg-slate-900 px-3 py-1.5 text-sm text-white disabled:opacity-50"
            >
              {busy === "save" ? "Saving…" : "Save draft"}
            </button>
            <button
              type="button"
              disabled={busy !== null}
              onClick={() => run("regen", () => api.regenerateDraft(id))}
              className="rounded-md border border-slate-300 px-3 py-1.5 text-sm disabled:opacity-50"
            >
              {busy === "regen" ? "Regenerating…" : "Regenerate"}
            </button>
            <button
              type="button"
              disabled={busy !== null}
              onClick={() => run("approve", () => api.approveDraft(id))}
              className="rounded-md border border-slate-300 px-3 py-1.5 text-sm disabled:opacity-50"
            >
              {busy === "approve" ? "Approving…" : "Approve"}
            </button>
          </div>
        </div>
      </section>

      <section className="rounded-lg border border-slate-200 bg-white p-5">
        <h3 className="mb-3 text-sm font-semibold uppercase tracking-wide text-slate-500">
          Status
        </h3>
        <div className="flex flex-wrap gap-2">
          {(["open", "pending_review", "resolved"] as TicketStatus[]).map((value) => (
            <button
              key={value}
              type="button"
              disabled={busy !== null || ticket.status === value}
              onClick={() => run("status", () => api.updateStatus(id, value))}
              className="rounded-md border border-slate-300 px-3 py-1.5 text-sm capitalize disabled:opacity-50"
            >
              {value.replace("_", " ")}
            </button>
          ))}
        </div>
      </section>
    </div>
  );
}
