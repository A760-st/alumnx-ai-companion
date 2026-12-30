const API_URL = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

export interface Conversation {
  id: string;
  title: string;
  category?: string;
  created_at: string;
  updated_at: string;
}

export interface SourceRef {
  title: string;
  section?: string;
  score?: number;
}

export interface Message {
  id: string;
  conversation_id: string;
  role: "user" | "assistant" | "system";
  content: string;
  sources?: SourceRef[];
  created_at: string;
}

export interface TokenUsageSummary {
  input_tokens: number;
  output_tokens: number;
  total_tokens: number;
  is_estimated: boolean;
  estimated_cost_usd: number;
  model_name: string;
  duration_ms: number;
}

export interface JobRecommendation {
  id: string;
  job_title: string;
  company: string;
  job_url: string;
  match_score: number;
  matching_skills: string[];
  missing_skills: string[];
  experience_compatibility?: string;
  reasoning: string;
}

export interface ResumeUploadResponse {
  resume_id: string;
  filename: string;
  candidate_profile: Record<string, unknown>;
  job_recommendations: JobRecommendation[];
  mcp_status: string;
  mcp_error?: string;
}

export interface AnalyticsSummary {
  total_conversations: number;
  total_messages: number;
  questions_by_category: { category: string; count: number }[];
  human_feedback_distribution: { rating: string; count: number }[];
  ai_sentiment_distribution: { sentiment: string; count: number }[];
  tokens: {
    input_tokens: number;
    output_tokens: number;
    total_tokens: number;
    estimated_cost_usd: number;
  };
  avg_response_time_ms: number;
}

async function apiFetch<T>(path: string, options: RequestInit = {}): Promise<T> {
  const token = typeof window !== "undefined" ? localStorage.getItem("alumnx_token") : null;
  const headers: Record<string, string> = {
    ...(options.headers as Record<string, string>),
  };
  if (token) {
    headers["Authorization"] = `Bearer ${token}`;
  }
  if (!(options.body instanceof FormData) && !headers["Content-Type"]) {
    headers["Content-Type"] = "application/json";
  }

  const res = await fetch(`${API_URL}${path}`, { ...options, headers });
  if (!res.ok) {
    const errText = await res.text();
    throw new Error(errText || `Request failed (${res.status})`);
  }
  return res.json();
}

export const api = {
  login: (email: string, full_name?: string) =>
    apiFetch<{ access_token: string; user_id: string; email: string; full_name?: string }>(
      "/api/auth/token",
      { method: "POST", body: JSON.stringify({ email, full_name }) }
    ),
  getMe: () => apiFetch<{ id: string; email: string; full_name?: string }>("/api/auth/me"),
  getConversations: () => apiFetch<Conversation[]>("/api/chat/conversations"),
  createConversation: (title = "New Conversation") =>
    apiFetch<Conversation>("/api/chat/conversations", {
      method: "POST",
      body: JSON.stringify({ title }),
    }),
  getMessages: (conversationId: string) =>
    apiFetch<Message[]>(`/api/chat/conversations/${conversationId}/messages`),
  deleteConversation: (conversationId: string) =>
    apiFetch<{ deleted: boolean }>(`/api/chat/conversations/${conversationId}`, {
      method: "DELETE",
    }),
  sendMessage: (message: string, conversationId?: string) =>
    apiFetch<{
      conversation_id: string;
      user_message: Message;
      assistant_message: Message;
      sources: SourceRef[];
      token_usage: TokenUsageSummary;
      execution_id: string;
    }>("/api/chat/send", {
      method: "POST",
      body: JSON.stringify({ message, conversation_id: conversationId }),
    }),
  uploadResume: (file: File, conversationId?: string) => {
    const form = new FormData();
    form.append("file", file);
    if (conversationId) form.append("conversation_id", conversationId);
    return apiFetch<ResumeUploadResponse>("/api/resumes/upload", {
      method: "POST",
      body: form,
    });
  },
  submitFeedback: (
    conversationId: string,
    messageId: string,
    rating: "happy" | "neutral" | "not_happy"
  ) =>
    apiFetch("/api/analytics/feedback", {
      method: "POST",
      body: JSON.stringify({ conversation_id: conversationId, message_id: messageId, rating }),
    }),
  getAnalytics: () => apiFetch<AnalyticsSummary>("/api/analytics/summary"),
  getAnalyticsOverview: (days?: number) =>
    apiFetch<Record<string, unknown>>(
      days ? `/api/analytics/overview?days=${days}` : "/api/analytics/overview"
    ),
  getObservability: () => apiFetch<Record<string, unknown>>("/api/analytics/observability"),
  updateResumeProfile: (
    resumeId: string,
    payload: {
      candidate_name?: string;
      skills: string[];
      programming_languages: string[];
      frameworks: string[];
      summary?: string;
    }
  ) =>
    apiFetch<{ updated: boolean; resume_id: string; skills: string[] }>(
      `/api/resumes/${resumeId}/profile`,
      { method: "PUT", body: JSON.stringify(payload) }
    ),
  deleteResume: (resumeId: string) =>
    apiFetch<{ deleted: boolean; resume_id: string }>(`/api/resumes/${resumeId}`, {
      method: "DELETE",
    }),
  searchJobsByKeyword: (keyword: string, top_n = 10) =>
    apiFetch<{ status: string; jobs: Record<string, unknown>[]; error?: string }>(
      "/api/resumes/search-jobs",
      { method: "POST", body: JSON.stringify({ keyword, top_n }) }
    ),
  generateCareerRoadmap: (job_title: string, missing_skills: string[]) =>
    apiFetch<{
      job_title: string;
      roadmap: {
        priority_skill: string;
        why_it_matters: string;
        learning_activity: string;
        practical_project: string;
        status: string;
      }[];
    }>("/api/resumes/career-roadmap", {
      method: "POST",
      body: JSON.stringify({ job_title, missing_skills }),
    }),
  getHealth: () =>
    apiFetch<{
      status: string;
      database: string;
      gemini_configured: boolean;
      mcp_configured: boolean;
    }>("/health"),
};
