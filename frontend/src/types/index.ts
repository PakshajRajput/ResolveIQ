export type UserRole = "admin" | "manager" | "agent" | "analyst";

export interface User {
  id: string;
  organization_id: string;
  email: string;
  full_name: string;
  role: UserRole;
  department?: string | null;
  is_active: boolean;
  created_at: string;
}

export interface Category {
  id: string;
  name: string;
  description?: string | null;
  department?: string | null;
  sla_hours: number;
  color: string;
  is_active: boolean;
}

export interface OrganizationSettings {
  id: string;
  name: string;
  slug: string;
  high_confidence_threshold: number;
  medium_confidence_threshold: number;
  priority_rules: Record<string, unknown>;
  settings_json: Record<string, unknown>;
}

export interface EntitySpan {
  text: string;
  label: string;
  start: number;
  end: number;
  is_pii?: boolean;
}

export interface TopFeature {
  feature: string;
  contribution: number;
  direction: "supports" | "opposes";
}

export interface Prediction {
  id: string;
  ticket_id: string;
  model_version: string;
  predicted_category: string;
  category_confidence: number;
  category_probabilities?: Record<string, number> | null;
  predicted_priority: string;
  priority_confidence: number;
  priority_probabilities?: Record<string, number> | null;
  sentiment_label: string;
  sentiment_compound: number;
  sentiment_pos: number;
  sentiment_neu: number;
  sentiment_neg: number;
  confidence_band: "high" | "medium" | "low";
  recommended_department?: string | null;
  top_features?: TopFeature[] | null;
  entities?: EntitySpan[] | null;
  keywords?: string[] | null;
  language: string;
  created_at: string;
}

export interface TicketComment {
  id: string;
  ticket_id: string;
  author_id?: string | null;
  author_name: string;
  body: string;
  is_internal: boolean;
  created_at: string;
}

export interface TicketEvent {
  id: string;
  ticket_id: string;
  actor_name: string;
  event_type: string;
  old_value?: string | null;
  new_value?: string | null;
  details?: Record<string, unknown> | null;
  created_at: string;
}

export interface TicketSummary {
  id: string;
  ticket_number: string;
  subject: string;
  description: string;
  customer_id?: string | null;
  customer_name?: string | null;
  channel?: string | null;
  category?: string | null;
  priority: string;
  sentiment?: string | null;
  sentiment_score?: number | null;
  status: string;
  recommended_department?: string | null;
  assigned_agent_id?: string | null;
  assigned_agent_name?: string | null;
  confidence_band?: "high" | "medium" | "low" | null;
  category_confidence?: number | null;
  created_at: string;
  updated_at: string;
  resolved_at?: string | null;
}

export interface TicketDetail extends TicketSummary {
  description_masked?: string | null;
  customer_email?: string | null;
  language: string;
  resolution_summary?: string | null;
  latest_prediction?: Prediction | null;
  comments: TicketComment[];
  events: TicketEvent[];
  feedback_count: number;
}

export interface PaginatedTickets {
  items: TicketSummary[];
  total: number;
  page: number;
  page_size: number;
  total_pages: number;
}

export interface SimilarTicket {
  id: string;
  ticket_number: string;
  subject: string;
  category?: string | null;
  priority: string;
  status: string;
  sentiment?: string | null;
  similarity_score: number;
  similarity_percent: number;
  resolution_summary?: string | null;
  created_at?: string | null;
}

export interface TriageResult {
  model_version: string;
  predicted_category: string;
  category_confidence: number;
  category_probabilities: Record<string, number>;
  predicted_priority: string;
  priority_confidence: number;
  priority_probabilities: Record<string, number>;
  confidence_band: "high" | "medium" | "low";
  recommended_department: string;
  top_features: TopFeature[];
  sentiment: {
    label: string;
    compound: number;
    pos: number;
    neu: number;
    neg: number;
    interpretation: string;
    language: string;
    is_supported: boolean;
  };
  entities: EntitySpan[];
  keywords: string[];
  language: string;
  is_supported_language: boolean;
  similar_tickets: SimilarTicket[];
}

export interface ImportRecord {
  id: string;
  filename: string;
  status: string;
  uploaded_by_name: string;
  column_mapping?: Record<string, string> | null;
  total_records: number;
  imported_records: number;
  rejected_records: number;
  duplicate_records: number;
  missing_descriptions: number;
  missing_labels: number;
  unsupported_language_records: number;
  predictions_generated: number;
  created_at: string;
}

export interface ImportErrorItem {
  id: string;
  row_number: number;
  reason: string;
  raw_snippet?: Record<string, string> | null;
  created_at: string;
}

export interface AnalyticsOverview {
  total_tickets: number;
  open_tickets: number;
  resolved_tickets: number;
  critical_tickets: number;
  escalated_tickets: number;
  negative_sentiment_pct: number;
  avg_resolution_hours: number | null;
  avg_first_response_hours: number | null;
  tickets_by_status: { name: string; count: number }[];
  total_feedback: number;
}

export interface ModelMetricEntry {
  algorithm: string;
  accuracy: number;
  macro_precision: number;
  macro_recall: number;
  macro_f1: number;
  weighted_f1: number;
  report?: Record<string, Record<string, number>>;
  confusion_matrix: number[][];
  labels: string[];
  is_selected: boolean;
}

export interface EvaluationReport {
  model_version?: string;
  trained_at?: string;
  dataset_name?: string;
  dataset_size?: number;
  test_size?: number;
  category: {
    task?: string;
    selected_algorithm?: string;
    labels?: string[];
    models: ModelMetricEntry[];
  };
  priority: {
    task?: string;
    selected_algorithm?: string;
    labels?: string[];
    models: ModelMetricEntry[];
  };
}
