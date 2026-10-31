import {
  Bar,
  BarChart,
  CartesianGrid,
  Legend,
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
  methodName,
  methods,
  tableClass,
  tooltipStyle,
  useJob,
} from "../shared/research";

export function TransferPage() {
  const task = useJob("transfer:M:auto", apiClient.startTransfer);
  const result =
    task.job?.status === "completed" &&
    task.job.result &&
    "rows" in task.job.result
      ? task.job.result
      : null;
  const chart =
    result?.rows.map((row) => ({
      method: methodName[row.method] || row.method,
      source: row.source_f1,
      Eng: row.targets.Eng?.f1,
      Rent: row.targets.Rent?.f1,
    })) || [];
  const hybrid = result?.rows.find((r) => r.method === "hybrid");
  const bert = result?.rows.find((r) => r.method === "bert");
  return (
    <div className="space-y-5">
      <Panel
        title="Перенесення параметрів"
        subtitle="Фіксований протокол: M-auto → Eng-auto та Rent-auto"
      >
        <p className="text-sm text-[var(--muted)] mb-4">
          Для кожного методу поріг калібрується на M-auto та застосовується до
          цільових наборів без повторного налаштування. Баланс гібриду α = 0,60.
          Глобальний селектор набору не змінює цей протокол.
        </p>
        <Button
          isLoading={task.busy}
          disabled={task.busy}
          onClick={() =>
            task.mutation.mutate({
              source_dataset: "M",
              source_mode: "auto",
              target_mode: "auto",
              target_datasets: ["Eng", "Rent"],
              methods,
              alpha: 0.6,
            })
          }
        >
          Запустити оцінювання перенесення
        </Button>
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
      {result && result.rows.length > 0 ? (
        <>
          <Panel title="Якість прямого перенесення">
            <div className="overflow-x-auto">
              <table className={tableClass}>
                <thead>
                  <tr>
                    <th>Метод трасування</th>
                    <th>τ з M-auto</th>
                    <th>F1 на M-auto</th>
                    <th>F1 на Eng-auto</th>
                    <th>F1 на Rent-auto</th>
                  </tr>
                </thead>
                <tbody>
                  {result.rows.map((row) => (
                    <tr key={row.method}>
                      <th scope="row">
                        {methodName[row.method] || row.method}
                      </th>
                      <td>{fmt(row.source_tau, 2)}</td>
                      <td>{fmt(row.source_f1)}</td>
                      <td>{fmt(row.targets.Eng?.f1)}</td>
                      <td>{fmt(row.targets.Rent?.f1)}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </Panel>
          <Panel title="Зміна F1-міри між наборами">
            <div className="h-80">
              <ResponsiveContainer
                width="100%"
                height="100%"
                minWidth={0}
                initialDimension={{ width: 600, height: 320 }}
              >
                <BarChart data={chart}>
                  <CartesianGrid strokeDasharray="3 3" />
                  <XAxis dataKey="method" tick={{ fontSize: 11 }} />
                  <YAxis domain={[0, 1]} />
                  <Tooltip contentStyle={tooltipStyle} />
                  <Legend />
                  <Bar dataKey="source" name="M-auto" fill="#64748b" />
                  <Bar dataKey="Eng" name="Eng-auto" fill="#2563eb" />
                  <Bar dataKey="Rent" name="Rent-auto" fill="#1b7f4d" />
                </BarChart>
              </ResponsiveContainer>
            </div>
          </Panel>
          <Panel title="Інтерпретація поточного запуску">
            <div className="space-y-2 text-sm">
              {["Rent", "Eng"].map((id) => {
                const h = hybrid?.targets[id]?.f1;
                const b = bert?.targets[id]?.f1;
                return (
                  <p key={id}>
                    {id}-auto:{" "}
                    {h == null || b == null
                      ? "недостатньо даних для порівняння."
                      : `гібрид ${h > b ? "перевищує" : h < b ? "поступається" : "дорівнює"} SBERT за F1-мірою (${fmt(h)} проти ${fmt(b)}).`}
                  </p>
                );
              })}
              <p className="text-[var(--muted)]">
                Відмінності характеризують стійкість перенесення між наборами.
                Вплив мови, предметної області та правил структуризації потребує
                окремого контролю цих факторів.
              </p>
            </div>
          </Panel>
        </>
      ) : (
        !task.busy && (
          <EmptyState
            title="Оцінювання ще не виконано"
            description="Запустіть калібрування та перенесення порогів."
          />
        )
      )}
    </div>
  );
}
