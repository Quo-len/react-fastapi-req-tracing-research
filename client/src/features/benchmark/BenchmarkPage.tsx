import { useState } from "react";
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
import { Button, EmptyState, Input, Panel } from "../../components/ui";
import {
  Failure,
  fmt,
  JobProgress,
  Loading,
  methodColor,
  methodName,
  tableClass,
  tooltipStyle,
  useJob,
} from "../shared/research";

const methods = ["tfidf", "bert", "hybrid"];
const sizes = [20, 60, 100, 150, 200, 300];
export function BenchmarkPage() {
  const [repeats, setRepeats] = useState(5);
  const task = useJob(`benchmark:${repeats}`, apiClient.startBenchmark);
  const result =
    task.job?.status === "completed" &&
    task.job.result &&
    "table" in task.job.result
      ? task.job.result
      : null;
  const chart =
    result?.table.map((row) => ({
      n: row.n,
      ...Object.fromEntries(
        methods.map((m) => [
          m,
          row.stats[m] ? row.stats[m].mean_ms / 1000 : null,
        ]),
      ),
    })) || [];
  return (
    <div className="space-y-5">
      <Panel
        title="Швидкодія розрахункового ядра"
        subtitle="Фіксований навантажувальний набір L · N = 20, 60, 100, 150, 200, 300"
      >
        <p className="text-sm text-[var(--muted)] mb-4">
          До 44 850 пар вимог. Вимірюється час ядра; результати залежать від
          обладнання та стану кешу моделі. Глобальний вибір набору не змінює цей
          тест.
        </p>
        <div className="flex flex-wrap items-end gap-4">
          <Input
            label="Кількість повторів"
            type="number"
            min={2}
            max={20}
            step={1}
            value={repeats}
            disabled={task.busy}
            onChange={(e) => setRepeats(Number(e.target.value))}
          />
          <Button
            isLoading={task.busy}
            disabled={
              task.busy ||
              !Number.isInteger(repeats) ||
              repeats < 2 ||
              repeats > 20
            }
            onClick={() => task.mutation.mutate({ sizes, repeats, methods })}
          >
            Запустити тест продуктивності
          </Button>
        </div>
      </Panel>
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
      {result && result.table.length > 0 ? (
        <>
          <Panel
            title="Масштабованість"
            subtitle={`${result.repeats} повторів · середній час ± стандартне відхилення (SD), секунди`}
          >
            <div className="h-80">
              <ResponsiveContainer
                width="100%"
                height="100%"
                minWidth={0}
                initialDimension={{ width: 600, height: 320 }}
              >
                <LineChart data={chart}>
                  <CartesianGrid strokeDasharray="3 3" />
                  <XAxis dataKey="n" name="Кількість вимог N" />
                  <YAxis name="Час, с" />
                  <Tooltip
                    contentStyle={tooltipStyle}
                    labelFormatter={(n) => `N = ${n}`}
                    formatter={(value, name, item) => {
                      const row = result.table.find(
                        (r) => r.n === item.payload.n,
                      );
                      const key = methods.find((m) => methodName[m] === name);
                      return [
                        `${fmt(typeof value === "number" ? value : null, 4)} ± ${fmt(key && row?.stats[key] ? row.stats[key].std_ms / 1000 : null, 4)} с`,
                        name,
                      ];
                    }}
                  />
                  <Legend />
                  {methods.map((m) => (
                    <Line
                      key={m}
                      dataKey={m}
                      name={methodName[m]}
                      stroke={methodColor[m]}
                      strokeWidth={2}
                    />
                  ))}
                </LineChart>
              </ResponsiveContainer>
            </div>
          </Panel>
          <Panel
            title="Детальні заміри"
            subtitle="SD описує розкид повторів і не є довірчим інтервалом середнього."
          >
            <div className="overflow-x-auto">
              <table className={tableClass}>
                <thead>
                  <tr>
                    <th>N</th>
                    <th>Кількість пар</th>
                    {methods.map((m) => (
                      <th key={m}>{methodName[m]}, с (mean ± SD)</th>
                    ))}
                  </tr>
                </thead>
                <tbody>
                  {result.table.map((row) => (
                    <tr key={row.n}>
                      <th scope="row">{row.n}</th>
                      <td>{row.pairs.toLocaleString("uk-UA")}</td>
                      {methods.map((m) => (
                        <td key={m}>
                          {row.stats[m]
                            ? `${fmt(row.stats[m].mean_ms / 1000, 4)} ± ${fmt(row.stats[m].std_ms / 1000, 4)}`
                            : "—"}
                        </td>
                      ))}
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </Panel>
        </>
      ) : (
        !task.busy && (
          <EmptyState
            title="Заміри відсутні"
            description="Запустіть тест, щоб порівняти масштабованість методів."
          />
        )
      )}
    </div>
  );
}
