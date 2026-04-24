import type {
  Category,
  StatsResponse,
  TicketDetail,
  TicketListResponse,
  TicketStatus,
} from "./types";

const BASE = import.meta.env.VITE_API_URL ?? "";

export function buildTicketQuery(params: {
  category?: Category | "";
  status?: TicketStatus | "";
  q?: string;
  limit?: number;
  offset?: number;
}): string {
  const search = new URLSearchParams();
  if (params.category) search.set("category", params.category);
  if (params.status) search.set("status", params.status);
  if (params.q?.trim()) search.set("q", params.q.trim());
  if (params.limit != null) search.set("limit", String(params.limit));
  if (params.offset != null) search.set("offset", String(params.offset));
  const qs = search.toString();
  return qs ? `?${qs}` : "";
}

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const response = await fetch(`${BASE}${path}`, {
    ...init,
    headers: {
      "Content-Type": "application/json",
      "X-Actor": "dashboard",
      ...(init?.headers ?? {}),
    },
  });
  if (!response.ok) {
    let detail = response.statusText;
    try {
      const body = await response.json();
      detail = typeof body.detail === "string" ? body.detail : JSON.stringify(body.detail);
    } catch {
      /* keep statusText */
    }
    throw new Error(detail || `Request failed (${response.status})`);
  }
  return response.json() as Promise<T>;
}

export const api = {
  listTickets: (params: {
    category?: Category | "";
    status?: TicketStatus | "";
    q?: string;
  }) => request<TicketListResponse>(`/api/tickets${buildTicketQuery(params)}`),

  getTicket: (id: string) => request<TicketDetail>(`/api/tickets/${id}`),

  createTicket: (payload: { name: string; email: string; subject: string; body: string }) =>
    request<TicketDetail>("/api/tickets", {
      method: "POST",
      body: JSON.stringify(payload),
    }),

  updateStatus: (id: string, status: TicketStatus) =>
    request<TicketDetail>(`/api/tickets/${id}`, {
      method: "PATCH",
      body: JSON.stringify({ status }),
    }),

  saveDraft: (id: string, text: string) =>
    request<TicketDetail>(`/api/tickets/${id}/draft`, {
      method: "POST",
      body: JSON.stringify({ text, regenerate: false }),
    }),

  regenerateDraft: (id: string) =>
    request<TicketDetail>(`/api/tickets/${id}/draft`, {
      method: "POST",
      body: JSON.stringify({ regenerate: true }),
    }),

  approveDraft: (id: string) =>
    request<TicketDetail>(`/api/tickets/${id}/approve`, { method: "POST" }),

  stats: () => request<StatsResponse>("/api/stats"),
};
