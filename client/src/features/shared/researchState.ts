import { useEffect, useRef } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useSearchParams } from "react-router-dom";
import { apiClient, type JobResponse } from "../../api/client";
import { useToast } from "../../components/ui";

export const methods = ["tfidf", "bert", "aoc", "rae", "hybrid", "hybrid_rae"];
export const methodName: Record<string, string> = {
  tfidf: "TF-IDF",
  bert: "SBERT",
  aoc: "AOC",
  rae: "RAE",
  hybrid: "Гібрид SBERT + AOC",
  hybrid_rae: "Гібрид SBERT + RAE",
};
export const methodColor: Record<string, string> = {
  tfidf: "#6b7785",
  bert: "#b8780f",
  aoc: "#0b6a8a",
  rae: "#7a56a8",
  hybrid: "#1b7f4d",
  hybrid_rae: "#9a5b2f",
};
export const fmt = (value: number | null | undefined, digits = 3) =>
  value == null || !Number.isFinite(value)
    ? "—"
    : value.toLocaleString("uk-UA", {
        minimumFractionDigits: digits,
        maximumFractionDigits: digits,
      });
export const pct = (value: number | null | undefined) =>
  value == null ? "не оцінено" : `${fmt(value * 100, 1)}%`;
export const tableClass =
  "w-full text-left text-[13px] [&_th]:p-3 [&_th]:font-medium [&_th]:text-[var(--muted)] [&_td]:p-3 [&_tr]:border-b [&_tr]:border-[var(--line)] [&_tbody_tr:hover]:bg-[var(--bg)]";
export const tooltipStyle = {
  background: "var(--panel)",
  border: "1px solid var(--line)",
  color: "var(--ink)",
  borderRadius: 6,
};

export function useDatasetContext() {
  const [params] = useSearchParams();
  const dataset = params.get("dataset") || "M";
  const requestedMode = params.get("mode") || "prepared";
  const query = useQuery({
    queryKey: ["datasets"],
    queryFn: apiClient.getDatasets,
  });
  const meta = query.data?.find((d) => d.id === dataset);
  const mode =
    meta && !meta.modes.includes(requestedMode) ? meta.modes[0] : requestedMode;
  return { dataset, mode, meta, query };
}

export function useJob<T>(
  scope: string,
  start: (params: T) => Promise<JobResponse>,
) {
  const client = useQueryClient();
  const { showToast } = useToast();
  const activeKey = ["active-job", scope];
  const active = useQuery<JobResponse | null>({
    queryKey: activeKey,
    queryFn: () => Promise.resolve(null),
    enabled: false,
    initialData: null,
    gcTime: 86400000,
  });
  const mutation = useMutation({
    mutationFn: start,
    onMutate: () => {
      client.setQueryData(activeKey, null);
    },
    onSuccess: (job) => {
      client.setQueryData(activeKey, job);
      client.setQueryData(["job", job.id], job);
    },
    onError: (error) => showToast(error.message, "error"),
  });
  const id = active.data?.id;
  const query = useQuery({
    queryKey: ["job", id],
    queryFn: () => apiClient.getJob(id!),
    enabled: Boolean(id),
    staleTime: 0,
    retry: false,
    refetchInterval: (q) =>
      q.state.status === "error" ||
      ["completed", "failed"].includes(q.state.data?.status || "")
        ? false
        : 800,
  });
  const job = query.data || active.data;
  const announced = useRef("");
  useEffect(() => {
    if (!job || !["completed", "failed"].includes(job.status)) return;
    const key = `${job.id}:${job.status}`;
    if (announced.current === key) return;
    announced.current = key;
    showToast(
      job.status === "completed"
        ? "Розрахунок завершено"
        : job.error || "Не вдалося виконати розрахунок",
      job.status === "completed" ? "success" : "error",
    );
    if (job.status === "completed")
      void client.invalidateQueries({ queryKey: ["runs"] });
  }, [job, client, showToast]);
  return {
    job,
    mutation,
    query,
    busy:
      mutation.isPending ||
      Boolean(job && ["pending", "running"].includes(job.status)),
  };
}
