import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { api } from "./api";
import type {
  AnalyticsResponse, AnswerResponse, AuditLogItem, DocumentItem, EntityOut,
  GraphData, JobItem, NotificationItem, Paginated, Provider, PromptTemplate, User,
} from "./types";

// ---- Auth ----
export function useLogin() {
  return useMutation({
    mutationFn: async (creds: { email: string; password: string }) => {
      const { data } = await api.post("/auth/login", creds);
      localStorage.setItem("ses_access", data.access_token);
      localStorage.setItem("ses_refresh", data.refresh_token);
      return data;
    },
  });
}

export function useRegister() {
  return useMutation({
    mutationFn: async (payload: Record<string, any>) => {
      const { data } = await api.post("/auth/register", payload);
      localStorage.setItem("ses_access", data.access_token);
      localStorage.setItem("ses_refresh", data.refresh_token);
      return data;
    },
  });
}

export function useMe() {
  return useQuery({
    queryKey: ["me"],
    queryFn: async () => (await api.get<User>("/auth/me")).data,
    retry: false,
  });
}

// ---- Dashboard ----
export function useDashboard(days = 30) {
  return useQuery({
    queryKey: ["dashboard", days],
    queryFn: async () => (await api.get<AnalyticsResponse>(`/analytics/dashboard?days=${days}`)).data,
  });
}

// ---- Documents ----
export function useDocuments(params: Record<string, any> = {}) {
  const qs = new URLSearchParams(params as any).toString();
  return useQuery({
    queryKey: ["documents", qs],
    queryFn: async () => (await api.get<Paginated<DocumentItem>>(`/documents?${qs}`)).data,
  });
}

export function useDocument(id: number | string | undefined) {
  return useQuery({
    queryKey: ["document", id],
    enabled: !!id,
    queryFn: async () => (await api.get<DocumentItem>(`/documents/${id}`)).data,
  });
}

export function useDocumentFilters() {
  return useQuery({
    queryKey: ["document-filters"],
    queryFn: async () => (await api.get("/documents/filters")).data,
  });
}

export function useCreateDocument() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: async (payload: Record<string, any>) =>
      (await api.post("/documents/create", payload)).data,
    onSuccess: () => qc.invalidateQueries({ queryKey: ["documents"] }),
  });
}

export function useUploadDocument() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: async (form: FormData) => {
      const { data } = await api.post("/documents/upload", form, {
        headers: { "Content-Type": "multipart/form-data" },
      });
      return data;
    },
    onSuccess: () => qc.invalidateQueries({ queryKey: ["documents"] }),
  });
}

export function useDeleteDocument() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: async (id: number) => (await api.delete(`/documents/${id}`)).data,
    onSuccess: () => qc.invalidateQueries({ queryKey: ["documents"] }),
  });
}

export function useReprocessDocument() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: async (id: number) => (await api.post(`/documents/${id}/process`)).data,
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ["documents"] });
      qc.invalidateQueries({ queryKey: ["graph"] });
    },
  });
}

// ---- Graph ----
export function useGraph(params: Record<string, any> = {}) {
  const qs = new URLSearchParams(params as any).toString();
  return useQuery({
    queryKey: ["graph", qs],
    queryFn: async () => (await api.get<GraphData>(`/graph/query?${qs}`)).data,
    refetchInterval: 30000,
  });
}

export function useEntities(q = "", etype = "") {
  return useQuery({
    queryKey: ["entities", q, etype],
    queryFn: async () => (await api.get<EntityOut[]>(`/graph/entities?q=${q}&etype=${etype}`)).data,
  });
}

export function useCentrality(metric: string) {
  return useQuery({
    queryKey: ["centrality", metric],
    queryFn: async () =>
      (await api.get<{ entity_id: number; name: string; type: string; score: number }[]>(
        `/graph/centrality/${metric}?limit=15`
      )).data,
  });
}

export function useCommunities() {
  return useQuery({
    queryKey: ["communities"],
    queryFn: async () => (await api.get("/graph/communities?method=louvain")).data,
  });
}

export function usePath(source: number, target: number) {
  return useQuery({
    queryKey: ["path", source, target],
    enabled: source > 0 && target > 0,
    queryFn: async () =>
      (await api.get(`/graph/path?source_id=${source}&target_id=${target}&max_depth=6`)).data,
  });
}

// ---- Search ----
export function useSearch(payload: Record<string, any> | null) {
  return useQuery({
    queryKey: ["search", payload],
    enabled: !!payload?.query,
    queryFn: async () => (await api.post("/search", payload)).data,
  });
}

export function useSearchSuggest(q: string) {
  return useQuery({
    queryKey: ["suggest", q],
    enabled: q.length > 1,
    queryFn: async () => (await api.get(`/search/suggest?q=${encodeURIComponent(q)}`)).data,
  });
}

// ---- Assistant ----
export function useAsk() {
  return useMutation({
    mutationFn: async (payload: Record<string, any>) =>
      (await api.post<AnswerResponse>("/assistant/ask", payload)).data,
  });
}

export function useSummarize() {
  return useMutation({
    mutationFn: async (payload: { document_id: number; style: string }) =>
      (await api.post("/assistant/summarize", payload)).data,
  });
}

// ---- AI Providers ----
export function useProviders() {
  return useQuery({
    queryKey: ["providers"],
    queryFn: async () => (await api.get<Provider[]>("/ai/providers")).data,
  });
}

export function useProviderTypes() {
  return useQuery({
    queryKey: ["provider-types"],
    queryFn: async () => (await api.get("/ai/providers/types")).data,
  });
}

export function useProviderMutations() {
  const qc = useQueryClient();
  const invalidate = () => qc.invalidateQueries({ queryKey: ["providers"] });
  return {
    create: useMutation({
      mutationFn: async (payload: Record<string, any>) => (await api.post("/ai/providers", payload)).data,
      onSuccess: invalidate,
    }),
    update: useMutation({
      mutationFn: async ({ id, payload }: { id: number; payload: Record<string, any> }) =>
        (await api.patch(`/ai/providers/${id}`, payload)).data,
      onSuccess: invalidate,
    }),
    remove: useMutation({
      mutationFn: async (id: number) => (await api.delete(`/ai/providers/${id}`)).data,
      onSuccess: invalidate,
    }),
    test: useMutation({
      mutationFn: async (payload: Record<string, any>) =>
        (await api.post("/ai/providers/test", payload)).data,
    }),
  };
}

// ---- Prompts ----
export function usePrompts() {
  return useQuery({
    queryKey: ["prompts"],
    queryFn: async () => (await api.get<PromptTemplate[]>("/ai/prompts")).data,
  });
}

export function usePromptMutations() {
  const qc = useQueryClient();
  const invalidate = () => qc.invalidateQueries({ queryKey: ["prompts"] });
  return {
    create: useMutation({
      mutationFn: async (payload: Record<string, any>) => (await api.post("/ai/prompts", payload)).data,
      onSuccess: invalidate,
    }),
    update: useMutation({
      mutationFn: async ({ id, payload }: { id: number; payload: Record<string, any> }) =>
        (await api.patch(`/ai/prompts/${id}`, payload)).data,
      onSuccess: invalidate,
    }),
    remove: useMutation({
      mutationFn: async (id: number) => (await api.delete(`/ai/prompts/${id}`)).data,
      onSuccess: invalidate,
    }),
    run: useMutation({
      mutationFn: async (payload: Record<string, any>) => (await api.post("/ai/prompts/run", payload)).data,
    }),
  };
}

export function useInferenceLogs() {
  return useQuery({
    queryKey: ["inference-logs"],
    queryFn: async () => (await api.get("/ai/inference-logs?limit=100")).data,
  });
}

// ---- Admin ----
export function useAuditLogs() {
  return useQuery({
    queryKey: ["audit"],
    queryFn: async () => (await api.get<AuditLogItem[]>("/admin/audit-logs?limit=200")).data,
  });
}

export function useJobs() {
  return useQuery({
    queryKey: ["jobs"],
    queryFn: async () => (await api.get<JobItem[]>("/admin/jobs?limit=100")).data,
    refetchInterval: 5000,
  });
}

export function useUsers() {
  return useQuery({
    queryKey: ["users"],
    queryFn: async () => (await api.get<User[]>("/users?limit=200")).data,
  });
}

export function useRoles() {
  return useQuery({
    queryKey: ["roles"],
    queryFn: async () => (await api.get("/users/roles")).data,
  });
}

export function useUserMutations() {
  const qc = useQueryClient();
  const invalidate = () => {
    qc.invalidateQueries({ queryKey: ["users"] });
    qc.invalidateQueries({ queryKey: ["roles"] });
  };
  return {
    create: useMutation({
      mutationFn: async (payload: Record<string, any>) => (await api.post("/users", payload)).data,
      onSuccess: invalidate,
    }),
    update: useMutation({
      mutationFn: async ({ id, payload }: { id: number; payload: Record<string, any> }) =>
        (await api.patch(`/users/${id}`, payload)).data,
      onSuccess: invalidate,
    }),
    remove: useMutation({
      mutationFn: async (id: number) => (await api.delete(`/users/${id}`)).data,
      onSuccess: invalidate,
    }),
  };
}

// ---- Notifications ----
export function useNotifications() {
  return useQuery({
    queryKey: ["notifications"],
    queryFn: async () => (await api.get<NotificationItem[]>("/system/notifications?limit=50")).data,
    refetchInterval: 30000,
  });
}

export function useUnreadCount() {
  return useQuery({
    queryKey: ["unread-count"],
    queryFn: async () => (await api.get<{ count: number }>("/system/notifications/unread-count")).data,
    refetchInterval: 20000,
  });
}

export function useMarkRead() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: async (payload: { all?: boolean; ids?: number[] }) =>
      (await api.post("/system/notifications/mark-read", payload)).data,
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ["notifications"] });
      qc.invalidateQueries({ queryKey: ["unread-count"] });
    },
  });
}

// ---- System ----
export function useSettings() {
  return useQuery({
    queryKey: ["settings"],
    queryFn: async () => (await api.get("/system/settings")).data,
  });
}

export function useUpdateSettings() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: async (payload: Record<string, any>) => (await api.put("/system/settings", payload)).data,
    onSuccess: () => qc.invalidateQueries({ queryKey: ["settings"] }),
  });
}

export function useRecommendations() {
  return useQuery({
    queryKey: ["recommendations"],
    queryFn: async () => (await api.get("/system/recommendations")).data,
  });
}

export function useTimeline() {
  return useQuery({
    queryKey: ["timeline"],
    queryFn: async () => (await api.get("/system/timeline")).data,
  });
}

export function useReports() {
  return useQuery({
    queryKey: ["reports"],
    queryFn: async () => (await api.get("/analytics/reports")).data,
  });
}

export function useCreateReport() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: async (payload: Record<string, any>) => (await api.post("/analytics/reports", payload)).data,
    onSuccess: () => qc.invalidateQueries({ queryKey: ["reports"] }),
  });
}
