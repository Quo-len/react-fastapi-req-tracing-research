import { useMemo, useRef, useState } from "react";
import { Link, useSearchParams } from "react-router-dom";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import {
  apiClient,
  type LabRunRequest,
  type TraceLinkOut,
} from "../../api/client";
import {
  Button,
  EmptyState,
  Input,
  Modal,
  Panel,
  Segmented,
  Select,
} from "../../components/ui";
import Graph from "../../components/Graph";
import {
  Failure,
  fmt,
  Loading,
  methodName,
  methods,
  tableClass,
  useDatasetContext,
} from "../shared/research";
import { RequirementView } from "../shared/RequirementView";

export function LabPage() {
  const { dataset, mode, meta } = useDatasetContext();
  const [params] = useSearchParams();
  const client = useQueryClient();
  const [selectedMethods, setMethods] = useState(methods);
  const [alpha, setAlpha] = useState("0.60");
  const [tau, setTau] = useState("0.42");
  const [tauMode, setTauMode] = useState<"manual" | "calibrated">("manual");
  const [tab, setTab] = useState("links");
  const [filter, setFilter] = useState("all");
  const [graphFocus, setGraphFocus] = useState("REQ-S-03");
  const [pair, setPair] = useState<TraceLinkOut | null>(null);
  const lock = useRef(false);
  const requirements = useQuery({
    queryKey: ["requirements", dataset, mode],
    queryFn: () => apiClient.getDatasetRequirements(dataset, mode),
  });
  const payload: LabRunRequest = {
    dataset,
    mode,
    methods: selectedMethods as LabRunRequest["methods"],
    alpha: Number(alpha),
    tau: Number(tau),
    tau_mode: tauMode,
  };
  const signature = JSON.stringify(payload);
  const valid =
    selectedMethods.length > 0 &&
    alpha.trim() !== "" &&
    Number.isFinite(+alpha) &&
    +alpha >= 0 &&
    +alpha <= 1 &&
    (tauMode === "calibrated" ||
      (tau.trim() !== "" && Number.isFinite(+tau) && +tau >= 0 && +tau <= 1));
  const run = useMutation({
    mutationFn: async (p: LabRunRequest) => {
      const start = performance.now();
      const result = await apiClient.runLab(p);
      return { result, elapsed: performance.now() - start };
    },
    onSuccess: () => void client.invalidateQueries({ queryKey: ["runs"] }),
    onSettled: () => {
      lock.current = false;
    },
  });
  const comparison = useMutation({
    mutationFn: apiClient.runLab,
    onSuccess: () => void client.invalidateQueries({ queryKey: ["runs"] }),
    onSettled: () => {
      lock.current = false;
    },
  });
  const busy = run.isPending || comparison.isPending;
  const result =
    !run.isPending && JSON.stringify(run.variables) === signature
      ? run.data?.result
      : undefined;
  const otherMode = mode === "auto" ? "prepared" : "auto";
  const comparisonResult =
    result &&
    !comparison.isPending &&
    JSON.stringify(comparison.variables) ===
      JSON.stringify({ ...payload, mode: otherMode })
      ? comparison.data
      : undefined;
  const calculate = () => {
    if (!valid || lock.current || meta?.is_benchmark_only) return;
    lock.current = true;
    setPair(null);
    comparison.reset();
    run.mutate(payload);
  };
  const primaryMethod = result?.candidate_method || "hybrid";
  const primary = result?.results.find((r) => r.method === primaryMethod);
  const links = result?.links || [];
  const filtered = links.filter(
    (l) =>
      filter === "all" ||
      (filter === "tp" ? l.in_ground_truth : !l.in_ground_truth),
  );
  const matrix = result?.matrix as
    | { labels: string[]; scores: number[][] }
    | undefined;
  const focus =
    graphFocus === "all"
      ? "all"
      : links.some(
            (l) => l.source_id === graphFocus || l.target_id === graphFocus,
          )
        ? graphFocus
        : links[0]?.source_id;
  const graph = useMemo(() => {
    const visible = (result?.links || []).filter(
      (l) => focus === "all" || l.source_id === focus || l.target_id === focus,
    );
    const ids = new Set(visible.flatMap((l) => [l.source_id, l.target_id]));
    return {
      nodes: (requirements.data || [])
        .filter((r) => ids.has(r.id))
        .map((r) => ({
          id: r.id,
          position: { x: 0, y: 0 },
          data: {
            label: r.custom_id,
            fullText: r.text,
            focused: r.id === focus,
          },
        })),
      edges: visible.map((l) => ({
        id: `${l.source_id}:${l.target_id}`,
        source: l.source_id,
        target: l.target_id,
        label: fmt(l.score),
        style: { stroke: l.in_ground_truth ? "#1b7f4d" : "#64748b" },
      })),
    };
  }, [result, requirements.data, focus]);
  return (
    <div className="space-y-4">
      <header>
        <h1 className="text-xl font-semibold">Кандидатні зв’язки</h1>
        <p className="text-sm text-[var(--muted)]">
          {dataset}-{mode}. Спорідненість пропонує пару для перевірки
          аналітиком; вона не доводить причинний вплив.
        </p>
      </header>
      <Panel title="Параметри трасування">
        <fieldset disabled={busy} className="space-y-4">
          <div className="flex flex-wrap gap-4">
            {methods.map((m) => (
              <label key={m} className="text-sm flex gap-2 items-center">
                <input
                  type="checkbox"
                  checked={selectedMethods.includes(m)}
                  onChange={(e) =>
                    setMethods(
                      e.target.checked
                        ? [...selectedMethods, m]
                        : selectedMethods.filter((x) => x !== m),
                    )
                  }
                />
                {methodName[m]}
              </label>
            ))}
          </div>
          <div className="grid gap-4 items-end md:grid-cols-[1fr_1fr_2fr]">
            <Input
              label="Вага семантики α"
              type="number"
              min={0}
              max={1}
              step={0.01}
              value={alpha}
              onChange={(e) => setAlpha(e.target.value)}
            />
            <Input
              label="Поріг τ"
              type="number"
              min={0}
              max={1}
              step={0.01}
              value={tau}
              disabled={tauMode === "calibrated"}
              onChange={(e) => setTau(e.target.value)}
            />
            <Segmented
              value={tauMode}
              onChange={setTauMode}
              options={[
                { value: "manual", label: "Спільний поріг" },
                { value: "calibrated", label: "Калібрувати кожен метод" },
              ]}
            />
          </div>
          <p className="text-sm text-[var(--muted)]">
            α задає частку семантики у гібриді. τ — мінімальна оцінка кандидата.
            Допустимий діапазон: 0–1.
          </p>
        </fieldset>
        {!valid && (
          <p role="alert" className="text-sm text-[var(--bad)] mt-3">
            Оберіть хоча б один метод і введіть числа від 0 до 1.
          </p>
        )}
        {tauMode === "calibrated" && (
          <p className="text-sm mt-3">
            Поріг кожного методу підбирається за F1 на цьому самому наборі. Це
            калібрування, а не незалежна перевірка.
          </p>
        )}
        <Button
          className="mt-4"
          onClick={calculate}
          disabled={!valid || busy || meta?.is_benchmark_only}
          isLoading={run.isPending}
        >
          Запустити трасування
        </Button>
        {meta?.is_benchmark_only && (
          <p className="text-sm mt-3">
            Набір L не має еталона якості. Відкрийте розділ «Швидкодія».
          </p>
        )}
      </Panel>
      {busy && (
        <div role="status">
          <p className="text-sm mb-2">
            Виконується розрахунок. Перше завантаження моделі може тривати
            довше; повторний запуск заблоковано.
          </p>
          <Loading />
        </div>
      )}
      {run.isError && <Failure message={run.error.message} retry={calculate} />}
      {!result && !run.isPending && !run.isError && (
        <EmptyState
          title="Потрібен запуск для поточних параметрів"
          description="Після зміни параметрів попередній результат приховано."
        />
      )}
      {result && (
        <>
          <Panel
            title="Порівняння методів"
            subtitle={`Повний HTTP-запит: ${fmt(run.data?.elapsed, 1)} мс · сервер: ${fmt(result.runtime_ms, 1)} мс`}
            actions={
              <Link
                className="text-sm underline text-[var(--accent)]"
                to={`/runs?${params}`}
              >
                Відкрити журнал
              </Link>
            }
          >
            <p className="text-sm text-[var(--muted)] mb-3">
              Запуски автоматично збережено. Час ядра — час побудови матриці; за
              кешування показано час її первинного обчислення.
            </p>
            <div className="overflow-auto">
              <table className={tableClass}>
                <thead>
                  <tr>
                    {[
                      "Метод",
                      "τ",
                      "Точність P",
                      "Повнота R",
                      "F1",
                      "TP / FP / FN",
                      "Час ядра, мс",
                      "Кеш",
                    ].map((h) => (
                      <th key={h}>{h}</th>
                    ))}
                  </tr>
                </thead>
                <tbody>
                  {result.results.map((r) => (
                    <tr key={r.method}>
                      <th scope="row">{methodName[r.method]}</th>
                      <td>{fmt(r.tau, 2)}</td>
                      <td>{fmt(r.precision)}</td>
                      <td>{fmt(r.recall)}</td>
                      <td className="font-semibold">{fmt(r.f1)}</td>
                      <td>
                        {r.tp} / {r.fp} / {r.fn}
                      </td>
                      <td>{fmt(r.runtime_ms, 1)}</td>
                      <td>{r.cache_hit ? "Так" : "Ні"}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
            {meta?.modes.includes(otherMode) && (
              <Button
                className="mt-3"
                variant="outline"
                disabled={busy}
                onClick={() => {
                  if (lock.current) return;
                  lock.current = true;
                  comparison.mutate({ ...payload, mode: otherMode });
                }}
              >
                Порівняти з {otherMode}
              </Button>
            )}
            {comparison.isError && (
              <p role="alert">{comparison.error.message}</p>
            )}
            {comparisonResult && (
              <div className="mt-4 overflow-auto">
                <h3 className="font-semibold">
                  Prepared та auto · однакові налаштування запуску
                </h3>
                <table className={tableClass}>
                  <thead>
                    <tr>
                      <th>Метод</th>
                      <th>F1 · {mode}</th>
                      <th>F1 · {otherMode}</th>
                      <th>
                        τ · {mode} / {otherMode}
                      </th>
                    </tr>
                  </thead>
                  <tbody>
                    {result.results.map((r) => {
                      const other = comparisonResult.results.find(
                        (o) => o.method === r.method,
                      );
                      return (
                        <tr key={r.method}>
                          <th>{methodName[r.method]}</th>
                          <td>{fmt(r.f1)}</td>
                          <td>{fmt(other?.f1)}</td>
                          <td>
                            {fmt(r.tau, 2)} / {fmt(other?.tau, 2)}
                          </td>
                        </tr>
                      );
                    })}
                  </tbody>
                </table>
                <p className="text-sm text-[var(--muted)]">
                  У режимі калібрування кожен режим окремо підбирає τ на своєму
                  наборі.
                </p>
              </div>
            )}
          </Panel>
          <Panel
            title={`Пари та матриця · ${methodName[primaryMethod]} · τ = ${fmt(primary?.tau, 2)}`}
          >
            <Segmented
              value={tab}
              onChange={setTab}
              options={[
                { value: "links", label: `Зв’язки (${links.length})` },
                { value: "matrix", label: "Матриця" },
                { value: "graph", label: "Граф" },
              ]}
            />
            {tab === "links" && (
              <div className="mt-4">
                <Segmented
                  value={filter}
                  onChange={setFilter}
                  options={[
                    { value: "all", label: "Усі" },
                    { value: "tp", label: "В еталоні (TP)" },
                    { value: "fp", label: "Поза еталоном (FP)" },
                  ]}
                />
                {filtered.length === 0 ? (
                  <EmptyState
                    title="Кандидатних пар немає"
                    description="За поточним порогом або фільтром список порожній. Пропущені зв’язки враховано у FN."
                  />
                ) : (
                  <div className="overflow-auto max-h-[400px]">
                    <table className={tableClass}>
                      <thead>
                        <tr>
                          <th>Пара</th>
                          <th>Оцінка</th>
                          <th>Еталон</th>
                        </tr>
                      </thead>
                      <tbody>
                        {filtered.map((l) => (
                          <tr key={`${l.source_id}:${l.target_id}`}>
                            <td>
                              <button
                                className="text-[var(--accent)] underline"
                                onClick={() => setPair(l)}
                              >
                                {l.source_id} ↔ {l.target_id}
                              </button>
                            </td>
                            <td>{fmt(l.score)}</td>
                            <td>
                              {l.in_ground_truth
                                ? "TP · в еталоні"
                                : "FP · поза еталоном"}
                            </td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>
                )}
              </div>
            )}
            {tab === "matrix" && matrix && (
              <div className="overflow-auto max-h-[440px] mt-4">
                <table className="text-xs border-collapse">
                  <thead>
                    <tr>
                      <th>ID</th>
                      {matrix.labels.map((id) => (
                        <th key={id} className="p-2">
                          {id}
                        </th>
                      ))}
                    </tr>
                  </thead>
                  <tbody>
                    {matrix.labels.map((id, i) => (
                      <tr key={id}>
                        <th className="sticky left-0 bg-[var(--panel)] p-2">
                          {id}
                        </th>
                        {matrix.labels.map((other, j) => (
                          <td
                            key={other}
                            style={{
                              backgroundColor: `rgba(11,106,138,${i === j ? 0 : Math.max(0, matrix.scores[i][j]) * 0.6})`,
                            }}
                          >
                            <button
                              disabled={i === j}
                              className="p-2 w-full"
                              title={`${id} ↔ ${other}`}
                              onClick={() =>
                                setPair(
                                  links.find(
                                    (l) =>
                                      (l.source_id === id &&
                                        l.target_id === other) ||
                                      (l.source_id === other &&
                                        l.target_id === id),
                                  ) || {
                                    source_id: id,
                                    target_id: other,
                                    score: matrix.scores[i][j],
                                    in_ground_truth: false,
                                  },
                                )
                              }
                            >
                              {i === j ? "—" : fmt(matrix.scores[i][j], 2)}
                            </button>
                          </td>
                        ))}
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
            {tab === "graph" &&
              (links.length ? (
                <div className="mt-4 space-y-3">
                  <Select
                    label="Фокус графа"
                    value={focus}
                    onChange={(e) => setGraphFocus(e.target.value)}
                  >
                    <option value="all">Огляд усіх кандидатних зв’язків</option>
                    {(requirements.data || [])
                      .filter((r) =>
                        links.some(
                          (l) => l.source_id === r.id || l.target_id === r.id,
                        ),
                      )
                      .map((r) => (
                        <option key={r.id} value={r.id}>
                          {r.custom_id} · {r.text.slice(0, 75)}
                        </option>
                      ))}
                  </Select>
                  <p className="text-sm">
                    Показано {graph.edges.length} із {links.length} пар:{" "}
                    {focus === "all" ? "весь граф" : `прямі сусіди ${focus}`}.
                    Зелені ребра — в еталоні. Натисніть ребро, щоб прочитати
                    пару.
                  </p>
                  <Graph
                    key={result.run_id}
                    nodes={graph.nodes}
                    edges={graph.edges}
                    readOnly
                    onEdgeSelect={(id) =>
                      setPair(
                        links.find(
                          (l) => `${l.source_id}:${l.target_id}` === id,
                        ) || null,
                      )
                    }
                  />
                </div>
              ) : (
                <EmptyState title="Граф порожній: кандидатних пар немає" />
              ))}
          </Panel>
        </>
      )}
      <Modal
        isOpen={Boolean(pair && result)}
        onClose={() => setPair(null)}
        title="Зміст вибраної пари"
        maxWidth="4xl"
      >
        {pair && (
          <>
            <p className="text-sm mb-4">
              {pair.source_id} ↔ {pair.target_id} · Оцінка: {fmt(pair.score)} ·{" "}
              {links.some(
                (l) =>
                  (l.source_id === pair.source_id &&
                    l.target_id === pair.target_id) ||
                  (l.source_id === pair.target_id &&
                    l.target_id === pair.source_id),
              )
                ? "кандидат за поточним порогом"
                : "нижче порогу; еталонний статус цієї комірки не надано"}
            </p>
            {requirements.isError ? (
              <Failure
                message={requirements.error.message}
                retry={() => void requirements.refetch()}
              />
            ) : requirements.isPending ? (
              <Loading />
            ) : (
              <div className="grid md:grid-cols-2 gap-6">
                {[pair.source_id, pair.target_id].map((id) => {
                  const r = requirements.data.find((r) => r.id === id);
                  return r ? (
                    <RequirementView key={id} requirement={r} />
                  ) : (
                    <p key={id}>Текст {id} недоступний</p>
                  );
                })}
              </div>
            )}
          </>
        )}
      </Modal>
    </div>
  );
}
