export interface Role {
  id: number;
  code: string;
  name: string;
  description: string;
  is_system: boolean;
  permissions: string[];
}

export interface User {
  id: number;
  email: string;
  full_name: string;
  department: string;
  title: string;
  avatar_color: string;
  is_active: boolean;
  created_at: string | null;
  last_login_at: string | null;
  role: Role | null;
  role_code?: string;
}

export interface LoginResponse {
  access_token: string;
  refresh_token: string;
  token_type: string;
  expires_in: number;
  user: User;
}

export interface DocumentItem {
  id: number;
  title: string;
  description: string;
  doc_type: string;
  category: string;
  status: "uploaded" | "processing" | "processed" | "failed";
  file_name: string;
  file_size: number;
  language: string;
  author: string;
  source: string;
  is_public: boolean;
  version: number;
  processing_error: string;
  created_by: number | null;
  created_at: string | null;
  updated_at: string | null;
  chunk_count: number;
  entity_count: number;
  topics: string[];
  summary: string;
  content?: string;
}

export interface Paginated<T> {
  items: T[];
  total: number;
  page: number;
  page_size: number;
  pages: number;
}

export interface GraphNode {
  id: string;
  label: string;
  type: string;
  color: string;
  size: number;
  source_count: number;
  confidence: number;
  degree: number;
  is_core: boolean;
}

export interface GraphEdge {
  id: string;
  source: string;
  target: string;
  type: string;
  label: string;
  weight: number;
  confidence: number;
  evidence: string;
}

export interface GraphData {
  nodes: GraphNode[];
  edges: GraphEdge[];
  stats: {
    nodes: number;
    edges: number;
    entity_types: Record<string, number>;
    relationship_types: Record<string, number>;
  };
}

export interface SearchResultItem {
  document_id: number;
  title: string;
  snippet: string;
  score: number;
  confidence: number;
  matched_by: string[];
  score_breakdown: Record<string, number>;
  doc_type: string;
  category: string;
  created_at: string | null;
  entities: string[];
  related_documents: { document_id: number; title: string; relation: string; strength: number }[];
  related_entities: { id: number; name: string; type: string }[];
}

export interface SearchResponse {
  query: string;
  mode: string;
  results: SearchResultItem[];
  total: number;
  latency_ms: number;
  explanation?: string;
  suggested_entities: { id: number; name: string; type: string; source_count: number }[];
  expanded_query: string;
}

export interface EntityOut {
  id: number;
  name: string;
  type: string;
  description: string;
  aliases: string[];
  source_count: number;
  confidence: number;
  is_core: boolean;
  degree: number;
  properties: Record<string, any>;
}

export interface Provider {
  id: number;
  name: string;
  provider_type: string;
  base_url: string;
  api_key_masked: string;
  is_default: boolean;
  is_active: boolean;
  supports_chat: boolean;
  supports_embeddings: boolean;
  supports_vision: boolean;
  config: Record<string, any>;
  last_status: string;
  last_error: string;
  last_checked_at: string | null;
}

export interface PromptTemplate {
  id: number;
  name: string;
  description: string;
  purpose: string;
  template: string;
  variables: string[];
  system_prompt: string;
  temperature: number;
  max_tokens: number;
  provider_id: number | null;
  is_public: boolean;
  is_builtin: boolean;
  version: number;
  created_at: string | null;
}

export interface AnswerResponse {
  answer: string;
  mode: string;
  citations: { document_id: number; title: string; snippet: string; score: number }[];
  related_entities: { entity_id: number; name: string; entity_type: string }[];
  graph_paths: { path: { entity_id: number; name: string; type: string }[] }[];
  confidence: number;
  latency_ms: number;
  provider: string;
  model: string;
  tokens_used: number;
  reasoning?: string;
}

export interface AnalyticsSummary {
  documents: number;
  documents_processed: number;
  documents_this_period: number;
  entities: number;
  relationships: number;
  users: number;
  searches: number;
  total_searches: number;
  audit_events: number;
  tokens_used: number;
  categories: number;
  processing_rate: number;
}

export interface AnalyticsResponse {
  summary: AnalyticsSummary;
  charts: Record<string, { name: string; value: number }[] | { date: string; count: number }[]>;
  top_documents: { id: number; title: string; score: number; category: string; doc_type: string; chunk_count: number; entity_count: number; created_at: string | null }[];
  top_entities: { id: number; name: string; type: string; source_count: number; degree: number }[];
  activity: { type: string; action: string; resource: string; user: string; details: any; created_at: string | null }[];
}

export interface NotificationItem {
  id: number;
  title: string;
  message: string;
  category: string;
  link: string;
  is_read: boolean;
  created_at: string | null;
}

export interface AuditLogItem {
  id: number;
  user_email: string;
  action: string;
  resource_type: string;
  resource_id: string;
  details: Record<string, any>;
  ip_address: string;
  status: string;
  created_at: string | null;
}

export interface JobItem {
  id: number;
  task_name: string;
  status: string;
  progress: number;
  message: string;
  error: string;
  result: Record<string, any>;
  created_at: string | null;
  updated_at: string | null;
}
