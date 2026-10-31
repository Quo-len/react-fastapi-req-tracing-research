import { useMemo, useState } from "react";
import { useMutation, useQuery } from "@tanstack/react-query";
import { Check, CheckCheck, Eye, Trash2 } from "lucide-react";
import {
  methodLabel,
  projectMethods,
  projectsApi,
  type TracingRun,
} from "../../api/projects";
import {
  Badge,
  Button,
  EmptyState,
  Input,
  Panel,
  Select,
  useToast,
} from "../../components/ui";
import { fmt, Loading, tableClass } from "../shared/research";
import type { ProjectData } from "./useProjectData";

const pairKey = (a: string, b: string) => (a < b ? `${a}|${b}` : `${b}|${a}`);

export function TracingTab({
  projectId,
  data,
}: {
  projectId: string;
  data: ProjectData;
}) {
  const { showToast } = useToast();
  const [method, setMethod] = useState(projectMethods[0].value);
  const [alpha, setAlpha] = useState("0.60");
  const [tau, setTau] = useState("0.45");
  const [selectedRun, setSelectedRun] = useState<string | null>(null);

  const runs = useQuery({
    queryKey: ["p", projectId, "runs"],
    queryFn: () => projectsApi.runs(projectId),
  });
  const runLinks = useQuery({
    queryKey: ["p", projectId, "run-links", selectedRun],
    queryFn: () => projectsApi.links(projectId, selectedRun!),
    enabled: Boolean(selectedRun),
  });

  const valid = [alpha, tau].every(
    (v) => v.trim() !== "" && Number.isFinite(+v) && +v >= 0 && +v <= 1,
  );
  const enough = data.requirements.length >= 2;
  const onError = (error: Error) => showToast(error.message, "error");

  const run = useMutation({
    mutationFn: () =>
      projectsApi.runTracing(projectId, method, Number(tau), Number(alpha)),
    onSuccess: (r) => {
      showToast(
        `${methodLabel(r.method)}: знайдено кандидатів ${r.link_count ?? 0}`,
        "success",
      );
      setSelectedRun(r._id);
      void data.invalidate();
    },
    onError,
  });
  const batch = useMutation({
    mutationFn: () =>
      projectsApi.batchRun(projectId, Number(tau), Number(alpha)),
    onSuccess: () => {
      showToast("Усі методи виконано зі спільним порогом", "success");
      void data.invalidate();
    },
    onError,
  });
  const apply = useMutation({
    mutationFn: (runId: string) => projectsApi.applyRun(projectId, runId),
    onSuccess: (r) => {
      showToast(r.message, "success");
      void data.invalidate();
    },
    onError,
  });
  const removeRun = useMutation({
    mutationFn: (runId: string) => projectsApi.deleteRun(projectId, runId),
    onSuccess: (_, runId) => {
      if (runId === selectedRun) setSelectedRun(null);
      void data.invalidate();
    },
    onError,
  });
  const removeAll = useMutation({
    mutationFn: () => projectsApi.deleteAllRuns(projectId),
    onSuccess: () => {
      setSelectedRun(null);
      showToast("Історію запусків очищено", "success");
      void data.invalidate();
    },
    onError,
  });
  const accept = useMutation({
    mutationFn: (linkId: string) => projectsApi.acceptLink(projectId, linkId),
    onSuccess: () => {
      showToast("Зв’язок додано до проєкту", "success");
      void data.invalidate();
    },
    onError,
  });

  const busy = run.isPending || batch.isPending;
  const accepted = useMemo(
    () => new Set(data.links.map((l) => pairKey(l.source_id, l.target_id))),
    [data.links],
  );
  const reference = useMemo(
    () =>
      new Set(
        data.links
          .filter((l) => l.is_manual)
          .map((l) => pairKey(l.source_id, l.target_id)),
      ),
    [data.links],
  );
  const current = runs.data?.find((r) => r._id === selectedRun);
  const candidates = [...(runLinks.data || [])].sort(
    (a, b) => b.similarity_score - a.similarity_score,
  );

  return (
    <div className="space-y-4">
      <Panel title="Запуск трасування">
        <fieldset
          disabled={busy}
          className="grid gap-3 md:grid-cols-[2fr_1fr_1fr] items-end"
        >
          <Select
            label="Метод"
            value={method}
            onChange={(e) => setMethod(e.target.value)}
          >
            {projectMethods.map((m) => (
              <option key={m.value} value={m.value}>
                {m.label}
              </option>
            ))}
          </Select>
          <Input
            label="Вага семантики α (гібрид)"
            type="number"
            min={0}
            max={1}
            step={0.05}
            value={alpha}
            onChange={(e) => setAlpha(e.target.value)}
          />
          <Input
            label="Поріг τ"
            type="number"
            min={0}
            max={1}
            step={0.05}
            value={tau}
            onChange={(e) => setTau(e.target.value)}
          />
        </fieldset>
        {!valid && (
          <p role="alert" className="text-sm text-[var(--bad)] mt-3">
            Введіть α і τ у межах від 0 до 1.
          </p>
        )}
        {!enough && (
          <p className="text-sm mt-3">
            Для трасування потрібно щонайменше дві вимоги.
          </p>
        )}
        <p className="text-sm text-[var(--muted)] mt-3">
          {data.groundTruth?.has_ground_truth
            ? `Метрики якості обчислюються відносно ${data.groundTruth.count} ручних (еталонних) зв’язків проєкту.`
            : "Ручних зв’язків немає, тому точність, повнота та F1 не обчислюються. Створіть зв’язки вручну або завантажте тестовий набір."}
        </p>
        <div className="flex flex-wrap gap-2 mt-4">
          <Button
            onClick={() => run.mutate()}
            disabled={!valid || !enough || busy}
            isLoading={run.isPending}
          >
            Запустити метод
          </Button>
          <Button
            variant="outline"
            onClick={() => batch.mutate()}
            disabled={!valid || !enough || busy}
            isLoading={batch.isPending}
          >
            Порівняти всі методи
          </Button>
        </div>
        {busy && (
          <p role="status" className="text-sm mt-3">
            Виконується розрахунок. Перше завантаження моделі може тривати
            довше.
          </p>
        )}
      </Panel>

      <Panel
        title="Історія запусків"
        actions={
          (runs.data?.length || 0) > 0 && (
            <Button
              size="sm"
              variant="ghost"
              icon={<Trash2 size={14} />}
              isLoading={removeAll.isPending}
              onClick={() => {
                if (
                  window.confirm(
                    "Видалити всі запуски та їхні кандидатні зв’язки? Зв’язки проєкту збережуться.",
                  )
                )
                  removeAll.mutate();
              }}
            >
              Очистити
            </Button>
          )
        }
      >
        {runs.isPending ? (
          <Loading />
        ) : !runs.data?.length ? (
          <EmptyState
            title="Запусків ще немає"
            description="Запустіть метод трасування, щоб отримати кандидатні зв’язки."
          />
        ) : (
          <div className="overflow-auto">
            <table className={tableClass}>
              <thead>
                <tr>
                  <th>Час</th>
                  <th>Метод</th>
                  <th>τ</th>
                  <th>α</th>
                  <th>Кандидатів</th>
                  <th>P</th>
                  <th>R</th>
                  <th>F1</th>
                  <th>FDR</th>
                  <th>Час ядра, с</th>
                  <th>Стан</th>
                  <th className="text-right">Дії</th>
                </tr>
              </thead>
              <tbody>
                {runs.data.map((r: TracingRun) => (
                  <tr
                    key={r._id}
                    className={
                      r._id === selectedRun
                        ? "bg-[var(--accent-soft)]"
                        : undefined
                    }
                  >
                    <td className="whitespace-nowrap">
                      {new Date(r.created_at).toLocaleString("uk-UA")}
                    </td>
                    <td className="font-medium">{methodLabel(r.method)}</td>
                    <td>{fmt(r.threshold, 2)}</td>
                    <td>
                      {r.method.startsWith("Hybrid") ? fmt(r.alpha, 2) : "—"}
                    </td>
                    <td>{r.link_count ?? 0}</td>
                    <td>{fmt(r.precision)}</td>
                    <td>{fmt(r.recall)}</td>
                    <td className="font-semibold">{fmt(r.f1)}</td>
                    <td>{fmt(r.fdr)}</td>
                    <td>{fmt(r.execution_time, 3)}</td>
                    <td>
                      {r.is_outdated ? (
                        <Badge
                          variant="warning"
                          title="Вимоги змінено після запуску"
                        >
                          Застарілий
                        </Badge>
                      ) : (
                        <Badge variant="ok">Актуальний</Badge>
                      )}
                    </td>
                    <td>
                      <div className="flex justify-end gap-1">
                        <Button
                          size="sm"
                          variant="ghost"
                          icon={<Eye size={14} />}
                          onClick={() => setSelectedRun(r._id)}
                        >
                          Кандидати
                        </Button>
                        <Button
                          size="sm"
                          variant="ghost"
                          icon={<CheckCheck size={14} />}
                          disabled={apply.isPending}
                          onClick={() => {
                            if (
                              window.confirm(
                                "Застосувати всі кандидати цього запуску до проєкту? Попередньо застосовані автоматичні зв’язки буде замінено, ручні збережуться.",
                              )
                            )
                              apply.mutate(r._id);
                          }}
                        >
                          Застосувати
                        </Button>
                        <Button
                          size="sm"
                          variant="ghost"
                          icon={<Trash2 size={14} />}
                          aria-label="Видалити запуск"
                          disabled={removeRun.isPending}
                          onClick={() => {
                            if (window.confirm("Видалити цей запуск?"))
                              removeRun.mutate(r._id);
                          }}
                        />
                      </div>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
            <p className="text-sm text-[var(--muted)] mt-2">
              P, R, F1 і FDR обчислюються лише за наявності ручних (еталонних)
              зв’язків проєкту.
            </p>
          </div>
        )}
      </Panel>

      {current && (
        <Panel
          title={`Кандидатні зв’язки · ${methodLabel(current.method)} · τ = ${fmt(current.threshold, 2)}`}
        >
          {runLinks.isPending ? (
            <Loading />
          ) : candidates.length === 0 ? (
            <EmptyState
              title="Кандидатів немає"
              description="За цим порогом жодна пара не пройшла відсікання."
            />
          ) : (
            <div className="overflow-auto max-h-[480px]">
              <table className={tableClass}>
                <thead>
                  <tr>
                    <th>Вимога</th>
                    <th>Пов’язана вимога</th>
                    <th>Оцінка</th>
                    <th>Еталон</th>
                    <th className="text-right">Дія</th>
                  </tr>
                </thead>
                <tbody>
                  {candidates.map((l) => {
                    const key = pairKey(l.source_id, l.target_id);
                    const inProject = accepted.has(key);
                    return (
                      <tr key={l._id}>
                        <td title={data.byId.get(l.source_id)?.text}>
                          <span className="font-medium">
                            {data.label(l.source_id)}
                          </span>{" "}
                          <span className="text-[var(--muted)]">
                            {data.byId.get(l.source_id)?.text}
                          </span>
                        </td>
                        <td title={data.byId.get(l.target_id)?.text}>
                          <span className="font-medium">
                            {data.label(l.target_id)}
                          </span>{" "}
                          <span className="text-[var(--muted)]">
                            {data.byId.get(l.target_id)?.text}
                          </span>
                        </td>
                        <td>{fmt(l.similarity_score)}</td>
                        <td>
                          {reference.has(key) ? (
                            <Badge variant="ok">TP</Badge>
                          ) : data.groundTruth?.has_ground_truth ? (
                            <Badge variant="outline">FP</Badge>
                          ) : (
                            "—"
                          )}
                        </td>
                        <td className="text-right">
                          {inProject ? (
                            <span className="text-sm text-[var(--ok)]">
                              У проєкті
                            </span>
                          ) : (
                            <Button
                              size="sm"
                              variant="outline"
                              icon={<Check size={14} />}
                              disabled={accept.isPending}
                              onClick={() => accept.mutate(l._id)}
                            >
                              Прийняти
                            </Button>
                          )}
                        </td>
                      </tr>
                    );
                  })}
                </tbody>
              </table>
            </div>
          )}
        </Panel>
      )}
    </div>
  );
}
