// Expected values come from the frozen thesis snapshot, so a passing test means the UI shows
// exactly the numbers reported in chapter 4 of the thesis.
import fs from "node:fs";
import path from "node:path";
import { expect, type Locator, type Page } from "@playwright/test";

export const dataDir = process.env.E2E_DATA_DIR || path.resolve(process.cwd(), "../server/experiments");

type Row = { tau: number; tp: number; fp: number; fn: number; precision: number; recall: number; f1: number; candidates: number };
type Impact = { predicted_count: number; tp: number; fp: number; fn: number; ida: number; search_reduction_percent: number };
type Snapshot = {
  tau_grid: number[];
  alpha_grid: number[];
  datasets: Record<string, {
    methods: Record<string, { best: Row; thresholds: Row[] }>;
    grid: (Row & { alpha: number })[];
    transfer?: { source: string; methods: Record<string, Row> };
  }>;
  impact: Record<string, { methods: Record<string, Impact> }>;
};

export const snapshot: Snapshot = JSON.parse(
  fs.readFileSync(path.join(dataDir, "results/final/measurements.json"), "utf8"),
);

/** UI method key → snapshot method key. */
export const methodKey: Record<string, string> = {
  tfidf: "baseline_tfidf", bert: "baseline_bert", aoc: "struct_aoc", rae: "struct_rae", hybrid: "hybrid_bert_aoc",
  hybrid_rae: "hybrid_bert_rae",
};
export const methodLabel: Record<string, string> = {
  tfidf: "TF-IDF", bert: "SBERT", aoc: "AOC", rae: "RAE", hybrid: "Гібрид SBERT + AOC",
  hybrid_rae: "Гібрид SBERT + RAE",
};

/** Number exactly as the UI prints it with toLocaleString("uk-UA"). */
export const uk = (x: number, digits = 3) => x.toFixed(digits).replace(".", ",").replace("-", "−");

export function atTau(dataset: string, method: string, tau: number): Row {
  const row = snapshot.datasets[dataset].methods[methodKey[method]].thresholds.find(r => Math.abs(r.tau - tau) < 1e-9);
  if (!row) throw new Error(`No snapshot row for ${dataset}/${method}/τ=${tau}`);
  return row;
}

export const best = (dataset: string, method: string) => snapshot.datasets[dataset].methods[methodKey[method]].best;

// `has` locators are evaluated relative to the row, so they must be built from the page, not from `scope`.
const pageOf = (scope: Page | Locator): Page => ("page" in scope && typeof scope.page === "function" ? (scope as Locator).page() : scope as Page);
const exact = (text: string) => new RegExp(`^${text.replace(/[+()]/g, "\\$&")}$`);

/** Table row whose header cell (th) has exactly this text. */
export const rowByHeader = (scope: Page | Locator, header: string) =>
  scope.locator("tr").filter({ has: pageOf(scope).locator("th", { hasText: exact(header) }) });

/** Table row whose first cell (td) has exactly this text. */
export const rowByFirstCell = (scope: Page | Locator, first: string) =>
  scope.locator("tbody tr").filter({ has: pageOf(scope).locator("td:first-child", { hasText: exact(first) }) });

export async function expectCells(row: Locator, cells: string[], from = 0) {
  const tds = row.locator("td");
  for (let i = 0; i < cells.length; i++) await expect(tds.nth(from + i)).toHaveText(cells[i]);
}

/** Accept every window.confirm the page raises (deletes, replaces). */
export const acceptDialogs = (page: Page) => page.on("dialog", d => void d.accept());
