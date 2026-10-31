import { useMemo, useState } from "react";
import { useMutation } from "@tanstack/react-query";
import type { Connection } from "reactflow";
import { Trash2 } from "lucide-react";
import { methodLabel, projectsApi, type ProjectLink } from "../../api/projects";
import {
  Badge,
  Button,
  EmptyState,
  Panel,
  Segmented,
  useToast,
} from "../../components/ui";
import Graph from "../../components/Graph";
import { fmt, tableClass } from "../shared/research";
import type { ProjectData } from "./useProjectData";

const pairKey = (a: string, b: string) => (a < b ? `${a}|${b}` : `${b}|${a}`);

export function LinksTab({
  projectId,
  data,
}: {
  projectId: string;
  data: ProjectData;
}) {
  const { showToast } = useToast();
  const [view, setView] = useState<"graph" | "matrix" | "list">("graph");
  const [showAll, setShowAll] = useState(data.requirements.length <= 30);
  const onError = (error: Error) => {
    showToast(error.message, "error");
    void data.invalidate();
  };

  const addLink = useMutation({
    mutationFn: ({ source, target }: { source: string; target: string }) =>
      projectsApi.addManualLink(projectId, source, target),
    onSuccess: (l) => {
      showToast(
        `Зв’язок ${data.label(l.source_id)} ↔ ${data.label(l.target_id)} додано`,
        "success",
      );
      void data.invalidate();
    },
    onError,
  });
  const removeLink = useMutation({
    mutationFn: (linkId: string) => projectsApi.deleteLink(projectId, linkId),
    onSuccess: () => {
      showToast("Зв’язок видалено", "success");
      void data.invalidate();
    },
    onError,
  });
  const clearAll = useMutation({
    mutationFn: () => projectsApi.deleteAllLinks(projectId),
    onSuccess: () => {
      showToast(
        "Зв’язки проєкту очищено, історія запусків збережена",
        "success",
      );
      void data.invalidate();
    },
    onError,
  });

  const byPair = useMemo(() => {
    const map = new Map<string, ProjectLink>();
    data.links.forEach((l) => map.set(pairKey(l.source_id, l.target_id), l));
    return map;
  }, [data.links]);

  const toggle = (a: string, b: string) => {
    const existing = byPair.get(pairKey(a, b));
    if (existing) {
      if (
        window.confirm(`Видалити зв’язок ${data.label(a)} ↔ ${data.label(b)}?`)
      )
        removeLink.mutate(existing._id);
    } else {
      addLink.mutate({ source: a, target: b });
    }
  };

  const graph = useMemo(() => {
    const linked = new Set(
      data.links.flatMap((l) => [l.source_id, l.target_id]),
    );
    const nodes = data.requirements
      .filter((r) => showAll || linked.has(r._id))
      .map((r) => ({
        id: r._id,
        position: { x: 0, y: 0 },
        data: {
          label: r.custom_id,
          fullText: `${r.custom_id} (${r.component || "Загальні"}): ${r.text}`,
        },
      }));
    const edges = data.links.map((l) => ({
      id: l._id,
      source: l.source_id,
      target: l.target_id,
      label: fmt(l.similarity_score, 2),
      data: {
        isManual: l.is_manual,
        isApplied: l.is_applied && !l.is_manual,
        score: l.similarity_score,
      },
    }));
    return { nodes, edges };
  }, [data.requirements, data.links, showAll]);

  if (data.requirements.length < 2) {
    return (
      <EmptyState
        title="Замало вимог"
        description="Додайте щонайменше дві вимоги на вкладці «Вимоги»."
      />
    );
  }

  const busy = addLink.isPending || removeLink.isPending;

  return (
    <div className="space-y-4">
      <Panel
        title={`Зв’язки проєкту (${data.links.length})`}
        subtitle="Ручні зв’язки є еталоном проєкту для метрик якості; застосовані – прийняті з запусків трасування."
        actions={
          data.links.length > 0 && (
            <Button
              size="sm"
              variant="ghost"
              icon={<Trash2 size={14} />}
              isLoading={clearAll.isPending}
              onClick={() => {
                if (
                  window.confirm(
                    "Видалити всі зв’язки проєкту, зокрема ручні (еталонні)? Історія запусків збережеться.",
                  )
                )
                  clearAll.mutate();
              }}
            >
              Очистити
            </Button>
          )
        }
      >
        <Segmented
          value={view}
          onChange={setView}
          options={[
            { value: "graph", label: "Граф" },
            { value: "matrix", label: "Матриця" },
            { value: "list", label: "Список" },
          ]}
        />

        {view === "graph" && (
          <div className="mt-4 space-y-2">
            <div className="flex flex-wrap items-center justify-between gap-2 text-sm">
              <p className="text-[var(--muted)]">
                Протягніть від однієї вимоги до іншої, щоб створити ручний
                зв’язок; хрестик на ребрі видаляє зв’язок.
              </p>
              <label className="flex items-center gap-2">
                <input
                  type="checkbox"
                  checked={showAll}
                  onChange={(e) => setShowAll(e.target.checked)}
                />
                Показати всі вимоги
              </label>
            </div>
            {graph.nodes.length === 0 ? (
              <EmptyState
                title="Зв’язків ще немає"
                description="Увімкніть «Показати всі вимоги», щоб з’єднати їх вручну, або застосуйте запуск трасування."
              />
            ) : (
              <Graph
                nodes={graph.nodes}
                edges={graph.edges}
                onConnect={(c: Connection) => {
                  if (c.source && c.target && c.source !== c.target)
                    addLink.mutate({ source: c.source, target: c.target });
                }}
                onEdgeDelete={(id) => removeLink.mutate(id)}
              />
            )}
            <p className="text-sm text-[var(--muted)]">
              Мітка «Ручний» на ребрі позначає еталонний зв’язок, «Застосовано»
              – зв’язок, прийнятий із запуску трасування. Товщина ребра
              відповідає оцінці.
            </p>
          </div>
        )}

        {view === "matrix" && (
          <div className="mt-4">
            <p className="text-sm text-[var(--muted)] mb-2">
              Клітинка показує зв’язок між вимогами рядка й стовпця. Клік додає
              ручний зв’язок або видаляє наявний.
            </p>
            <div className="overflow-auto max-h-[560px] border border-[var(--line)] rounded-[8px]">
              <table className="text-[11px] border-collapse">
                <thead className="sticky top-0 z-10 bg-[var(--panel)]">
                  <tr>
                    <th className="sticky left-0 z-20 bg-[var(--panel)] p-1">
                      ID
                    </th>
                    {data.requirements.map((r) => (
                      <th
                        key={r._id}
                        className="p-1 font-medium"
                        title={r.text}
                      >
                        <span
                          style={{
                            writingMode: "vertical-rl",
                            transform: "rotate(180deg)",
                          }}
                        >
                          {r.custom_id}
                        </span>
                      </th>
                    ))}
                  </tr>
                </thead>
                <tbody>
                  {data.requirements.map((row) => (
                    <tr key={row._id}>
                      <th
                        className="sticky left-0 bg-[var(--panel)] p-1 text-left font-medium whitespace-nowrap"
                        title={row.text}
                      >
                        {row.custom_id}
                      </th>
                      {data.requirements.map((col) => {
                        if (row._id === col._id)
                          return (
                            <td
                              key={col._id}
                              className="border border-[var(--line)] bg-[var(--line)]/40"
                            />
                          );
                        const link = byPair.get(pairKey(row._id, col._id));
                        const color = link
                          ? link.is_manual
                            ? "#1b7f4d"
                            : "#0b6a8a"
                          : undefined;
                        return (
                          <td
                            key={col._id}
                            className="border border-[var(--line)] p-0"
                          >
                            <button
                              type="button"
                              disabled={busy}
                              onClick={() => toggle(row._id, col._id)}
                              title={`${row.custom_id} ↔ ${col.custom_id}${link ? ` · ${link.is_manual ? "ручний" : "застосований"} · ${fmt(link.similarity_score, 2)}` : ""}`}
                              className="w-6 h-6 block hover:outline hover:outline-1 hover:outline-[var(--accent)]"
                              style={{
                                backgroundColor: color,
                                opacity: link ? 0.85 : 1,
                              }}
                            />
                          </td>
                        );
                      })}
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
            <div className="flex gap-4 text-sm mt-2">
              <span className="flex items-center gap-1">
                <span
                  className="inline-block w-3 h-3"
                  style={{ background: "#1b7f4d" }}
                />
                Ручний (еталон)
              </span>
              <span className="flex items-center gap-1">
                <span
                  className="inline-block w-3 h-3"
                  style={{ background: "#0b6a8a" }}
                />
                Застосований із запуску
              </span>
            </div>
          </div>
        )}

        {view === "list" && (
          <div className="mt-4">
            {data.links.length === 0 ? (
              <EmptyState
                title="Зв’язків ще немає"
                description="Створіть зв’язок на графі чи в матриці або застосуйте запуск трасування."
              />
            ) : (
              <div className="overflow-auto max-h-[520px]">
                <table className={tableClass}>
                  <thead>
                    <tr>
                      <th>Вимога</th>
                      <th>Пов’язана вимога</th>
                      <th>Тип</th>
                      <th>Метод</th>
                      <th>Оцінка</th>
                      <th className="text-right">Дія</th>
                    </tr>
                  </thead>
                  <tbody>
                    {[...data.links]
                      .sort((a, b) =>
                        data
                          .label(a.source_id)
                          .localeCompare(data.label(b.source_id), "uk", {
                            numeric: true,
                          }),
                      )
                      .map((l) => (
                        <tr key={l._id}>
                          <td
                            title={data.byId.get(l.source_id)?.text}
                            className="font-medium"
                          >
                            {data.label(l.source_id)}
                          </td>
                          <td
                            title={data.byId.get(l.target_id)?.text}
                            className="font-medium"
                          >
                            {data.label(l.target_id)}
                          </td>
                          <td>
                            {l.is_manual ? (
                              <Badge variant="ok">Ручний</Badge>
                            ) : (
                              <Badge variant="outline">Застосований</Badge>
                            )}
                          </td>
                          <td>{methodLabel(l.method)}</td>
                          <td>{fmt(l.similarity_score)}</td>
                          <td className="text-right">
                            <Button
                              size="sm"
                              variant="ghost"
                              icon={<Trash2 size={14} />}
                              aria-label="Видалити зв’язок"
                              disabled={busy}
                              onClick={() => {
                                if (window.confirm("Видалити цей зв’язок?"))
                                  removeLink.mutate(l._id);
                              }}
                            />
                          </td>
                        </tr>
                      ))}
                  </tbody>
                </table>
              </div>
            )}
          </div>
        )}
      </Panel>
    </div>
  );
}
