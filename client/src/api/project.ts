import api from "./base";

export const projectApi = {
  getProjects: () => api.get("/projects/"),
  getProject: (id: string) => api.get(`/projects/${id}`),
  createProject: (data: any) => api.post("/projects/", data),
  createPresetProject: (presetName: string) =>
    api.post(`/projects/preset/${presetName}`),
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
  loadPreset: (id: string, presetName: string = "dataset_m", replaceExisting: boolean = true) =>
    api.post(`/projects/${id}/load-preset`, null, {
      params: { preset_name: presetName, replace_existing: replaceExisting },
    }),
  getGroundTruth: (id: string) => api.get(`/projects/${id}/ground-truth`),
};
