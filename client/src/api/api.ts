import axios from "axios";

const API_URL = import.meta.env.VITE_API_URL || "http://localhost:8000";

const api = axios.create({
  baseURL: API_URL,
});

api.interceptors.request.use((config) => {
  const token = localStorage.getItem("token");
  if (token) {
    config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
});

export const authApi = {
  login: (data: any) => api.post("/auth/login", new URLSearchParams(data)),
  register: (data: any) => api.post("/auth/register", data),
};

export const projectApi = {
  getProjects: () => api.get("/projects/"),
  getProject: (id: string) => api.get(`/projects/${id}`),
  createProject: (data: any) => api.post("/projects/", data),
  updateProject: (id: string, data: any) => api.put(`/projects/${id}`, data),
  deleteProject: (id: string) => api.delete(`/projects/${id}`),
  uploadArtifacts: (id: string, file: File) => {
    const formData = new FormData();
    formData.append("file", file);
    return api.post(`/projects/${id}/upload`, formData);
  },
  getRequirements: (id: string) => api.get(`/projects/${id}/requirements`),
  addRequirementManual: (id: string, data: any) =>
    api.post(`/projects/${id}/requirements`, data),
  deleteRequirements: (id: string) =>
    api.delete(`/projects/${id}/requirements`),
  deleteRequirementsBatch: (id: string, reqIds: string[]) =>
    api.delete(`/projects/${id}/requirements/batch`, { data: reqIds }),
  updateRequirement: (projectId: string, reqId: string, data: any) =>
    api.put(`/projects/${projectId}/requirements/${reqId}`, data),
  deleteRequirement: (projectId: string, reqId: string) =>
    api.delete(`/projects/${projectId}/requirements/${reqId}`),
};

export const tracingApi = {
  runTracing: (id: string, params: any) =>
    api.post(`/tracing/${id}/run`, null, { params }),
  getLinks: (id: string, experimentId?: string) =>
    api.get(`/tracing/${id}/links`, {
      params: { experiment_id: experimentId },
    }),
  getExperiments: (id: string) => api.get(`/tracing/${id}/experiments`),
  deleteExperiment: (projectId: string, experimentId: string) =>
    api.delete(`/tracing/${projectId}/experiments/${experimentId}`),
  deleteExperimentsBatch: (projectId: string, experimentIds: string[]) =>
    api.delete(`/tracing/${projectId}/experiments/batch`, {
      data: experimentIds,
    }),
  deleteAllExperiments: (projectId: string) =>
    api.delete(`/tracing/${projectId}/experiments/all`),
  applyExperiment: (projectId: string, experimentId: string) =>
    api.post(`/tracing/${projectId}/experiments/${experimentId}/apply`),
  acceptLink: (projectId: string, linkId: string) =>
    api.post(`/tracing/${projectId}/links/${linkId}/accept`),
  addManualLink: (id: string, data: any) =>
    api.post(`/tracing/${id}/links/manual`, data),
  deleteLink: (projectId: string, linkId: string) =>
    api.delete(`/tracing/${projectId}/links/${linkId}`),
  deleteLinksBetween: (projectId: string, sourceId: string, targetId: string) =>
    api.delete(`/tracing/${projectId}/links/between`, {
      params: { source_id: sourceId, target_id: targetId },
    }),
  deleteAllLinks: (projectId: string) =>
    api.delete(`/tracing/${projectId}/links/all`),
  getImpact: (projectId: string, requirementId: string) =>
    api.get(`/tracing/${projectId}/impact/${requirementId}`),
  simulateImpact: (projectId: string, data: any) =>
    api.post(`/tracing/${projectId}/impact/simulate`, data),
  getAcademicReport: () =>
    api.get(`/tracing/report/academic`),
  runBatchTracing: (projectId: string, threshold: number, alpha: number) =>
    api.post(`/tracing/${projectId}/batch-run`, null, {
      params: { threshold, alpha },
    }),
  exportCsv: (projectId: string) =>
    api.get(`/export/${projectId}/csv`, { responseType: "blob" }),
};

export default api;
