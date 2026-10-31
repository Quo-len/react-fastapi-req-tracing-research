import { useMemo, useState } from "react";
import { useMutation, useQuery } from "@tanstack/react-query";
import {
  impactMethods,
  projectsApi,
  type SimulateRequest,
} from "../../api/projects";
import {
  Button,
  EmptyState,
  Input,
  Panel,
  Segmented,
  Select,
  Textarea,
  useToast,
} from "../../components/ui";
import { fmt, Loading, Metric, tableClass } from "../shared/research";
import type { ProjectData } from "./useProjectData";

export function ImpactTab({
  projectId,
  data,
}: {
  projectId: string;
  data: ProjectData;
}) {
  const { showToast } = useToast();
  const [mode, setMode] = useState<"add" | "modify">("add");
  const [targetId, setTargetId] = useState("");
  const [text, setText] = useState("");
  const [component, setComponent] = useState("");
  const [method, setMethod] = useState(impactMethods[0].value);
  const [alpha, setAlpha] = useState("0.60");
  const [tau, setTau] = useState("0.42");
  const [inspectId, setInspectId] = useState("");

  const components = useMemo(
    () => [...new Set(data.requirements.map((r) => r.component || "Загальні"))],
    [data.requirements],
  );
  const valid =
    text.trim() !== "" &&
    (mode === "add" || targetId !== "") &&
    [alpha, tau].every(
      (v) => v.trim() !== "" && Number.isFinite(+v) && +v >= 0 && +v <= 1,
    );

  const simulate = useMutation({
    mutationFn: (payload: SimulateRequest) =>
      projectsApi.simulate(projectId, payload),
    onError: (error) => showToast(error.message, "error"),
  });
  const current = useQuery({
    queryKey: ["p", projectId, "impact-of", inspectId],
    queryFn: () => projectsApi.impactOf(projectId, inspectId),
    enabled: Boolean(inspectId),
  });

  const selectTarget = (id: string) => {
    setTargetId(id);
    const req = data.byId.get(id);
    if (req) {
      setText(req.text);
      setComponent(req.component || "Загальні");
    }
  };

  const run = () => {
    if (!valid) return;
    simulate.mutate({
      text: text.trim(),
      mode,
      target_requirement_id: mode === "modify" ? targetId : undefined,
      component: component.trim() || "Загальні",
      method,
      alpha: Number(alpha),
      threshold: Number(tau),
    });
  };

  const result = simulate.data;

  if (data.requirements.length === 0) {
    return (
      <EmptyState
        title="Вимог ще немає"
        description="Додайте вимоги на вкладці «Вимоги», щоб оцінювати вплив змін."
      />
    );
  }

  return (
    <div className="space-y-4">
      <Panel
        title="Моделювання зміни вимоги"
        subtitle="Аналіз виконується як симуляція: нова чи змінена вимога не записується в проєкт."
      >
        <fieldset disabled={simulate.isPending} className="space-y-3">
          <Segmented
            value={mode}
            onChange={(v) => {
              setMode(v);
              simulate.reset();
            }}
            options={[
              { value: "add", label: "Додавання нової вимоги" },
              { value: "modify", label: "Модифікація наявної" },
            ]}
          />
          {mode === "modify" && (
            <Select
              label="Вимога, що змінюється"
              value={targetId}
              onChange={(e) => selectTarget(e.target.value)}
            >
              <option value="">Оберіть вимогу…</option>
              {data.requirements.map((r) => (
                <option key={r._id} value={r._id}>
                  {r.custom_id} · {r.text.slice(0, 80)}
                </option>
              ))}
            </Select>
          )}
          <Textarea
            label={
              mode === "add" ? "Текст нової вимоги" : "Нова редакція вимоги"
            }
            rows={3}
            value={text}
            onChange={(e) => setText(e.target.value)}
            placeholder="Система повинна…"
          />
          <div className="grid gap-3 md:grid-cols-4 items-end">
            <Input
              label="Компонент"
              list="impact-components"
              value={component}
              onChange={(e) => setComponent(e.target.value)}
              placeholder="Загальні"
            />
            <Select
              label="Метод"
              value={method}
              onChange={(e) => setMethod(e.target.value)}
            >
              {impactMethods.map((m) => (
                <option key={m.value} value={m.value}>
                  {m.label}
                </option>
              ))}
            </Select>
            <Input
              label="Вага семантики α"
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
              step={0.01}
              value={tau}
              onChange={(e) => setTau(e.target.value)}
            />
          </div>
          <datalist id="impact-components">
            {components.map((c) => (
              <option key={c} value={c} />
            ))}
          </datalist>
        </fieldset>
        <Button
          className="mt-4"
          onClick={run}
          disabled={!valid || simulate.isPending}
          isLoading={simulate.isPending}
        >
          Розрахувати вплив
        </Button>
      </Panel>

      {result && (
        <Panel title="Кандидати прямого впливу">
          <div className="grid gap-3 grid-cols-2 md:grid-cols-4 mb-4">
            <Metric label="Кандидатів" value={String(result.affected_count)} />
            <Metric
              label="Доступних вимог"
              value={String(result.total_requirements)}
            />
            <Metric
              label="Скорочення пошуку SSR"
              value={`${fmt(result.reduction_percentage, 1)}%`}
            />
            <Metric label="Поріг τ" value={fmt(result.threshold, 2)} />
          </div>
          {result.candidates.length === 0 ? (
            <EmptyState
              title="Кандидатів немає"
              description="Жодна вимога не досягла порогу. Зменште τ або перевірте формулювання."
            />
          ) : (
            <div className="overflow-auto max-h-[480px]">
              <table className={tableClass}>
                <thead>
                  <tr>
                    <th>Вимога</th>
                    <th>Компонент</th>
                    <th>Текст</th>
                    <th>Оцінка</th>
                    <th>SBERT</th>
                    <th>Структурна</th>
                  </tr>
                </thead>
                <tbody>
                  {result.candidates.map((c) => (
                    <tr key={c.requirement_id}>
                      <td className="font-medium whitespace-nowrap">
                        {c.custom_id}
                      </td>
                      <td>{c.component || "Загальні"}</td>
                      <td>{c.text}</td>
                      <td className="font-semibold">
                        {fmt(c.similarity_score)}
                      </td>
                      <td>{fmt(c.bert_score)}</td>
                      <td>{fmt(c.struct_score)}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
          <p className="text-sm text-[var(--muted)] mt-2">
            Кандидати впорядковано за спаданням оцінки. Список підказує, які
            вимоги переглянути; він не доводить причинного впливу.
          </p>
        </Panel>
      )}

      <Panel
        title="Вплив за зв’язками проєкту"
        subtitle="Вимоги, пов’язані з обраною вимогою ручними або застосованими зв’язками."
      >
        <Select
          label="Вимога"
          value={inspectId}
          onChange={(e) => setInspectId(e.target.value)}
        >
          <option value="">Оберіть вимогу…</option>
          {data.requirements.map((r) => (
            <option key={r._id} value={r._id}>
              {r.custom_id} · {r.text.slice(0, 80)}
            </option>
          ))}
        </Select>
        {inspectId &&
          (current.isPending ? (
            <Loading />
          ) : (
            current.data &&
            (current.data.affected_requirements.length === 0 ? (
              <p className="text-sm mt-3">
                Ця вимога ще не має зв’язків у проєкті.
              </p>
            ) : (
              <ul className="mt-3 space-y-1 text-sm">
                {current.data.affected_requirements.map((id) => (
                  <li key={id}>
                    <span className="font-medium">{data.label(id)}</span>{" "}
                    <span className="text-[var(--muted)]">
                      {data.byId.get(id)?.text}
                    </span>
                  </li>
                ))}
              </ul>
            ))
          ))}
      </Panel>
    </div>
  );
}
