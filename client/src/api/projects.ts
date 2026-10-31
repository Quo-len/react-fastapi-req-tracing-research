const API_BASE = import.meta.env.VITE_API_BASE || "";

export interface Project {
  _id: string;
  name: string;
  description?: string | null;
  created_at: string;
}

export interface ProjectRequirement {
  _id: string;
  project_id: string;
  custom_id: string;
  text: string;
  file_name?: string | null;
  component?: string | null;
  category?: string | null;
  priority?: string | null;
  structured_data?: string | null;
  version?: string | null;
  created_at: string;
  updated_at: string;
}

export interface ProjectLink {
  _id: string;
  source_id: string;
  target_id: string;
  similarity_score: number;
  method: string;
  is_manual: boolean;
  is_applied: boolean;
  tracing_run_id?: string | null;
  project_id: string;
}

export interface TracingRun {
  _id: string;
  project_id: string;
  method: string;
  threshold: number;
  alpha?: number | null;
  is_outdated?: boolean | null;
  execution_time: number;
  precision?: number | null;
  recall?: number | null;
  f1?: number | null;
  fdr?: number | null;
  tp?: number | null;
  fp?: number | null;
  fn?: number | null;
  tn?: number | null;
  created_at: string;
  link_count?: number | null;
  links?: ProjectLink[] | null;
}

export interface UploadResult {
  message: string;
  count: number;
  components: string[];
  ground_truth_count: number;
}

export interface GroundTruthStatus {
  has_ground_truth: boolean;
  count: number;
}

export interface SimulateCandidate {
  requirement_id: string;
  custom_id: string;
  text: string;
  component?: string | null;
  similarity_score: number;
  bert_score: number;
  struct_score: number;
  direct_ent: number;
  guard_link: number;
}

export interface SimulateResult {
  affected_requirements: string[];
  candidates: SimulateCandidate[];
  affected_count: number;
  total_requirements: number;
  reduction_percentage: number;
  mode: "add" | "modify";
  target_requirement_id?: string | null;
  method: string;
  threshold: number;
  alpha: number;
}

export interface SimulateRequest {
  text: string;
  threshold: number;
  alpha: number;
  mode: "add" | "modify";
  target_requirement_id?: string;
  component: string;
  method: string;
}

export interface RequirementInput {
  custom_id: string;
  text: string;
  component?: string;
  structured_data?: string | null;
}

export interface StructuredFields {
  aoc?: { action?: string; object?: string; condition?: string } | null;
  rae?: { role?: string; action?: string; entity?: string } | null;
  [key: string]: unknown;
}

export function parseStructured(raw?: string | null): StructuredFields {
  if (!raw) return {};
  try {
    const value = JSON.parse(raw);
    return value && typeof value === "object" ? value : {};
  } catch {
    return {};
  }
}

async function request<T>(path: string, options: RequestInit = {}): Promise<T> {
  const isForm = options.body instanceof FormData;
  const headers = isForm
    ? options.headers
    : { "Content-Type": "application/json", ...(options.headers || {}) };
  const response = await fetch(`${API_BASE}${path}`, { ...options, headers });
  if (!response.ok) {
    let detail = response.statusText;
    try {
      const body = await response.json();
      if (body?.detail) {
        detail =
          typeof body.detail === "string"
            ? body.detail
            : Array.isArray(body.detail)
              ? body.detail
                  .map(
                    (d: { loc?: string[]; msg?: string }) =>
                      `${d.loc?.slice(1).join(".")}: ${d.msg}`,
                  )
                  .join("; ")
              : JSON.stringify(body.detail);
      }
    } catch {
      // response has no JSON body
    }
    throw new Error(detail || `Помилка запиту: ${response.status}`);
  }
  return response.json();
}

const json = (method: string, body?: unknown): RequestInit => ({
  method,
  body: body === undefined ? undefined : JSON.stringify(body),
});

const query = (params: Record<string, string | number | undefined>) => {
  const q = new URLSearchParams();
  Object.entries(params).forEach(([k, v]) => {
    if (v !== undefined) q.set(k, String(v));
  });
  return q.toString();
};

export const projectsApi = {
  list: () => request<Project[]>("/projects/"),
  get: (id: string) => request<Project>(`/projects/${id}`),
  create: (data: { name: string; description?: string }) =>
    request<Project>("/projects/", json("POST", data)),
  update: (id: string, data: { name: string; description?: string }) =>
    request<Project>(`/projects/${id}`, json("PUT", data)),
  remove: (id: string) =>
    request<{ message: string }>(`/projects/${id}`, json("DELETE")),

  requirements: (id: string) =>
    request<ProjectRequirement[]>(`/projects/${id}/requirements`),
  addRequirement: (id: string, data: RequirementInput) =>
    request<ProjectRequirement>(
      `/projects/${id}/requirements`,
      json("POST", data),
    ),
  updateRequirement: (
    id: string,
    reqId: string,
    data: Partial<RequirementInput>,
  ) =>
    request<ProjectRequirement>(
      `/projects/${id}/requirements/${reqId}`,
      json("PUT", data),
    ),
  deleteRequirement: (id: string, reqId: string) =>
    request<{ message: string }>(
      `/projects/${id}/requirements/${reqId}`,
      json("DELETE"),
    ),
  deleteAllRequirements: (id: string) =>
    request<{ message: string }>(
      `/projects/${id}/requirements`,
      json("DELETE"),
    ),
  upload: (id: string, file: File) => {
    const form = new FormData();
    form.append("file", file);
    return request<UploadResult>(`/projects/${id}/upload`, {
      method: "POST",
      body: form,
    });
  },
  loadPreset: (id: string, preset: string, replace: boolean) =>
    request<UploadResult>(
      `/projects/${id}/load-preset?${query({ preset_name: preset, replace_existing: String(replace) })}`,
      json("POST"),
    ),
  groundTruth: (id: string) =>
    request<GroundTruthStatus>(`/projects/${id}/ground-truth`),

  runTracing: (id: string, method: string, threshold: number, alpha: number) =>
    request<TracingRun>(
      `/tracing/${id}/run?${query({ method, threshold, alpha })}`,
      json("POST"),
    ),
  batchRun: (id: string, threshold: number, alpha: number) =>
    request<{ message: string }>(
      `/tracing/${id}/batch-run?${query({ threshold, alpha })}`,
      json("POST"),
    ),
  runs: (id: string) => request<TracingRun[]>(`/tracing/${id}/runs`),
  deleteRun: (id: string, runId: string) =>
    request<{ message: string }>(
      `/tracing/${id}/runs/${runId}`,
      json("DELETE"),
    ),
  deleteAllRuns: (id: string) =>
    request<{ message: string }>(`/tracing/${id}/runs/all`, json("DELETE")),
  applyRun: (id: string, runId: string) =>
    request<{ message: string }>(
      `/tracing/${id}/runs/${runId}/apply`,
      json("POST"),
    ),

  links: (id: string, runId?: string) =>
    request<ProjectLink[]>(
      `/tracing/${id}/links${runId ? `?${query({ tracing_run_id: runId })}` : ""}`,
    ),
  addManualLink: (id: string, sourceId: string, targetId: string) =>
    request<ProjectLink>(
      `/tracing/${id}/links/manual`,
      json("POST", {
        source_id: sourceId,
        target_id: targetId,
        similarity_score: 1,
      }),
    ),
  acceptLink: (id: string, linkId: string) =>
    request<ProjectLink>(`/tracing/${id}/links/${linkId}/accept`, json("POST")),
  deleteLink: (id: string, linkId: string) =>
    request<{ message: string }>(
      `/tracing/${id}/links/${linkId}`,
      json("DELETE"),
    ),
  deleteAllLinks: (id: string) =>
    request<{ message: string }>(`/tracing/${id}/links/all`, json("DELETE")),

  impactOf: (id: string, reqId: string) =>
    request<{
      requirement_id: string;
      affected_requirements: string[];
      links_count: number;
    }>(`/tracing/${id}/impact/${reqId}`),
  simulate: (id: string, data: SimulateRequest) =>
    request<SimulateResult>(
      `/tracing/${id}/impact/simulate`,
      json("POST", data),
    ),
};

export const projectMethods = [
  { value: "Hybrid (BERT+AOC)", label: "Гібрид SBERT + AOC" },
  { value: "BERT", label: "SBERT" },
  { value: "Structural (AOC)", label: "AOC" },
  { value: "Structural (RAE)", label: "RAE" },
  { value: "TF-IDF", label: "TF-IDF" },
];

export const impactMethods = [
  { value: "hybrid_bert_aoc", label: "Гібрид SBERT + AOC" },
  { value: "baseline_bert", label: "SBERT" },
  { value: "struct_aoc", label: "AOC" },
  { value: "baseline_tfidf", label: "TF-IDF" },
];

export function methodLabel(method: string): string {
  const known = [...projectMethods, ...impactMethods].find(
    (m) => m.value === method,
  );
  if (known) return known.label;
  if (method === "Manual") return "Вручну";
  if (method === "BERT (Semantic)") return "SBERT";
  return method;
}
