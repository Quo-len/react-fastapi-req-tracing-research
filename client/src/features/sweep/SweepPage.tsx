import {
  CartesianGrid,
  Legend,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { apiClient } from "../../api/client";
import { Button, EmptyState, Panel } from "../../components/ui";
import {
  Failure,
  fmt,
  JobProgress,
  Loading,
  Metric,
  tableClass,
  tooltipStyle,
  useDatasetContext,
  useJob,
} from "../shared/research";

const alphas = [0, 0.2, 0.4, 0.6, 0.8, 1];
const taus = Array.from({ length: 17 }, (_, i) =>
  Number((0.1 + i * 0.05).toFixed(2)),
);
const colors = [
  "#64748b",
  "#b8780f",
  "#7c3aed",
  "#1b7f4d",
  "#0891b2",
  "#2563eb",
];

export function SweepPage() {
  const { dataset, mode, meta, query } = useDatasetContext();
  const task = useJob(`sweep:${dataset}:${mode}`, apiClient.startSweep);
  const result =
    task.job?.status === "completed" &&
    task.job.result &&
    "heatmap" in task.job.result
      ? task.job.result
      : null;
  const cells = result?.heatmap.flat() || [];
  const best = cells.reduce<(typeof cells)[number] | undefined>(
    (a, b) => (!a || b.f1 > a.f1 ? b : a),
    undefined,
  );
  const chart =
    result?.taus.map((tau) => ({
      tau,
      ...Object.fromEntries(
        result.alphas.map((alpha) => [
          `a${alpha}`,
          cells.find((c) => c.alpha === alpha && c.tau === tau)?.f1,
        ]),
      ),
    })) || [];
  return (
    <div className="space-y-5">
      <Panel
        title="Параметричний пошук"
        subtitle={`${dataset} · ${mode} · Гібрид SBERT + AOC`}
      >
        <p className="text-sm text-[var(--muted)] mb-4">
          Сітка α: 0–1 із кроком 0,20; τ: 0,10–0,90 із кроком 0,05. Поріг 0,42
          не належить цій сітці. Максимум визначається за поточними даними. Це
          калібрування на цьому самому наборі, а не незалежна перевірка.
        </p>
        <Button
          isLoading={task.busy}
          disabled={!meta || meta.is_benchmark_only || task.busy}
          onClick={() => task.mutation.mutate({ dataset, mode, alphas, taus })}
        >
          Запустити параметричний пошук
        </Button>
        {meta?.is_benchmark_only && (
          <p className="mt-3 text-sm">
            Набір L призначений для замірів швидкодії та не має еталонної
            розмітки.
          </p>
        )}
      </Panel>
      {query.isLoading && <Loading />}
      {query.isError && (
        <Failure
          message={query.error.message}
          retry={() => void query.refetch()}
        />
      )}
      <JobProgress job={task.job} />
      {task.query.isError && (
        <Failure
          message={task.query.error.message}
          retry={() => void task.query.refetch()}
        />
      )}
      {task.mutation.isError && (
        <p role="alert">{task.mutation.error.message}</p>
      )}
      {task.busy && <Loading />}
      {best && result ? (
        <>
          <div className="grid grid-cols-2 lg:grid-cols-4 gap-3">
            <Metric label="Оптимальний баланс α*" value={fmt(best.alpha, 2)} />
            <Metric label="Оптимальний поріг τ*" value={fmt(best.tau, 2)} />
            <Metric label="F1-міра*" value={fmt(best.f1)} />
            <Metric
              label="FDR — частка хибних зв’язків*"
              value={fmt(best.fdr)}
            />
          </div>
          <Panel
            title="Сітка F1-міри"
            subtitle="Зеленим позначено всі комірки з максимальним значенням. За рівності обирається перша комірка сітки."
          >
            <div className="overflow-x-auto">
              <table className={tableClass}>
                <thead>
                  <tr>
                    <th scope="col">α / τ</th>
                    {result.taus.map((t) => (
                      <th key={t} scope="col">
                        {fmt(t, 2)}
                      </th>
                    ))}
                  </tr>
                </thead>
                <tbody>
                  {result.alphas.map((a) => (
                    <tr key={a}>
                      <th scope="row">{fmt(a, 2)}</th>
                      {result.taus.map((t) => {
                        const cell = cells.find(
                          (c) => c.alpha === a && c.tau === t,
                        );
                        const max = cell?.f1 === best.f1;
                        return (
                          <td
                            key={t}
                            title={`α=${a}, τ=${t}, F1=${fmt(cell?.f1)}`}
                            style={{
                              backgroundColor: max
                                ? "rgba(27,127,77,0.24)"
                                : `rgba(37,99,235,${0.04 + (cell?.f1 || 0) * 0.4})`,
                              fontWeight: max ? 700 : 400,
                            }}
                          >
                            {fmt(cell?.f1)}
                            {max && (
                              <span className="sr-only"> — максимум</span>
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
          <Panel title="Чутливість F1-міри до порогу τ">
            <div className="h-80 min-w-0">
              <ResponsiveContainer
                width="100%"
                height="100%"
                minWidth={0}
                initialDimension={{ width: 600, height: 320 }}
              >
                <LineChart data={chart}>
                  <CartesianGrid strokeDasharray="3 3" />
                  <XAxis dataKey="tau" name="τ" />
                  <YAxis domain={[0, 1]} />
                  <Tooltip contentStyle={tooltipStyle} />
                  <Legend />
                  {result.alphas.map((a, i) => (
                    <Line
                      key={a}
                      dataKey={`a${a}`}
                      name={`α = ${fmt(a, 2)}`}
                      stroke={colors[i % colors.length]}
                      dot={false}
                    />
                  ))}
                </LineChart>
              </ResponsiveContainer>
            </div>
          </Panel>
        </>
      ) : (
        !task.busy && (
          <EmptyState
            title="Сітку ще не обчислено"
            description="Запустіть пошук для активного набору та режиму структуризації."
          />
        )
      )}
    </div>
  );
}
