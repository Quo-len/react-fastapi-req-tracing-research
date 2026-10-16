import api from "./base";

export const tracingApi = {
  runTracing: (id: string, params: any) =>
    api.post(`/tracing/${id}/run`, null, { params }),
  getLinks: (id: string, tracingRunId?: string) =>
    api.get(`/tracing/${id}/links`, {
      params: { tracing_run_id: tracingRunId },
    }),
  getTracingRuns: (id: string) => api.get(`/tracing/${id}/runs`),
  deleteTracingRun: (projectId: string, tracingRunId: string) =>
    api.delete(`/tracing/${projectId}/runs/${tracingRunId}`),
  deleteTracingRunsBatch: (projectId: string, tracingRunIds: string[]) =>
    api.delete(`/tracing/${projectId}/runs/batch`, {
      data: tracingRunIds,
    }),
  deleteAllTracingRuns: (projectId: string) =>
    api.delete(`/tracing/${projectId}/runs/all`),
  applyTracingRun: (projectId: string, tracingRunId: string) =>
    api.post(`/tracing/${projectId}/runs/${tracingRunId}/apply`),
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
