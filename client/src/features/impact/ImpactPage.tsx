import { useRef, useState } from "react";
import { useSearchParams } from "react-router-dom";
import { StructureFields } from "../shared/RequirementView";
import { useMutation, useQuery } from "@tanstack/react-query";
import { apiClient, type ImpactRunRequest } from "../../api/client";
import {
  Badge,
  Button,
  EmptyState,
  Input,
  Panel,
  Segmented,
  Select,
  Slider,
  Textarea,
  useToast,
} from "../../components/ui";
import {
  Failure,
  fmt,
  Loading,
  Metric,
  methodName,
  pct,
  tableClass,
  useDatasetContext,
} from "../shared/research";

export function ImpactPage() {
  const context = useDatasetContext();
  return <ImpactWorkspace key={`${context.dataset}:${context.mode}`} />;
}

function ImpactWorkspace() {
  const { dataset, mode, meta, query: datasetQuery } = useDatasetContext();
  const { showToast } = useToast();
  const [params] = useSearchParams();
  const lock = useRef(false);
  const [numericErrors, setNumericErrors] = useState<Record<string, boolean>>(
    {},
  );
  const [scenarioId, setScenarioId] = useState(
    params.has("target")
      ? "custom"
      : dataset === "M"
        ? "scenario-new-01"
        : dataset === "Eng"
          ? "scenario-eng-new-01"
          : "custom",
  );
  const [type, setType] = useState(params.has("target") ? "modify" : "add");
  const [targetId, setTargetId] = useState(params.get("target") || "");
  const [text, setText] = useState(params.get("text") || "");
  const [component, setComponent] = useState(params.get("component") || "");
  const [action, setAction] = useState("");
  const [object, setObject] = useState("");
  const [condition, setCondition] = useState("");
  const [manualFields, setManualFields] = useState(false);
  const [alpha, setAlpha] = useState(0.6);
  const [tau, setTau] = useState(0.42);
  const [guard, setGuard] = useState(true);
  const [guardThreshold, setGuardThreshold] = useState(0); // g_min = 0 as in the thesis protocol (section 2.2.4)
  const scenarios = useQuery({
    queryKey: ["impact-scenarios"],
    queryFn: apiClient.getImpactScenarios,
  });
  const requirements = useQuery({
    queryKey: ["requirements", dataset, mode],
    queryFn: () => apiClient.getDatasetRequirements(dataset, mode),
    enabled: type === "modify" && scenarioId === "custom",
  });
  const mutation = useMutation({
    mutationFn: (payload: ImpactRunRequest) => apiClient.runImpact(payload),
    onSuccess: () => showToast("Вектор впливу розраховано", "success"),
    onError: (e) => showToast(e.message, "error"),
    onSettled: () => {
      lock.current = false;
    },
  });
  const scenario = scenarios.data?.find(
    (s) => s.id === scenarioId && (s.dataset || "M") === dataset,
  );
  const result = !mutation.isPending ? mutation.data : undefined;
  const selected =
    result?.methods.find((m) => m.method === result.candidate_method) ||
    result?.methods[0];
  const resetResult = () => mutation.reset();
  const selectScenario = (id: string) => {
    setScenarioId(id);
    resetResult();
  };
  const pending = mutation.isPending;
  const valid =
    !Object.values(numericErrors).some(Boolean) &&
    Boolean(
      meta &&
      !meta.is_benchmark_only &&
      (scenario ||
        (text.trim() &&
          component.trim() &&
          (type !== "modify" ||
            requirements.data?.some((r) => r.id === targetId)))),
    );
  const calculate = () => {
    if (!valid || lock.current) return;
    lock.current = true;
    mutation.mutate({
      dataset,
      mode,
      scenario_id: scenario?.id,
      type: scenario?.type || type,
      target_requirement_id:
        scenario?.target_requirement_id ||
        (type === "modify" ? targetId : undefined),
      text: scenario?.text || text.trim(),
      component: scenario?.component || component.trim(),
      methods: ["tfidf", "bert", "aoc", "hybrid"],
      alpha,
      tau,
      guard_link_enabled: guard,
      guard_link_threshold: guardThreshold,
      aoc:
        !scenario && manualFields ? { action, object, condition } : undefined,
    });
  };
  return (
    <div className="space-y-5">
      <header>
        <h1 className="text-xl font-semibold">Зміни вимог</h1>
        <p className="text-sm text-[var(--muted)] mt-1">
          Кандидати на прямий вплив · {dataset}-{mode}. SSR характеризує список
          перегляду, а не економію часу.
        </p>
      </header>
      {datasetQuery.isError && (
        <Failure
          message={datasetQuery.error.message}
          retry={() => void datasetQuery.refetch()}
        />
      )}
      {scenarios.isPending ? (
        <Loading />
      ) : scenarios.isError ? (
        <Failure
          message={scenarios.error.message}
          retry={() => void scenarios.refetch()}
        />
      ) : (
        <Panel title="Сценарій зміни">
          <fieldset
            disabled={pending}
            className="space-y-4 disabled:opacity-60"
          >
            <Select
              id="impact-scenario"
              label="Сценарій"
              value={scenarioId}
              onChange={(e) => selectScenario(e.target.value)}
            >
              <option value="custom">Власна вимога</option>
              {scenarios.data.map((s) => (
                <option
                  key={s.id}
                  value={s.id}
                  disabled={dataset !== (s.dataset || "M")}
                >
                  {s.target_requirement_id} ·{" "}
                  {s.type === "modify" ? "Модифікація" : "Додавання"}
                </option>
              ))}
            </Select>
            {scenario ? (
              <div className="space-y-2 text-sm">
                <Badge variant="blue">
                  {scenario.target_requirement_id} · {scenario.component}
                </Badge>
                <p>{scenario.text}</p>
                <p className="text-[var(--muted)]">
                  Еталонних залежностей: {scenario.expected_impact_count}.
                  Сценарій призначений для набору {scenario.dataset || "M"}.
                </p>
              </div>
            ) : (
              <>
                <Segmented
                  value={type}
                  onChange={(value) => {
                    setType(value);
                    resetResult();
                  }}
                  options={[
                    { value: "add", label: "Додавання" },
                    { value: "modify", label: "Модифікація" },
                  ]}
                />
                {type === "modify" &&
                  (requirements.isPending ? (
                    <Loading />
                  ) : requirements.isError ? (
                    <Failure
                      message={requirements.error.message}
                      retry={() => void requirements.refetch()}
                    />
                  ) : (
                    <Select
                      id="impact-target"
                      label="Вимога для модифікації"
                      value={targetId}
                      onChange={(e) => {
                        setTargetId(e.target.value);
                        const r = requirements.data?.find(
                          (r) => r.id === e.target.value,
                        );
                        setText(r?.text || "");
                        setComponent(r?.component || "");
                        resetResult();
                      }}
                    >
                      <option value="">Оберіть вимогу</option>
                      {requirements.data?.map((r) => (
                        <option key={r.id} value={r.id}>
                          {r.custom_id} · {r.text.slice(0, 70)}
                        </option>
                      ))}
                    </Select>
                  ))}
                <Textarea
                  id="impact-text"
                  label="Текст нової або зміненої вимоги"
                  rows={4}
                  value={text}
                  onChange={(e) => {
                    setText(e.target.value);
                    resetResult();
                  }}
                />
                <Input
                  id="impact-component"
                  label="Компонент"
                  value={component}
                  onChange={(e) => {
                    setComponent(e.target.value);
                    resetResult();
                  }}
                />
                <label className="flex items-center gap-2 text-sm">
                  <input
                    type="checkbox"
                    checked={manualFields}
                    onChange={(e) => {
                      setManualFields(e.target.checked);
                      resetResult();
                    }}
                  />
                  Задати поля AOC вручну
                </label>
                {manualFields && (
                  <div className="grid gap-3 md:grid-cols-3">
                    <Input
                      id="impact-action"
                      label="Дія"
                      value={action}
                      onChange={(e) => {
                        setAction(e.target.value);
                        resetResult();
                      }}
                    />
                    <Input
                      id="impact-object"
                      label="Об’єкт"
                      value={object}
                      onChange={(e) => {
                        setObject(e.target.value);
                        resetResult();
                      }}
                    />
                    <Input
                      id="impact-condition"
                      label="Умова"
                      value={condition}
                      onChange={(e) => {
                        setCondition(e.target.value);
                        resetResult();
                      }}
                    />
                  </div>
                )}
              </>
            )}
            <details>
              <summary className="cursor-pointer text-sm font-medium">
                Розширені параметри α, τ та GuardLink
              </summary>
              <p className="text-sm text-[var(--muted)] my-3">
                α — вага семантики; τ — мінімальна оцінка кандидата. GuardLink
                враховує відповідність дії та умови.
              </p>
              <div className="grid gap-5 sm:grid-cols-3">
                <Slider
                  label="Баланс α"
                  value={alpha}
                  onValidityChange={(valid) => {
                    setNumericErrors((e) => ({ ...e, alpha: !valid }));
                    resetResult();
                  }}
                  onChange={(v) => {
                    setAlpha(v);
                    resetResult();
                  }}
                  min={0}
                  max={1}
                />
                <Slider
                  label="Поріг τ"
                  value={tau}
                  onValidityChange={(valid) => {
                    setNumericErrors((e) => ({ ...e, tau: !valid }));
                    resetResult();
                  }}
                  onChange={(v) => {
                    setTau(v);
                    resetResult();
                  }}
                  min={0.1}
                  max={0.9}
                />
                <Slider
                  label="Поріг GuardLink"
                  value={guardThreshold}
                  onValidityChange={(valid) => {
                    setNumericErrors((e) => ({ ...e, guard: !valid }));
                    resetResult();
                  }}
                  onChange={(v) => {
                    setGuardThreshold(v);
                    resetResult();
                  }}
                  min={0}
                  max={1}
                  disabled={!guard}
                />
              </div>
              <label className="flex items-center gap-2 text-sm">
                <input
                  type="checkbox"
                  checked={guard}
                  onChange={(e) => {
                    setGuard(e.target.checked);
                    setNumericErrors((e) => ({ ...e, guard: false }));
                    resetResult();
                  }}
                />
                Враховувати зв’язок «дія–умова» (GuardLink)
              </label>
            </details>
          </fieldset>
          {!valid && !meta?.is_benchmark_only && (
            <p role="alert" className="text-sm mt-3">
              Заповніть текст і компонент, оберіть ціль модифікації та перевірте
              числові параметри.
            </p>
          )}
          <Button
            className="mt-4"
            variant="primary"
            isLoading={pending}
            disabled={!valid}
            onClick={calculate}
          >
            Розрахувати вектор впливу
          </Button>
          {meta?.is_benchmark_only && (
            <p className="text-sm mt-2 text-[var(--muted)]">
              Набір L призначений лише для вимірювання швидкодії.
            </p>
          )}
        </Panel>
      )}
      {pending && (
        <div role="status">
          <p className="text-sm">
            Обчислення кандидатів; перше завантаження моделі може тривати довше.
          </p>
          <Loading />
        </div>
      )}
      {mutation.isError && (
        <Failure message={mutation.error.message} retry={calculate} />
      )}
      {!pending && !result && !mutation.isError && (
        <EmptyState
          title="Результатів ще немає"
          description="Оберіть сценарій або введіть вимогу та запустіть аналіз."
        />
      )}
      {result && selected && (
        <>
          <Panel title="Цільова вимога та структурні поля">
            <p className="text-sm mb-2">
              Компонент: {scenario?.component || component}
            </p>
            <p className="text-sm mb-4">{result.target_text}</p>
            <StructureFields
              aoc={result.extracted_aoc}
              rae={result.extracted_rae}
            />
            <p className="text-sm text-[var(--muted)] mt-3">
              {scenario && mode === "prepared"
                ? "AOC підготовлено автором сценарію."
                : manualFields && !scenario
                  ? "AOC введено вручну."
                  : "AOC вилучено автоматично."}{" "}
              RAE вилучено автоматично. Це симуляція без запису вимоги до
              набору.
            </p>
          </Panel>
          <div className="grid gap-3 sm:grid-cols-2 xl:grid-cols-4">
            <Metric
              label="IR — повнота виявлення впливу"
              value={pct(selected.ida)}
            />
            <Metric
              label="SSR — скорочення простору пошуку"
              value={`${fmt(selected.ssr, 1)}%`}
            />
            <Metric
              label={`Кандидати · ${methodName[selected.method]}`}
              value={`${selected.candidates_count} із ${selected.total_requirements} вимог для перегляду`}
            />
            <Metric label="Точність P" value={pct(selected.precision)} />
          </div>
          {!result.has_ground_truth && (
            <p className="text-sm text-[var(--muted)]">
              Для власної вимоги еталон не заданий: IR, P, TP, FP і FN не
              оцінюються.
            </p>
          )}
          <Panel
            title="Порівняння методів"
            subtitle={`Час запиту на сервері: ${fmt(result.runtime_ms, 1)} мс`}
          >
            <div className="overflow-auto">
              <table className={tableClass}>
                <thead>
                  <tr>
                    {["Метод", "TP", "FP", "FN", "IR", "SSR", "Кандидати"].map(
                      (h) => (
                        <th key={h}>{h}</th>
                      ),
                    )}
                  </tr>
                </thead>
                <tbody>
                  {result.methods.map((m) => (
                    <tr key={m.method}>
                      <td>{methodName[m.method] || m.method}</td>
                      <td>{m.tp ?? "—"}</td>
                      <td>{m.fp ?? "—"}</td>
                      <td>{m.fn ?? "—"}</td>
                      <td>{pct(m.ida)}</td>
                      <td>{fmt(m.ssr, 1)}%</td>
                      <td>{m.candidates_count}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </Panel>
          <Panel
            title={`Кандидати · ${methodName[result.candidate_method || "hybrid"]}`}
            subtitle="У порядку спадання оцінки; еталонні залежності позначені зеленим."
          >
            {result.candidates.length === 0 ? (
              <EmptyState title="Кандидатів за цим порогом немає" />
            ) : (
              <div className="overflow-auto">
                <table className={tableClass}>
                  <thead>
                    <tr>
                      <th>Вимога</th>
                      <th>Компонент і текст</th>
                      <th>Оцінка</th>
                      <th>Еталон</th>
                    </tr>
                  </thead>
                  <tbody>
                    {[...result.candidates]
                      .sort((a, b) => b.score - a.score)
                      .map((c) => (
                        <tr key={c.id}>
                          <td className="whitespace-nowrap">{c.custom_id}</td>
                          <td>
                            <p className="text-xs text-[var(--muted)] mb-1">
                              {c.component}
                            </p>
                            {c.text}
                            <p className="text-xs text-[var(--muted)] mt-1">
                              {c.reasons.join(" · ")}
                            </p>
                          </td>
                          <td>{fmt(c.score)}</td>
                          <td>
                            <Badge
                              variant={c.status === "tp" ? "ok" : "outline"}
                            >
                              {c.status === "tp"
                                ? "Еталонний зв’язок"
                                : c.status === "fp"
                                  ? "Поза еталоном"
                                  : "Без розмітки"}
                            </Badge>
                          </td>
                        </tr>
                      ))}
                  </tbody>
                </table>
              </div>
            )}
          </Panel>
        </>
      )}
    </div>
  );
}
