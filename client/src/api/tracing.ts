import api from "./base";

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
