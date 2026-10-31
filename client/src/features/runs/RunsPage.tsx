import { useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { apiClient, type RunOut } from "../../api/client";
import {
  Button,
  EmptyState,
  Modal,
  Panel,
  Select,
  useToast,
} from "../../components/ui";
import {
  Failure,
  fmt,
  Loading,
  methodName,
  methods,
  tableClass,
} from "../shared/research";

const date = (value: string) => {
  const parsed = new Date(
    /(?:Z|[+-]\d\d:\d\d)$/.test(value) ? value : `${value}Z`,
  );
  return Number.isNaN(parsed.getTime())
    ? value
    : parsed.toLocaleString("uk-UA");
};
export function RunsPage() {
  const [dataset, setDataset] = useState("");
  const [method, setMethod] = useState("");
  const [selected, setSelected] = useState<string | null>(null);
  const [deleting, setDeleting] = useState<RunOut | null>(null);
  const client = useQueryClient();
  const { showToast } = useToast();
  const list = useQuery({
    queryKey: ["runs", dataset, method],
    queryFn: () => apiClient.getRuns(dataset || undefined, method || undefined),
  });
  const detail = useQuery({
    queryKey: ["run", selected],
    queryFn: () => apiClient.getRun(selected!),
    enabled: selected !== null,
  });
  const remove = useMutation({
    mutationFn: apiClient.deleteRun,
    onSuccess: (_, id) => {
      setDeleting(null);
      if (selected === id) setSelected(null);
      client.removeQueries({ queryKey: ["run", id] });
      void client.invalidateQueries({ queryKey: ["runs"] });
      showToast("Запуск видалено", "success");
    },
    onError: (error) => showToast(error.message, "error"),
  });
  return (
    <div className="space-y-5">
      <Panel
        title="Журнал розрахунків"
        subtitle="Збережені результати трасування. Час ядра — первинне обчислення матриці, також для повторів із кешу; це не повний час запиту. Фільтри незалежні від активного набору."
        actions={
          <a
            className="text-sm text-[var(--accent)] underline"
            href={apiClient.getRunsExportUrl()}
            download
          >
            Експорт усього журналу в CSV
          </a>
        }
      >
        <div className="flex flex-wrap gap-4">
          <Select
            label="Набір вимог"
            value={dataset}
            onChange={(e) => setDataset(e.target.value)}
          >
            <option value="">Усі набори</option>
            {["S", "M", "Eng", "Rent", "L"].map((d) => (
              <option key={d} value={d}>
                {d}
              </option>
            ))}
          </Select>
          <Select
            label="Метод"
            value={method}
            onChange={(e) => setMethod(e.target.value)}
          >
            <option value="">Усі методи</option>
            {methods.map((m) => (
              <option key={m} value={m}>
                {methodName[m]}
              </option>
            ))}
          </Select>
          <Button
            variant="outline"
            onClick={() => void list.refetch()}
            disabled={list.isFetching}
          >
            Оновити
          </Button>
        </div>
      </Panel>
      {list.isLoading ? (
        <Loading />
      ) : list.isError ? (
        <Failure
          message={list.error.message}
          retry={() => void list.refetch()}
        />
      ) : !list.data?.length ? (
        <EmptyState
          title="Запусків не знайдено"
          description="Змініть фільтри або виконайте розрахунок у лабораторії."
        />
      ) : (
        <Panel title={`Збережено: ${list.data.length}`} noPadding>
          <div className="overflow-x-auto">
            <table className={tableClass}>
              <thead>
                <tr>
                  {[
                    "ID",
                    "Дата/час",
                    "Набір",
                    "Режим",
                    "Метод",
                    "α",
                    "τ",
                    "F1",
                    "P",
                    "R",
                    "FDR",
                    "Час ядра, мс",
                    "Дії",
                  ].map((h) => (
                    <th key={h}>{h}</th>
                  ))}
                </tr>
              </thead>
              <tbody>
                {list.data.map((run) => (
                  <tr key={run.id}>
                    <td title={run.id}>{run.id.slice(0, 8)}</td>
                    <td className="whitespace-nowrap">
                      {date(run.created_at)}
                    </td>
                    <td>{run.dataset}</td>
                    <td>{run.mode}</td>
                    <td>{methodName[run.method] || run.method}</td>
                    <td>{fmt(run.alpha, 2)}</td>
                    <td>{fmt(run.tau, 2)}</td>
                    <td>{fmt(run.metrics.f1)}</td>
                    <td>{fmt(run.metrics.precision)}</td>
                    <td>{fmt(run.metrics.recall)}</td>
                    <td>{fmt(run.metrics.fdr)}</td>
                    <td>{fmt(run.runtime_ms, 2)}</td>
                    <td>
                      <div className="flex gap-2">
                        <Button
                          variant="ghost"
                          onClick={() => setSelected(run.id)}
                          aria-label={`Переглянути запуск ${run.id}`}
                        >
                          Переглянути
                        </Button>
                        <Button
                          variant="danger"
                          onClick={() => {
                            remove.reset();
                            setDeleting(run);
                          }}
                          aria-label={`Видалити запуск ${run.id}`}
                        >
                          Видалити
                        </Button>
                      </div>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </Panel>
      )}
      <Modal
        isOpen={selected !== null}
        onClose={() => setSelected(null)}
        title="Деталі запуску"
        maxWidth="2xl"
      >
        {detail.isLoading ? (
          <Loading />
        ) : detail.isError ? (
          <Failure
            message={detail.error.message}
            retry={() => void detail.refetch()}
          />
        ) : (
          detail.data && <RunDetails run={detail.data} />
        )}
      </Modal>
      <Modal
        isOpen={deleting !== null}
        onClose={() => {
          if (!remove.isPending) setDeleting(null);
        }}
        title="Видалити розрахунок?"
        footer={
          <>
            <Button
              variant="outline"
              disabled={remove.isPending}
              onClick={() => setDeleting(null)}
            >
              Скасувати
            </Button>
            <Button
              variant="danger"
              isLoading={remove.isPending}
              disabled={remove.isPending}
              onClick={() => deleting && remove.mutate(deleting.id)}
            >
              Підтвердити видалення
            </Button>
          </>
        }
      >
        <p className="text-sm break-all">
          Запуск {deleting?.id} буде видалено з журналу. Цю дію неможливо
          скасувати.
        </p>
        {remove.isError && (
          <p role="alert" className="mt-3 text-[var(--bad)]">
            {remove.error.message}
          </p>
        )}
      </Modal>
    </div>
  );
}

function RunDetails({ run }: { run: RunOut }) {
  const entries = [
    ["ID", run.id],
    ["Дата/час", date(run.created_at)],
    ["Набір / режим", `${run.dataset} / ${run.mode}`],
    ["Метод", methodName[run.method] || run.method],
    ["Модель", run.model_name],
    ["α / τ", `${fmt(run.alpha, 2)} / ${fmt(run.tau, 2)}`],
    [
      "Джерело порогу",
      run.tau_source === "calibrated"
        ? "Калібровано на поточному наборі"
        : run.tau_source === "manual"
          ? "Задано вручну"
          : run.tau_source,
    ],
    ["F1-міра", fmt(run.metrics.f1)],
    ["Точність P", fmt(run.metrics.precision)],
    ["Повнота R", fmt(run.metrics.recall)],
    ["FDR — частка хибних зв’язків", fmt(run.metrics.fdr)],
    [
      "TP / FP / FN",
      `${fmt(run.metrics.tp, 0)} / ${fmt(run.metrics.fp, 0)} / ${fmt(run.metrics.fn, 0)}`,
    ],
    ["Кількість зв’язків", fmt(run.n_links, 0)],
    ["Первинний час ядра, мс", fmt(run.runtime_ms, 2)],
  ];
  return (
    <dl className="grid grid-cols-1 sm:grid-cols-2 gap-4 text-sm">
      {entries.map(([label, value]) => (
        <div key={label}>
          <dt className="text-[var(--muted)]">{label}</dt>
          <dd className="mt-1 break-all font-medium">{value}</dd>
        </div>
      ))}
    </dl>
  );
}
