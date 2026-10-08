export const methodNames: Record<string, string> = {
  baseline_tfidf: "TF-IDF", baseline_bert: "BERT / MiniLM",
  struct_aoc: "AOC", struct_rae: "RAE", hybrid_bert_aoc: "BERT + AOC",
};
export const datasetNames: Record<string, string> = {
  "M-prepared": "Dataset-M · готові поля", "M-auto": "Dataset-M · автоматичні поля",
  "S-prepared": "Dataset-S · готові поля", "Eng-auto": "Банківська система · автоматичні поля",
  "Rent-prepared": "Система прокату · готові поля", "Rent-auto": "Система прокату · автоматичні поля",
};
export interface Metrics {
  tau: number; alpha?: number; tp: number; fp: number; fn: number; tn: number;
  candidates: number; precision: number; recall: number; f1: number; fdr: number | null;
}
export interface Requirement {
  id: string; text: string; component: string;
  aoc: Record<string, string | null>; rae: Record<string, string | null>;
}
export interface Dataset {
  n: number; pairs: number; positives: number; components: string[];
  requirements: Requirement[]; ground_truth: [string, string][];
  methods: Record<string, { best: Metrics; thresholds: Metrics[] }>;
  grid: Metrics[];
  grouping: { ari: number; accuracy: number; homogeneity: number; cross_candidates: string[] };
  empty_aoc: Record<string, number>;
  transfer_from_M_auto?: Record<string, Metrics>;
}
export interface ImpactMetrics {
  predicted_count: number; tp: number; fp: number; fn: number; ida: number;
  precision: number; search_reduction_percent: number;
}
export interface Evidence {
  schema_version: number; source_kind: string; source_sha256: string; completed_utc: string;
  tau_grid: number[]; alpha_grid: number[];
  environment: { model: string; device: string; python: string };
  datasets: Record<string, Dataset>;
  impact: Record<string, { new_requirement: Requirement; expected_pairs: [string, string][]; methods: Record<string, ImpactMetrics> }>;
  timings: { n: number; pairs: number; methods: Record<string, { mean: number; sd: number; samples: number[] }> }[];
}
export function measuredPoint(dataset: Dataset, alpha: number, tau: number): Metrics | undefined {
  return dataset.grid.find(p => Math.abs((p.alpha ?? -1) - alpha) < 1e-8 && Math.abs(p.tau - tau) < 1e-8);
}
export function pct(value: number | null): string {
  return value === null ? "не визначено" : `${(value * 100).toFixed(1)}%`;
}
export function relatedRequirements(dataset: Dataset, id: string): Requirement[] {
  const ids = new Set(dataset.ground_truth.flatMap(([a,b]) => a === id ? [b] : b === id ? [a] : []));
  return dataset.requirements.filter(r => ids.has(r.id));
}
