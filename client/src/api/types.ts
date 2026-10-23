export type MethodType = "Baseline" | "RAE" | "AOC";

export interface AOCStructure {
  action?: string;
  object?: string;
  condition?: string;
}

export interface RAEStructure {
  role?: string;
  action?: string;
  entity?: string;
}

export interface Requirement {
  id: string;
  custom_id: string;
  text: string;
  component: string;
  aoc?: AOCStructure;
  rae?: RAEStructure;
}

export interface Link {
  id: string;
  source_id: string;
  target_id: string;
  similarity_score: number;
  semantic_score?: number;
  struct_score?: number;
  method: string;
  is_manual: boolean;
  is_ground_truth?: boolean;
  status?: "confirmed" | "rejected" | "suggested";
  common_terms?: string[];
}

export interface TracingRun {
  id: string;
  project_id: string;
  method: string;
  threshold: number;
  alpha?: number;
  execution_time: number;
  link_count: number;
  precision?: number;
  recall?: number;
  f1?: number;
  fdr?: number;
  tp?: number;
  fp?: number;
  fn?: number;
  created_at: string;
}

export interface ConfusionMatrix {
  tp: number;
  fp: number;
  fn: number;
  tn: number;
}

export interface ImpactCandidate {
  id: string;
  custom_id: string;
  text: string;
  component: string;
  score: number;
  semantic_score: number;
  struct_score: number;
}

export interface ImpactSimulationResult {
  new_requirement: {
    text: string;
    aoc?: AOCStructure;
    rae?: RAEStructure;
  };
  affected_count: number;
  total_count: number;
  reduction_percentage: number;
  affected_requirements: ImpactCandidate[];
}

export interface Project {
  id: string;
  name: string;
  description: string;
  requirements_count: number;
  last_run_at?: string;
  best_f1?: number;
  created_at: string;
}

export interface RunTraceParams {
  method: MethodType;
  threshold: number;
  alpha: number;
}

export interface MetricsSummary {
  precision: number;
  recall: number;
  f1: number;
  fdr: number;
  matrix: ConfusionMatrix;
  benchmark_comparison: {
    method: MethodType;
    precision: number;
    recall: number;
    f1: number;
  }[];
}
