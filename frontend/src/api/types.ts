export type Category =
  | "billing"
  | "bug_report"
  | "feature_request"
  | "account_access"
  | "technical_support"
  | "other";

export type TicketStatus = "open" | "pending_review" | "resolved";
export type Priority = "low" | "medium" | "high" | "urgent";
export type Sentiment = "frustrated" | "neutral" | "positive";

export interface TicketResponse {
  id: string;
  draft_text: string;
  source: "llm" | "human";
  status: "draft" | "approved";
  model_name: string | null;
  created_at: string;
}

export interface TicketSummary {
  id: string;
  subject: string;
  category: Category;
  priority: Priority;
  sentiment: Sentiment;
  confidence: number;
  status: TicketStatus;
  summary: string;
  customer_name: string;
  customer_email: string;
  created_at: string;
}

export interface TicketDetail extends TicketSummary {
  body: string;
  subcategory: string | null;
  latest_draft: TicketResponse | null;
  responses: TicketResponse[];
}

export interface TicketListResponse {
  items: TicketSummary[];
  total: number;
  limit: number;
  offset: number;
}

export interface StatsResponse {
  by_category: Record<string, number>;
  by_status: Record<string, number>;
  total: number;
}

export const CATEGORY_LABELS: Record<Category, string> = {
  billing: "Billing",
  bug_report: "Bug report",
  feature_request: "Feature request",
  account_access: "Account access",
  technical_support: "Technical support",
  other: "Other",
};

export const STATUS_LABELS: Record<TicketStatus, string> = {
  open: "Open",
  pending_review: "Pending review",
  resolved: "Resolved",
};
