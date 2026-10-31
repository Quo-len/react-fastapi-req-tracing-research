import type { components } from "./generated";

export type HealthResponse = components["schemas"]["HealthResponse"];
export type ConfigDefaultsResponse =
  components["schemas"]["ConfigDefaultsResponse"];
export type DatasetMetaOut = components["schemas"]["DatasetMetaOut"];
export type RequirementDetailOut =
  components["schemas"]["RequirementDetailOut"];
export type RequirementPatchIn = components["schemas"]["RequirementPatchIn"];
export type MethodRunResult = components["schemas"]["MethodRunResult"];
export type TraceLinkOut = components["schemas"]["TraceLinkOut"];
export type LabRunRequest = components["schemas"]["LabRunRequest"];
export type LabRunResponse = components["schemas"]["LabRunResponse"];
export type CalibrateResponse = components["schemas"]["CalibrateResponse"];
export type CalibrateCurvePoint = components["schemas"]["CalibrateCurvePoint"];
export type SweepRequest = components["schemas"]["SweepRequest"];
export type TransferRequest = components["schemas"]["TransferRequest"];
export type BenchmarkRequest = components["schemas"]["BenchmarkRequest"];
export type ImpactScenarioOut = components["schemas"]["ImpactScenarioOut"];
export type ImpactRunRequest = components["schemas"]["ImpactRunRequest"];
export type ImpactRunResponse = components["schemas"]["ImpactRunResponse"];
export type ImpactMethodResult = components["schemas"]["ImpactMethodResult"];
export type ImpactCandidateOut = components["schemas"]["ImpactCandidateOut"];
export type JobResponse = components["schemas"]["JobResponse"];
export type RunOut = components["schemas"]["RunOut"];
export type SweepResult = components["schemas"]["SweepResult"];
export type SweepCell = components["schemas"]["SweepCell"];
export type TransferResult = components["schemas"]["TransferResult"];
export type BenchmarkResult = components["schemas"]["BenchmarkResult"];
export type AOCFields = components["schemas"]["AOCFields"];

const API_BASE = import.meta.env.VITE_API_BASE || "";

async function request<T>(path: string, options: RequestInit = {}): Promise<T> {
  const url = `${API_BASE}${path}`;
  const headers = {
    "Content-Type": "application/json",
    ...(options.headers || {}),
  };

  const response = await fetch(url, { ...options, headers });

  if (!response.ok) {
    let errorDetail = response.statusText;
    try {
      const errJson = await response.json();
      if (errJson && errJson.detail) {
        errorDetail =
          typeof errJson.detail === "string"
            ? errJson.detail
            : Array.isArray(errJson.detail)
              ? errJson.detail
                  .map(
                    (item: { loc?: string[]; msg?: string }) =>
                      `${item.loc?.slice(1).join(".")}: ${item.msg}`,
                  )
                  .join("; ")
              : JSON.stringify(errJson.detail);
      }
    } catch {
      // ignore
    }
    throw new Error(errorDetail || `Помилка запиту: ${response.status}`);
  }

  return response.json();
}

export const apiClient = {
  getHealth(): Promise<HealthResponse> {
    return request<HealthResponse>("/health");
  },

  getConfigDefaults(): Promise<ConfigDefaultsResponse> {
    return request<ConfigDefaultsResponse>("/config/defaults");
  },

  getDatasets(): Promise<DatasetMetaOut[]> {
    return request<DatasetMetaOut[]>("/datasets");
  },

  getDatasetRequirements(
    datasetId: string,
    mode: string = "prepared",
  ): Promise<RequirementDetailOut[]> {
    return request<RequirementDetailOut[]>(
      `/datasets/${datasetId}/requirements?mode=${encodeURIComponent(mode)}`,
    );
  },

  patchRequirement(
    datasetId: string,
    reqId: string,
    patch: RequirementPatchIn,
    mode: string = "prepared",
  ): Promise<RequirementDetailOut> {
    return request<RequirementDetailOut>(
      `/datasets/${datasetId}/requirements/${reqId}?mode=${encodeURIComponent(mode)}`,
      {
        method: "PATCH",
        body: JSON.stringify(patch),
      },
    );
  },

  runLab(params: LabRunRequest): Promise<LabRunResponse> {
    return request<LabRunResponse>("/lab/run", {
      method: "POST",
      body: JSON.stringify(params),
    });
  },

  getLabCalibration(
    dataset: string,
    mode: string,
    method: string,
    alpha: number = 0.6,
  ): Promise<CalibrateResponse> {
    return request<CalibrateResponse>(
      `/lab/calibrate?dataset=${encodeURIComponent(dataset)}&mode=${encodeURIComponent(mode)}&method=${encodeURIComponent(method)}&alpha=${alpha}`,
    );
  },

  startSweep(params: SweepRequest): Promise<JobResponse> {
    return request<JobResponse>("/sweep", {
      method: "POST",
      body: JSON.stringify(params),
    });
  },

  startTransfer(params: TransferRequest): Promise<JobResponse> {
    return request<JobResponse>("/transfer", {
      method: "POST",
      body: JSON.stringify(params),
    });
  },

  startBenchmark(params: BenchmarkRequest): Promise<JobResponse> {
    return request<JobResponse>("/benchmark", {
      method: "POST",
      body: JSON.stringify(params),
    });
  },

  getJob(jobId: string): Promise<JobResponse> {
    return request<JobResponse>(`/jobs/${jobId}`);
  },

  getImpactScenarios(): Promise<ImpactScenarioOut[]> {
    return request<ImpactScenarioOut[]>("/impact/scenarios");
  },

  runImpact(params: ImpactRunRequest): Promise<ImpactRunResponse> {
    return request<ImpactRunResponse>("/impact/run", {
      method: "POST",
      body: JSON.stringify(params),
    });
  },

  getRuns(dataset?: string, method?: string): Promise<RunOut[]> {
    const params = new URLSearchParams();
    if (dataset) params.set("dataset", dataset);
    if (method) params.set("method", method);
    const query = params.toString() ? `?${params.toString()}` : "";
    return request<RunOut[]>(`/runs${query}`);
  },

  getRun(runId: string): Promise<RunOut> {
    return request<RunOut>(`/runs/${runId}`);
  },

  deleteRun(runId: string): Promise<{ message: string }> {
    return request<{ message: string }>(`/runs/${runId}`, {
      method: "DELETE",
    });
  },

  getRunsExportUrl(): string {
    return `${API_BASE}/runs/export`;
  },
};
