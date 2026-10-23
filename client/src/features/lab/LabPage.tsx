import { useState, useEffect } from "react";
import { useSearchParams } from "react-router-dom";
import { useQuery, useMutation } from "@tanstack/react-query";
import {
  Play,
  AlertCircle,
  ExternalLink,
} from "lucide-react";
import {
  ResponsiveContainer,
  LineChart,
  Line,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  Legend,
} from "recharts";

import { apiClient, type LabRunResponse, type TraceLinkOut } from "../../api/client";
import { Panel, Button, Segmented, Slider, Skeleton, useToast } from "../../components/ui";

const METHOD_LABELS: Record<string, { label: string; color: string; desc: string }> = {
  tfidf: { label: "TF-IDF (3–5 n-грам)", color: "var(--method-tfidf)", desc: "Лексичний базовий підхід" },
  bert: { label: "MiniLM (BERT)", color: "var(--method-bert)", desc: "Семантичний ембединг" },
  aoc: { label: "AOC (Дія–Об’єкт–Умова)", color: "var(--method-aoc)", desc: "Псевдодинамічна структура" },
  rae: { label: "RAE (Роль–Дія–Сутність)", color: "var(--method-rae)", desc: "Рольова модель" },
  hybrid: { label: "Hybrid (BERT + AOC)", color: "var(--method-hybrid)", desc: "Гібридне зважування" },
};

export function LabPage() {
  const [searchParams] = useSearchParams();
  const dataset = searchParams.get("dataset") || "M";
  const mode = searchParams.get("mode") || "prepared";
  const { showToast } = useToast();

  // Selected methods
  const [selectedMethods, setSelectedMethods] = useState<string[]>([
    "tfidf",
    "bert",
    "aoc",
    "rae",
    "hybrid",
  ]);

  // Parameters
  const [alpha, setAlpha] = useState<number>(0.6);
  const [tau, setTau] = useState<number>(0.42);
  const [tauMode, setTauMode] = useState<"manual" | "calibrated">("manual");

  // Bottom tab: curves | links | matrix
  const [tab, setTab] = useState<"curves" | "links" | "matrix">("curves");

  // Selected link for matrix/drawer
  const [selectedPair, setSelectedPair] = useState<TraceLinkOut | null>(null);

  // Filter for links tab
  const [linkFilter, setLinkFilter] = useState<"all" | "tp" | "fp">("all");

  const toggleMethod = (m: string) => {
    if (selectedMethods.includes(m)) {
      if (selectedMethods.length === 1) return; // keep at least one
      setSelectedMethods(selectedMethods.filter((x) => x !== m));
    } else {
      setSelectedMethods([...selectedMethods, m]);
    }
  };

  // Run experiment mutation
  const runMutation = useMutation({
    mutationFn: () =>
      apiClient.runLab({
        dataset,
        mode,
        methods: selectedMethods,
        alpha,
        tau,
        tau_mode: tauMode,
      }),
    onSuccess: (data: LabRunResponse) => {
      showToast(`Розраховано: ${data.results.length} методів`, "success");
    },
    onError: (err: Error) => {
      showToast(err.message, "error");
    },
  });

  // Calibration curve query
  const { data: calibrationData, isLoading: isCalibrateLoading } = useQuery({
    queryKey: ["calibration", dataset, mode, alpha],
    queryFn: () => apiClient.getLabCalibration(dataset, mode, "hybrid", alpha),
    enabled: tab === "curves",
  });

  // Re-run on mount or when dataset/mode changes
  useEffect(() => {
    runMutation.mutate();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [dataset, mode]);

  const runData = runMutation.data;
  const isRunning = runMutation.isPending;

  // Find max F1 to highlight with bold
  const maxF1 = runData?.results?.reduce(
    (max, r) => (r.f1 > max ? r.f1 : max),
    -1,
  ) ?? -1;

  // Filtered links
  const filteredLinks = (runData?.links || []).filter((l) => {
    if (linkFilter === "tp") return l.in_ground_truth;
    if (linkFilter === "fp") return !l.in_ground_truth;
    return true;
  });

  return (
    <div className="flex flex-col gap-4">
      {/* 1. Control Panel */}
      <Panel className="p-4">
        <div className="flex flex-col gap-3.5">
          {/* Methods checkboxes */}
          <div className="flex flex-wrap items-center justify-between gap-3 border-b border-[var(--line)] pb-3">
            <div className="flex items-center gap-2">
              <span className="text-[12px] font-semibold text-[var(--ink)]">Методи:</span>
              <div className="flex flex-wrap items-center gap-2">
                {Object.entries(METHOD_LABELS).map(([key, info]) => {
                  const isChecked = selectedMethods.includes(key);
                  return (
                    <label
                      key={key}
                      style={{
                        borderColor: isChecked ? info.color : "var(--line)",
                        backgroundColor: isChecked ? "var(--bg)" : "transparent",
                      }}
                      className={`inline-flex items-center gap-1.5 px-2.5 py-1 rounded-[6px] border text-[12px] font-medium cursor-pointer transition-colors select-none ${
                        isChecked ? "text-[var(--ink)]" : "text-[var(--muted)]"
                      }`}
                    >
                      <input
                        type="checkbox"
                        checked={isChecked}
                        onChange={() => toggleMethod(key)}
                        className="rounded-[3px] accent-[var(--accent)]"
                      />
                      <span
                        className="w-2 h-2 rounded-full shrink-0"
                        style={{ backgroundColor: info.color }}
                      />
                      <span>{info.label}</span>
                    </label>
                  );
                })}
              </div>
            </div>

            {/* SINGLE PRIMARY BUTTON */}
            <Button
              type="button"
              variant="primary"
              icon={<Play size={14} fill="currentColor" />}
              onClick={() => runMutation.mutate()}
              isLoading={isRunning}
            >
              Запустити
            </Button>
          </div>

          {/* Sliders and Tau Mode */}
          <div className="grid grid-cols-1 sm:grid-cols-3 gap-4 items-center">
            {/* Alpha slider */}
            <Slider
              label="Вага семантики α (Hybrid)"
              value={alpha}
              onChange={setAlpha}
              min={0.0}
              max={1.0}
              step={0.2}
              disabled={!selectedMethods.includes("hybrid") || isRunning}
              disabledReason={
                !selectedMethods.includes("hybrid") ? "Метод Hybrid не вибрано" : undefined
              }
            />

            {/* Tau slider */}
            <Slider
              label="Поріг відсікання τ"
              value={tau}
              onChange={setTau}
              min={0.1}
              max={0.9}
              step={0.05}
              disabled={tauMode === "calibrated" || isRunning}
              disabledReason={
                tauMode === "calibrated"
                  ? "Поріг підбирається автоматично за max F1"
                  : undefined
              }
            />

            {/* Tau Mode Segment */}
            <div className="flex flex-col gap-1">
              <span className="text-[12px] font-medium text-[var(--muted)]">Режим порогу τ:</span>
              <Segmented<"manual" | "calibrated">
                value={tauMode}
                onChange={setTauMode}
                options={[
                  { value: "manual", label: "Вручну" },
                  { value: "calibrated", label: "Калібрувати за max F₁" },
                ]}
                disabled={isRunning}
                size="sm"
              />
            </div>
          </div>
        </div>
      </Panel>

      {/* 2. Warning disclaimer when tau_mode is calibrated */}
      {tauMode === "calibrated" && (
        <div className="flex items-center gap-2 p-3 rounded-[6px] border border-[var(--warn)]/40 bg-amber-50 text-[12px] text-amber-900 leading-tight">
          <AlertCircle size={15} className="shrink-0 text-[var(--warn)]" />
          <span>
            Поріг підібрано на цьому ж наборі даних — це не незалежна перевірка
            генералізації.
          </span>
        </div>
      )}

      {/* 3. Error state */}
      {runMutation.isError && (
        <div className="p-4 rounded-[10px] border border-[var(--bad)] bg-red-50 text-[13px] text-red-800 flex items-center justify-between">
          <div className="flex items-center gap-2">
            <AlertCircle size={16} className="text-[var(--bad)] shrink-0" />
            <span>{runMutation.error?.message || "Помилка виконання експерименту"}</span>
          </div>
          <Button
            type="button"
            variant="outline"
            size="sm"
            onClick={() => runMutation.mutate()}
          >
            Повторити
          </Button>
        </div>
      )}

      {/* 4. Results Table */}
      <Panel
        title="Результати експерименту (Сценарій 1)"
        actions={
          <Button
            type="button"
            variant="ghost"
            size="sm"
            icon={<ExternalLink size={13} />}
            onClick={() => showToast("Запуск зафіксовано в системному журналі /runs", "info")}
          >
            Зберегти в журнал
          </Button>
        }
        noPadding
      >
        {isRunning ? (
          <div className="p-4 flex flex-col gap-2">
            <Skeleton className="h-9 w-full" />
            <Skeleton className="h-9 w-full" />
            <Skeleton className="h-9 w-full" />
          </div>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full border-collapse text-[13px]">
              <thead>
                <tr className="border-b border-[var(--line)] bg-[var(--bg)] text-[var(--muted)] text-[12px]">
                  <th className="py-2.5 px-4 text-left font-medium">Метод</th>
                  <th className="py-2.5 px-3 text-right font-medium">τ</th>
                  <th className="py-2.5 px-3 text-center font-medium">Джерело τ</th>
                  <th className="py-2.5 px-3 text-right font-medium">TP</th>
                  <th className="py-2.5 px-3 text-right font-medium">FP</th>
                  <th className="py-2.5 px-3 text-right font-medium">FN</th>
                  <th className="py-2.5 px-3 text-right font-medium">Точність (P)</th>
                  <th className="py-2.5 px-3 text-right font-medium">Повнота (R)</th>
                  <th className="py-2.5 px-3 text-right font-medium">F₁-міра</th>
                  <th className="py-2.5 px-3 text-right font-medium">Шум (FDR)</th>
                  <th className="py-2.5 px-4 text-right font-medium">Час (мс)</th>
                </tr>
              </thead>
              <tbody>
                {runData?.results.map((r) => {
                  const info = METHOD_LABELS[r.method] || {
                    label: r.method,
                    color: "var(--ink)",
                  };
                  const isMax = r.f1 === maxF1 && maxF1 > 0;

                  return (
                    <tr
                      key={r.method}
                      className="border-b border-[var(--line)] last:border-0 hover:bg-[var(--bg)]/40 h-[42px] transition-colors"
                    >
                      <td className="py-2.5 px-4 font-medium flex items-center gap-2">
                        <span
                          className="w-2.5 h-2.5 rounded-full shrink-0"
                          style={{ backgroundColor: info.color }}
                        />
                        <span className="text-[var(--ink)]">{info.label}</span>
                      </td>
                      <td className="py-2.5 px-3 text-right font-mono tabular-nums">
                        {r.tau.toFixed(2)}
                      </td>
                      <td className="py-2.5 px-3 text-center text-[11px] text-[var(--muted)]">
                        {r.tau_source === "calibrated" ? (
                          <span className="px-1.5 py-0.5 rounded bg-[var(--accent-soft)] text-[var(--accent)] font-medium">
                            калібровано
                          </span>
                        ) : (
                          <span className="px-1.5 py-0.5 rounded border border-[var(--line)]">
                            ручний
                          </span>
                        )}
                      </td>
                      <td className="py-2.5 px-3 text-right font-mono tabular-nums text-[var(--ok)] font-medium">
                        {r.tp}
                      </td>
                      <td className="py-2.5 px-3 text-right font-mono tabular-nums text-[var(--bad)]">
                        {r.fp}
                      </td>
                      <td className="py-2.5 px-3 text-right font-mono tabular-nums text-[var(--muted)]">
                        {r.fn}
                      </td>
                      <td className="py-2.5 px-3 text-right font-mono tabular-nums">
                        {r.precision.toFixed(3)}
                      </td>
                      <td className="py-2.5 px-3 text-right font-mono tabular-nums">
                        {r.recall.toFixed(3)}
                      </td>
                      <td
                        className={`py-2.5 px-3 text-right font-mono tabular-nums ${
                          isMax ? "font-bold text-[var(--accent)] text-[14px]" : "font-medium"
                        }`}
                      >
                        {r.f1.toFixed(3)}
                      </td>
                      <td className="py-2.5 px-3 text-right font-mono tabular-nums text-[var(--muted)]">
                        {r.fdr.toFixed(3)}
                      </td>
                      <td className="py-2.5 px-4 text-right font-mono tabular-nums text-[var(--muted)]">
                        {r.runtime_ms.toFixed(1)}
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        )}
      </Panel>

      {/* 5. Sub-tabs: Curves | Links | Matrix */}
      <div className="flex flex-col gap-3">
        <div className="flex items-center justify-between">
          <Segmented<"curves" | "links" | "matrix">
            value={tab}
            onChange={setTab}
            options={[
              { value: "curves", label: "Криві P / R / F₁ за τ" },
              { value: "links", label: `Зв’язки (${runData?.links?.length || 0})` },
              { value: "matrix", label: "Матриця подібності" },
            ]}
            size="sm"
          />

          {tab === "links" && (
            <div className="flex items-center gap-1.5 text-[12px]">
              <span className="text-[var(--muted)]">Фільтр:</span>
              <button
                type="button"
                onClick={() => setLinkFilter("all")}
                className={`px-2 py-0.5 rounded-[4px] border ${
                  linkFilter === "all" ? "bg-[var(--accent)] text-white border-transparent" : "border-[var(--line)]"
                }`}
              >
                Всі
              </button>
              <button
                type="button"
                onClick={() => setLinkFilter("tp")}
                className={`px-2 py-0.5 rounded-[4px] border ${
                  linkFilter === "tp" ? "bg-[var(--ok)] text-white border-transparent" : "border-[var(--line)]"
                }`}
              >
                TP (В еталоні)
              </button>
              <button
                type="button"
                onClick={() => setLinkFilter("fp")}
                className={`px-2 py-0.5 rounded-[4px] border ${
                  linkFilter === "fp" ? "bg-[var(--bad)] text-white border-transparent" : "border-[var(--line)]"
                }`}
              >
                FP (Хибні)
              </button>
            </div>
          )}
        </div>

        {/* Tab 1: Recharts Curves */}
        {tab === "curves" && (
          <Panel title="Динаміка метрологічних показників за порогом τ (Hybrid)">
            {isCalibrateLoading ? (
              <Skeleton className="h-64 w-full" />
            ) : calibrationData ? (
              <div className="flex flex-col gap-2">
                <div className="h-[280px] w-full">
                  <ResponsiveContainer width="100%" height="100%">
                    <LineChart
                      data={calibrationData.points}
                      margin={{ top: 10, right: 20, left: -20, bottom: 0 }}
                    >
                      <CartesianGrid strokeDasharray="3 3" stroke="var(--line)" />
                      <XAxis
                        dataKey="tau"
                        tick={{ fontSize: 11, fill: "var(--muted)" }}
                        axisLine={{ stroke: "var(--line)" }}
                      />
                      <YAxis
                        domain={[0, 1]}
                        tick={{ fontSize: 11, fill: "var(--muted)" }}
                        axisLine={{ stroke: "var(--line)" }}
                      />
                      <Tooltip
                        contentStyle={{
                          backgroundColor: "var(--panel)",
                          borderColor: "var(--line)",
                          borderRadius: "6px",
                          fontSize: "12px",
                        }}
                      />
                      <Legend wrapperStyle={{ fontSize: "12px", paddingTop: "8px" }} />
                      <Line
                        type="monotone"
                        dataKey="precision"
                        name="Точність (P)"
                        stroke="var(--method-bert)"
                        strokeWidth={2}
                        dot={false}
                      />
                      <Line
                        type="monotone"
                        dataKey="recall"
                        name="Повнота (R)"
                        stroke="var(--method-hybrid)"
                        strokeWidth={2}
                        dot={false}
                      />
                      <Line
                        type="monotone"
                        dataKey="f1"
                        name="F₁-міра"
                        stroke="var(--accent)"
                        strokeWidth={2.5}
                        dot={{ r: 3 }}
                      />
                      <Line
                        type="monotone"
                        dataKey="fdr"
                        name="Шум (FDR)"
                        stroke="var(--bad)"
                        strokeWidth={1.5}
                        strokeDasharray="4 4"
                        dot={false}
                      />
                    </LineChart>
                  </ResponsiveContainer>
                </div>
                <div className="text-[12px] text-[var(--muted)] text-right">
                  Оптимальний поріг: <span className="font-mono font-bold text-[var(--accent)]">{calibrationData.optimal_tau}</span> (F₁ = {calibrationData.optimal_f1})
                </div>
              </div>
            ) : null}
          </Panel>
        )}

        {/* Tab 2: Links Table */}
        {tab === "links" && (
          <Panel noPadding>
            <div className="overflow-x-auto max-h-[400px]">
              <table className="w-full border-collapse text-[12px]">
                <thead className="sticky top-0 bg-[var(--bg)] border-b border-[var(--line)]">
                  <tr className="text-[var(--muted)]">
                    <th className="py-2.5 px-4 text-left font-medium">Вимога A</th>
                    <th className="py-2.5 px-4 text-left font-medium">Вимога B</th>
                    <th className="py-2.5 px-4 text-right font-medium">Оцінка спорідненості</th>
                    <th className="py-2.5 px-4 text-center font-medium">В еталоні Ground Truth</th>
                  </tr>
                </thead>
                <tbody>
                  {filteredLinks.map((l, i) => (
                    <tr
                      key={i}
                      onClick={() => setSelectedPair(l)}
                      className="border-b border-[var(--line)] last:border-0 hover:bg-[var(--bg)]/50 cursor-pointer h-[38px]"
                    >
                      <td className="py-2 px-4 font-mono font-bold text-[var(--accent)]">
                        {l.source_id}
                      </td>
                      <td className="py-2 px-4 font-mono font-bold text-[var(--accent)]">
                        {l.target_id}
                      </td>
                      <td className="py-2 px-4 text-right font-mono tabular-nums font-semibold">
                        {l.score.toFixed(3)}
                      </td>
                      <td className="py-2 px-4 text-center">
                        {l.in_ground_truth ? (
                          <span className="px-2 py-0.5 rounded text-[11px] bg-emerald-50 text-[var(--ok)] border border-[var(--ok)]/30 font-medium">
                            TP (Істинний)
                          </span>
                        ) : (
                          <span className="px-2 py-0.5 rounded text-[11px] bg-red-50 text-[var(--bad)] border border-[var(--bad)]/30 font-medium">
                            FP (Хибний)
                          </span>
                        )}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </Panel>
        )}

        {/* Tab 3: Matrix Heatmap */}
        {tab === "matrix" && (() => {
          const matrixData = runData?.matrix as { labels: string[]; scores: number[][] } | null | undefined;
          if (!matrixData?.labels || !matrixData?.scores) return null;

          return (
            <Panel title="Матриця попарної спорідненості">
              <div className="overflow-auto max-h-[460px] border border-[var(--line)] rounded-[6px]">
                <table className="border-collapse table-fixed select-none text-[10px]">
                  <thead>
                    <tr>
                      <th className="sticky top-0 left-0 z-20 bg-[var(--bg)] border-b border-r border-[var(--line)] w-20 h-7 text-left px-2 font-mono text-[var(--muted)]">
                        ID
                      </th>
                      {matrixData.labels.map((lbl: string) => (
                        <th
                          key={lbl}
                          className="sticky top-0 z-10 bg-[var(--bg)] border-b border-r border-[var(--line)] min-w-[24px] w-6 h-7 text-center font-mono text-[var(--muted)] px-0.5 truncate"
                        >
                          {lbl.replace("REQ-", "")}
                        </th>
                      ))}
                    </tr>
                  </thead>
                  <tbody>
                    {matrixData.labels.map((rowLbl: string, rIdx: number) => (
                      <tr key={rowLbl}>
                        <th className="sticky left-0 z-10 bg-[var(--bg)] border-b border-r border-[var(--line)] px-2 h-6 text-left font-mono font-medium text-[var(--ink)]">
                          {rowLbl}
                        </th>
                        {matrixData.labels.map((colLbl: string, cIdx: number) => {
                          const score = matrixData.scores[rIdx][cIdx];
                          const isDiag = rIdx === cIdx;
                          const alphaVal = isDiag ? 0 : Math.max(0.08, Math.min(0.9, score));

                          return (
                            <td
                              key={colLbl}
                              style={{
                                backgroundColor: isDiag
                                  ? "var(--line)"
                                  : `rgba(11, 106, 138, ${alphaVal})`,
                              }}
                              className={`border-b border-r border-[var(--line)] text-center font-mono ${
                                isDiag ? "cursor-default" : "cursor-pointer hover:ring-1 hover:ring-[var(--accent)]"
                              }`}
                              title={`${rowLbl} ↔ ${colLbl}: ${score.toFixed(3)}`}
                            >
                              {!isDiag && score >= tau && (
                                <span className="text-[8px] font-bold text-white drop-shadow">
                                  {Math.round(score * 100)}
                                </span>
                              )}
                            </td>
                          );
                        })}
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </Panel>
          );
        })()}
      </div>

      {/* 6. Selected Pair Drawer / Modal */}
      {selectedPair && (
        <div className="p-4 rounded-[10px] border border-[var(--line)] bg-[var(--panel)] flex items-center justify-between">
          <div className="flex items-center gap-3">
            <span className="font-mono font-bold text-[var(--accent)]">
              {selectedPair.source_id} ↔ {selectedPair.target_id}
            </span>
            <span className="text-[12px] text-[var(--muted)]">
              Спорідненість: <b className="text-[var(--ink)] font-mono">{selectedPair.score.toFixed(3)}</b>
            </span>
            {selectedPair.in_ground_truth ? (
              <span className="px-2 py-0.5 rounded text-[11px] bg-emerald-50 text-[var(--ok)] font-medium">
                Підтверджено еталоном
              </span>
            ) : (
              <span className="px-2 py-0.5 rounded text-[11px] bg-red-50 text-[var(--bad)] font-medium">
                Відсутнє в еталоні
              </span>
            )}
          </div>
          <Button
            type="button"
            variant="ghost"
            size="sm"
            onClick={() => setSelectedPair(null)}
          >
            Закрити
          </Button>
        </div>
      )}
    </div>
  );
}
