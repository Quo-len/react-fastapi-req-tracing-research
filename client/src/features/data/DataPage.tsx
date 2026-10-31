import { useState } from "react";
import { Link, useSearchParams } from "react-router-dom";
import { useQuery } from "@tanstack/react-query";
import { apiClient } from "../../api/client";
import { Button, EmptyState, Input, Panel, Select } from "../../components/ui";
import { Failure, Loading, useDatasetContext } from "../shared/research";
import { RequirementView, StructureFields } from "../shared/RequirementView";

export function DataPage() {
  const { dataset, mode, meta } = useDatasetContext();
  const [params] = useSearchParams();
  const [search, setSearch] = useState("");
  const [component, setComponent] = useState("");
  const [selectedId, setSelectedId] = useState("");
  const [compare, setCompare] = useState(false);
  const query = useQuery({
    queryKey: ["requirements", dataset, mode],
    queryFn: () => apiClient.getDatasetRequirements(dataset, mode),
  });
  const otherMode = mode === "auto" ? "prepared" : "auto";
  const other = useQuery({
    queryKey: ["requirements", dataset, otherMode],
    queryFn: () => apiClient.getDatasetRequirements(dataset, otherMode),
    enabled: compare && Boolean(meta?.modes.includes(otherMode)),
  });
  const requirements = query.data || [];
  const selected =
    requirements.find((r) => r.id === selectedId) ||
    requirements.find(
      (r) =>
        r.aoc?.condition &&
        /(після|якщо|коли|при\s|when|after|if\s)/i.test(r.text),
    ) ||
    requirements[0];
  const filtered = requirements.filter(
    (r) =>
      (!component || r.component === component) &&
      `${r.id} ${r.text} ${r.component}`
        .toLowerCase()
        .includes(search.trim().toLowerCase()),
  );
  const counterpart = other.data?.find((r) => r.id === selected?.id);
  return (
    <div className="space-y-4">
      <header>
        <h1 className="text-xl font-semibold">Вимоги та їх структура</h1>
        <p className="text-sm text-[var(--muted)] mt-1">
          {dataset} · {requirements.length} вимог ·{" "}
          {new Set(requirements.map((r) => r.component)).size} компонентів
        </p>
      </header>
      <p className="text-sm">
        Prepared — поля, підготовлені автором. Auto — автоматичне вилучення за
        правилами; поля можуть бути неповними. AOC виділяє умову, RAE — роль.
      </p>
      {query.isPending ? (
        <Loading />
      ) : query.isError ? (
        <Failure
          message={query.error.message}
          retry={() => void query.refetch()}
        />
      ) : (
        <>
          <div className="grid gap-3 items-end md:grid-cols-[1fr_1fr_auto]">
            <Input
              label="Пошук вимог"
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              placeholder="ID, текст або компонент"
            />
            <Select
              label="Компонент"
              value={component}
              onChange={(e) => setComponent(e.target.value)}
            >
              <option value="">Усі компоненти</option>
              {[...new Set(requirements.map((r) => r.component))].map((c) => (
                <option key={c}>{c}</option>
              ))}
            </Select>
            <Button
              variant="outline"
              onClick={() => {
                setSearch("");
                setComponent("");
                setSelectedId(
                  requirements.find(
                    (r) =>
                      r.aoc?.condition &&
                      /(після|якщо|коли|при\s|when|after|if\s)/i.test(r.text),
                  )?.id || "",
                );
              }}
            >
              Приклад з умовою
            </Button>
          </div>
          <div className="grid lg:grid-cols-[minmax(230px,1fr)_minmax(0,2fr)] gap-4">
            <Panel title={`Список вимог (${filtered.length})`}>
              <div className="max-h-[440px] overflow-auto space-y-2">
                {filtered.length === 0 ? (
                  <EmptyState
                    title="Вимог не знайдено"
                    description="Змініть пошук або компонент."
                  />
                ) : (
                  filtered.map((r) => (
                    <button
                      key={r.id}
                      onClick={() => setSelectedId(r.id)}
                      aria-pressed={selected?.id === r.id}
                      className={`w-full text-left p-3 rounded border text-sm ${selected?.id === r.id ? "border-[var(--accent)] bg-[var(--accent-soft)]" : "border-[var(--line)]"}`}
                    >
                      <b>{r.custom_id}</b>
                      <p className="mt-1 line-clamp-2">{r.text}</p>
                    </button>
                  ))
                )}
              </div>
            </Panel>
            {selected && (
              <Panel title={`Вихідний текст і поля · ${mode}`}>
                <RequirementView requirement={selected} />
                <div className="flex gap-4 flex-wrap mt-4">
                  {meta?.modes.includes(otherMode) && (
                    <Button
                      variant="outline"
                      onClick={() => setCompare(!compare)}
                    >
                      {compare
                        ? "Сховати порівняння"
                        : "Порівняти prepared та auto"}
                    </Button>
                  )}
                  <Link
                    className="text-sm text-[var(--accent)] underline self-center"
                    to={`/impact?${params}&target=${encodeURIComponent(selected.id)}&text=${encodeURIComponent(selected.text)}&component=${encodeURIComponent(selected.component)}`}
                  >
                    Змоделювати зміну цієї вимоги
                  </Link>
                </div>
                {compare && (
                  <div className="border-t border-[var(--line)] mt-4 pt-4">
                    <h3 className="font-semibold mb-3">
                      Ті самі вихідні дані · {otherMode}
                    </h3>
                    {other.isPending ? (
                      <Loading />
                    ) : other.isError ? (
                      <Failure
                        message={other.error.message}
                        retry={() => void other.refetch()}
                      />
                    ) : (
                      counterpart && (
                        <StructureFields
                          aoc={counterpart.aoc}
                          rae={counterpart.rae}
                        />
                      )
                    )}
                  </div>
                )}
              </Panel>
            )}
          </div>
          <p className="text-sm text-[var(--muted)]">
            Додавання та модифікація виконуються як сценарії аналізу впливу.
            Еталонні файли залишаються початковими.
          </p>
        </>
      )}
    </div>
  );
}
