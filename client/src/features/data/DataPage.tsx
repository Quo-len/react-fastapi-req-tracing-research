import { useState, useMemo } from "react";
import { useSearchParams } from "react-router-dom";
import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import {
  Search,
  Edit2,
  X,
  AlertCircle,
} from "lucide-react";
import {
  apiClient,
  type DatasetMetaOut,
  type RequirementDetailOut,
  type RequirementPatchIn,
} from "../../api/client";
import {
  Panel,
  Button,
  Input,
  Segmented,
  Skeleton,
  Modal,
  Textarea,
  useToast,
} from "../../components/ui";

export function DataPage() {
  const [searchParams, setSearchParams] = useSearchParams();
  const queryClient = useQueryClient();
  const { showToast } = useToast();

  const currentDatasetId = searchParams.get("dataset") || "M";
  const currentMode = searchParams.get("mode") || "prepared";

  const [searchQuery, setSearchQuery] = useState("");
  const [selectedComponent, setSelectedComponent] = useState<string>("all");
  const [editingReq, setEditingReq] = useState<RequirementDetailOut | null>(null);

  // Edit form state
  const [editText, setEditText] = useState("");
  const [editComponent, setEditComponent] = useState("");
  const [editAocAction, setEditAocAction] = useState("");
  const [editAocObject, setEditAocObject] = useState("");
  const [editAocCondition, setEditAocCondition] = useState("");
  const [editRaeRole, setEditRaeRole] = useState("");
  const [editRaeAction, setEditRaeAction] = useState("");
  const [editRaeEntity, setEditRaeEntity] = useState("");

  // 1. Fetch Datasets
  const {
    data: datasets = [],
    isLoading: isDatasetsLoading,
    isError: isDatasetsError,
  } = useQuery({
    queryKey: ["datasets"],
    queryFn: () => apiClient.getDatasets(),
  });

  // Effective mode ensuring valid mode for selected dataset
  const activeDatasetMeta = datasets.find((d) => d.id === currentDatasetId);
  const effectiveMode =
    activeDatasetMeta && !activeDatasetMeta.modes.includes(currentMode)
      ? activeDatasetMeta.modes[0]
      : currentMode;

  // 2. Fetch Requirements for active dataset & mode
  const {
    data: requirements = [],
    isLoading: isReqsLoading,
    isError: isReqsError,
    error: reqsError,
  } = useQuery({
    queryKey: ["requirements", currentDatasetId, effectiveMode],
    queryFn: () => apiClient.getDatasetRequirements(currentDatasetId, effectiveMode),
    enabled: Boolean(currentDatasetId),
  });

  // 3. Mutation for patching requirement
  const patchMutation = useMutation({
    mutationFn: async (vars: {
      datasetId: string;
      reqId: string;
      patch: RequirementPatchIn;
      mode: string;
    }) => {
      return apiClient.patchRequirement(vars.datasetId, vars.reqId, vars.patch, vars.mode);
    },
    onSuccess: (updated) => {
      showToast(`Вимогу ${updated.id} успішно збережено. Кеш матриць інвалідовано.`, "success");
      queryClient.invalidateQueries({
        queryKey: ["requirements", currentDatasetId, effectiveMode],
      });
      queryClient.invalidateQueries({ queryKey: ["lab-run"] });
      setEditingReq(null);
    },
    onError: (err: any) => {
      showToast(err.message || "Не вдалося оновити вимогу.", "error");
    },
  });

  const handleSelectDataset = (id: string) => {
    const targetMeta = datasets.find((d) => d.id === id);
    let nextMode = currentMode;
    if (targetMeta && !targetMeta.modes.includes(nextMode)) {
      nextMode = targetMeta.modes[0];
    }
    const nextParams = new URLSearchParams(searchParams);
    nextParams.set("dataset", id);
    nextParams.set("mode", nextMode);
    setSearchParams(nextParams);
    setSelectedComponent("all");
  };

  const handleModeChange = (newMode: string) => {
    const nextParams = new URLSearchParams(searchParams);
    nextParams.set("mode", newMode);
    setSearchParams(nextParams);
  };

  const openEditModal = (req: RequirementDetailOut) => {
    setEditingReq(req);
    setEditText(req.text);
    setEditComponent(req.component);
    const aoc = (req.aoc as any) || {};
    setEditAocAction(aoc.action || "");
    setEditAocObject(aoc.object || "");
    setEditAocCondition(aoc.condition || "");
    const rae = (req.rae as any) || {};
    setEditRaeRole(rae.role || "");
    setEditRaeAction(rae.action || "");
    setEditRaeEntity(rae.entity || "");
  };

  const handleSaveEdit = () => {
    if (!editingReq) return;
    const patch: RequirementPatchIn = {
      text: editText,
      component: editComponent,
      aoc: {
        action: editAocAction,
        object: editAocObject,
        condition: editAocCondition,
      },
      rae: {
        role: editRaeRole,
        action: editRaeAction,
        entity: editRaeEntity,
      },
    };
    patchMutation.mutate({
      datasetId: currentDatasetId,
      reqId: editingReq.id,
      patch,
      mode: effectiveMode,
    });
  };

  // Distinct components
  const componentsList = useMemo(() => {
    const set = new Set<string>();
    requirements.forEach((r) => {
      if (r.component) set.add(r.component);
    });
    return Array.from(set).sort();
  }, [requirements]);

  // Filtered requirements
  const filteredRequirements = useMemo(() => {
    return requirements.filter((r) => {
      if (selectedComponent !== "all" && r.component !== selectedComponent) {
        return false;
      }
      if (!searchQuery.trim()) return true;
      const q = searchQuery.toLowerCase();
      const aoc = (r.aoc as any) || {};
      const rae = (r.rae as any) || {};
      return (
        r.id.toLowerCase().includes(q) ||
        r.text.toLowerCase().includes(q) ||
        r.component.toLowerCase().includes(q) ||
        String(aoc.action || "").toLowerCase().includes(q) ||
        String(aoc.object || "").toLowerCase().includes(q) ||
        String(rae.role || "").toLowerCase().includes(q) ||
        String(rae.entity || "").toLowerCase().includes(q)
      );
    });
  }, [requirements, selectedComponent, searchQuery]);

  return (
    <div className="space-y-6">
      {/* Page Title & Context */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3 border-b border-[var(--line)] pb-4">
        <div>
          <h1 className="text-[20px] font-semibold text-[var(--ink)] tracking-tight">
            Тестові масиви вимог
          </h1>
          <p className="text-[13px] text-[var(--muted)] mt-0.5">
            Характеристики наборів даних Розділу 4, огляд атомарних вимог та їх структурованих ознак (AOC / RAE).
          </p>
        </div>
      </div>

      {/* 1. Datasets Grid (5 Datasets from Part 4 / Table 4.1) */}
      <div>
        <div className="text-[12px] font-semibold text-[var(--muted)] uppercase tracking-wider mb-2.5">
          Досліджувані масиви вимог
        </div>

        {isDatasetsLoading ? (
          <div className="grid grid-cols-1 md:grid-cols-3 lg:grid-cols-5 gap-3">
            {[1, 2, 3, 4, 5].map((i) => (
              <Skeleton key={i} className="h-32 w-full rounded-[10px]" />
            ))}
          </div>
        ) : isDatasetsError ? (
          <div className="p-4 bg-red-50 border border-red-200 text-red-700 text-[13px] rounded-[8px]">
            Не вдалося завантажити метадані наборів даних.
          </div>
        ) : (
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-5 gap-3">
            {datasets.map((d: DatasetMetaOut) => {
              const isActive = d.id === currentDatasetId;
              return (
                <div
                  key={d.id}
                  onClick={() => handleSelectDataset(d.id)}
                  className={`p-3.5 rounded-[10px] border transition-all cursor-pointer select-none flex flex-col justify-between ${
                    isActive
                      ? "bg-[var(--panel)] border-[var(--accent)] ring-2 ring-[var(--accent-soft)] shadow-sm"
                      : "bg-[var(--panel)] border-[var(--line)] hover:border-[var(--muted)] hover:shadow-sm"
                  }`}
                >
                  <div>
                    <div className="flex items-center justify-between gap-2 mb-1.5">
                      <span className="font-mono text-[12px] font-bold px-2 py-0.5 rounded-[4px] bg-[var(--bg)] text-[var(--accent)] border border-[var(--line)]">
                        {d.id}
                      </span>
                      {d.is_benchmark_only && (
                        <span className="text-[10px] font-medium text-amber-700 bg-amber-50 px-1.5 py-0.5 rounded border border-amber-200">
                          Стрес-тест
                        </span>
                      )}
                    </div>
                    <h3 className="text-[13px] font-semibold text-[var(--ink)] leading-snug line-clamp-1">
                      {d.name.replace(`Dataset-${d.id}`, "").replace("()", "").trim() || d.name}
                    </h3>
                    <p className="text-[11px] text-[var(--muted)] mt-1 line-clamp-2 leading-relaxed">
                      {d.description}
                    </p>
                  </div>

                  <div className="mt-3 pt-2.5 border-t border-[var(--line)] space-y-1.5">
                    <div className="grid grid-cols-2 gap-1 text-[11px] font-mono text-[var(--ink)]">
                      <div>
                        <span className="text-[var(--muted)]">Вимог: </span>
                        <strong>{d.n_requirements}</strong>
                      </div>
                      <div>
                        <span className="text-[var(--muted)]">Модулів: </span>
                        <strong>{d.n_components}</strong>
                      </div>
                      <div>
                        <span className="text-[var(--muted)]">Пар: </span>
                        <strong>{d.n_pairs.toLocaleString()}</strong>
                      </div>
                      <div>
                        <span className="text-[var(--muted)]">Еталон: </span>
                        <strong>{d.n_ground_truth}</strong>
                      </div>
                    </div>

                    <div className="flex items-center gap-1 pt-1">
                      {d.modes.map((m) => (
                        <span
                          key={m}
                          className={`text-[9px] uppercase font-mono px-1.5 py-0.2 rounded border ${
                            m === "prepared"
                              ? "bg-emerald-50 text-emerald-700 border-emerald-200"
                              : "bg-slate-100 text-slate-700 border-slate-300"
                          }`}
                        >
                          {m}
                        </span>
                      ))}
                    </div>
                  </div>
                </div>
              );
            })}
          </div>
        )}
      </div>

      {/* 2. Active Dataset Requirements Controls */}
      <Panel
        title={
          <div className="flex items-center gap-2">
            <span>
              Специфікація вимог: <strong>Dataset-{currentDatasetId}</strong>
            </span>
            <span className="text-[12px] font-normal text-[var(--muted)]">
              ({requirements.length} вимог, {effectiveMode} режим)
            </span>
          </div>
        }
        actions={
          <div className="flex items-center gap-3">
            {/* Mode Switcher */}
            <div className="flex items-center gap-1.5">
              <span className="text-[12px] text-[var(--muted)] font-medium">Режим полів:</span>
              <Segmented
                size="sm"
                value={effectiveMode}
                onChange={handleModeChange}
                options={[
                  {
                    value: "prepared",
                    label: "prepared",
                    disabled: activeDatasetMeta?.modes && !activeDatasetMeta.modes.includes("prepared"),
                  },
                  { value: "auto", label: "auto" },
                ]}
              />
            </div>
          </div>
        }
      >
        {/* Search & Component Filters */}
        <div className="p-3 bg-[var(--bg)] border-b border-[var(--line)] flex flex-col md:flex-row items-center justify-between gap-3">
          {/* Search Input */}
          <div className="relative w-full md:w-80">
            <Search
              size={14}
              className="absolute left-2.5 top-1/2 -translate-y-1/2 text-[var(--muted)]"
            />
            <input
              type="text"
              placeholder="Фільтр за ID, текстом чи сутністю..."
              value={searchQuery}
              onChange={(e) => setSearchQuery(e.target.value)}
              className="w-full h-8 pl-8 pr-3 text-[12px] bg-[var(--panel)] border border-[var(--line)] rounded-[6px] text-[var(--ink)] focus:outline-none focus:ring-1 focus:ring-[var(--accent)]"
            />
            {searchQuery && (
              <button
                onClick={() => setSearchQuery("")}
                className="absolute right-2 top-1/2 -translate-y-1/2 text-[var(--muted)] hover:text-[var(--ink)]"
              >
                <X size={13} />
              </button>
            )}
          </div>

          {/* Component Pills */}
          <div className="flex items-center gap-1.5 overflow-x-auto max-w-full pb-1 md:pb-0">
            <button
              onClick={() => setSelectedComponent("all")}
              className={`px-2.5 py-1 rounded-[6px] text-[11px] font-medium transition-colors whitespace-nowrap ${
                selectedComponent === "all"
                  ? "bg-[var(--accent)] text-white"
                  : "bg-[var(--panel)] border border-[var(--line)] text-[var(--muted)] hover:text-[var(--ink)]"
              }`}
            >
              Всі модулі ({requirements.length})
            </button>
            {componentsList.map((comp) => {
              const count = requirements.filter((r) => r.component === comp).length;
              const isSelected = selectedComponent === comp;
              return (
                <button
                  key={comp}
                  onClick={() => setSelectedComponent(comp)}
                  className={`px-2.5 py-1 rounded-[6px] text-[11px] font-medium transition-colors whitespace-nowrap ${
                    isSelected
                      ? "bg-[var(--accent)] text-white"
                      : "bg-[var(--panel)] border border-[var(--line)] text-[var(--muted)] hover:text-[var(--ink)]"
                  }`}
                >
                  {comp} ({count})
                </button>
              );
            })}
          </div>
        </div>

        {/* Requirements Table */}
        <div className="overflow-x-auto max-h-[620px]">
          {isReqsLoading ? (
            <div className="p-8 space-y-3">
              {[1, 2, 3, 4, 5, 6].map((i) => (
                <Skeleton key={i} className="h-12 w-full rounded-[6px]" />
              ))}
            </div>
          ) : isReqsError ? (
            <div className="p-8 text-center text-red-600 text-[13px]">
              <AlertCircle size={20} className="mx-auto mb-2" />
              Не вдалося завантажити вимоги набору: {(reqsError as any)?.message || "Помилка сервера"}
            </div>
          ) : filteredRequirements.length === 0 ? (
            <div className="p-12 text-center text-[var(--muted)] text-[13px]">
              Не знайдено вимог за заданими критеріями фільтрації.
            </div>
          ) : (
            <table className="w-full border-collapse text-left text-[12px]">
              <thead className="sticky top-0 bg-[var(--bg)] border-b border-[var(--line)] text-[var(--muted)] text-[11px] font-semibold uppercase tracking-wider z-10 select-none">
                <tr>
                  <th className="py-2.5 px-3 w-28 font-mono">ID</th>
                  <th className="py-2.5 px-3 w-40">Компонент</th>
                  <th className="py-2.5 px-3 min-w-[280px]">Текст вимоги</th>
                  <th className="py-2.5 px-3 min-w-[200px]">AOC (Дія / Об’єкт / Умова)</th>
                  <th className="py-2.5 px-3 min-w-[180px]">RAE (Роль / Дія / Сутність)</th>
                  <th className="py-2.5 px-3 w-24 text-center">Режим</th>
                  <th className="py-2.5 px-3 w-16 text-right">Дія</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-[var(--line)]">
                {filteredRequirements.map((req) => {
                  const aoc = (req.aoc as any) || {};
                  const rae = (req.rae as any) || {};

                  return (
                    <tr
                      key={req.id}
                      className="hover:bg-[var(--bg)]/50 transition-colors group"
                    >
                      {/* ID */}
                      <td className="py-2.5 px-3 font-mono font-bold text-[var(--accent)] align-top whitespace-nowrap">
                        {req.id}
                      </td>

                      {/* Component */}
                      <td className="py-2.5 px-3 align-top">
                        <span className="inline-block text-[11px] font-medium text-[var(--ink)] bg-[var(--bg)] border border-[var(--line)] px-2 py-0.5 rounded-[4px]">
                          {req.component}
                        </span>
                      </td>

                      {/* Text */}
                      <td className="py-2.5 px-3 text-[var(--ink)] leading-relaxed align-top">
                        {req.text}
                      </td>

                      {/* AOC */}
                      <td className="py-2.5 px-3 align-top font-mono text-[11px] space-y-0.5">
                        <div className="text-slate-800">
                          <span className="text-[var(--muted)] text-[10px] uppercase font-sans font-semibold">act: </span>
                          <span className="font-semibold">{aoc.action || "—"}</span>
                        </div>
                        <div className="text-slate-700">
                          <span className="text-[var(--muted)] text-[10px] uppercase font-sans font-semibold">obj: </span>
                          <span>{aoc.object || "—"}</span>
                        </div>
                        {aoc.condition && (
                          <div className="text-amber-800">
                            <span className="text-[var(--muted)] text-[10px] uppercase font-sans font-semibold">cnd: </span>
                            <span className="italic">{aoc.condition}</span>
                          </div>
                        )}
                      </td>

                      {/* RAE */}
                      <td className="py-2.5 px-3 align-top font-mono text-[11px] space-y-0.5">
                        <div className="text-purple-900">
                          <span className="text-[var(--muted)] text-[10px] uppercase font-sans font-semibold">role: </span>
                          <span className="font-semibold">{rae.role || "—"}</span>
                        </div>
                        <div className="text-purple-800">
                          <span className="text-[var(--muted)] text-[10px] uppercase font-sans font-semibold">act: </span>
                          <span>{rae.action || "—"}</span>
                        </div>
                        <div className="text-purple-700">
                          <span className="text-[var(--muted)] text-[10px] uppercase font-sans font-semibold">ent: </span>
                          <span>{rae.entity || "—"}</span>
                        </div>
                      </td>

                      {/* Mode Badge */}
                      <td className="py-2.5 px-3 text-center align-top whitespace-nowrap">
                        {effectiveMode === "prepared" ? (
                          <span className="inline-flex items-center text-[10px] font-mono font-medium text-emerald-800 bg-emerald-50 border border-emerald-200 px-2 py-0.5 rounded-[4px]">
                            prepared
                          </span>
                        ) : (
                          <span className="inline-flex items-center text-[10px] font-mono font-medium text-slate-700 bg-slate-100 border border-slate-300 px-2 py-0.5 rounded-[4px]">
                            auto
                          </span>
                        )}
                      </td>

                      {/* Actions */}
                      <td className="py-2.5 px-3 text-right align-top whitespace-nowrap">
                        <button
                          onClick={() => openEditModal(req)}
                          title="Редагувати поля вимоги"
                          className="p-1 rounded-[4px] text-[var(--muted)] hover:text-[var(--accent)] hover:bg-[var(--line)]/40 transition-colors"
                        >
                          <Edit2 size={14} />
                        </button>
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          )}
        </div>
      </Panel>

      {/* 3. Requirement Edit Modal */}
      {editingReq && (
        <Modal
          isOpen={true}
          onClose={() => setEditingReq(null)}
          title={`Редагування вимоги: ${editingReq.id}`}
          maxWidth="xl"
          footer={
            <div className="flex items-center justify-end gap-2">
              <Button
                variant="outline"
                size="sm"
                onClick={() => setEditingReq(null)}
                disabled={patchMutation.isPending}
              >
                Скасувати
              </Button>
              <Button
                size="sm"
                onClick={handleSaveEdit}
                disabled={patchMutation.isPending}
              >
                {patchMutation.isPending ? "Збереження..." : "Зберегти зміни"}
              </Button>
            </div>
          }
        >
          <div className="space-y-4 text-[13px]">
            <div>
              <label className="block text-[12px] font-medium text-[var(--muted)] mb-1">
                Архітектурний компонент / модуль
              </label>
              <Input
                value={editComponent}
                onChange={(e) => setEditComponent(e.target.value)}
                placeholder="Наприклад: Автентифікація та доступ"
              />
            </div>

            <div>
              <label className="block text-[12px] font-medium text-[var(--muted)] mb-1">
                Текст вимоги
              </label>
              <Textarea
                rows={3}
                value={editText}
                onChange={(e) => setEditText(e.target.value)}
                placeholder="Повне формулювання специфікації..."
              />
            </div>

            {/* AOC Fields */}
            <div className="p-3 bg-slate-50 border border-slate-200 rounded-[8px] space-y-3">
              <div className="text-[11px] font-bold uppercase tracking-wider text-slate-700">
                AOC-структура (Дія, Об'єкт, Guard-умова)
              </div>
              <div className="grid grid-cols-1 sm:grid-cols-3 gap-2">
                <div>
                  <label className="block text-[11px] font-medium text-slate-600 mb-0.5">
                    Дія (Action)
                  </label>
                  <Input
                    value={editAocAction}
                    onChange={(e) => setEditAocAction(e.target.value)}
                    placeholder="перевіряти"
                  />
                </div>
                <div>
                  <label className="block text-[11px] font-medium text-slate-600 mb-0.5">
                    Об'єкт (Object)
                  </label>
                  <Input
                    value={editAocObject}
                    onChange={(e) => setEditAocObject(e.target.value)}
                    placeholder="облікові дані"
                  />
                </div>
                <div>
                  <label className="block text-[11px] font-medium text-slate-600 mb-0.5">
                    Умова (Condition)
                  </label>
                  <Input
                    value={editAocCondition}
                    onChange={(e) => setEditAocCondition(e.target.value)}
                    placeholder="при вході"
                  />
                </div>
              </div>
            </div>

            {/* RAE Fields */}
            <div className="p-3 bg-purple-50 border border-purple-200 rounded-[8px] space-y-3">
              <div className="text-[11px] font-bold uppercase tracking-wider text-purple-900">
                RAE-структура (Роль, Дія, Сутність)
              </div>
              <div className="grid grid-cols-1 sm:grid-cols-3 gap-2">
                <div>
                  <label className="block text-[11px] font-medium text-purple-800 mb-0.5">
                    Роль (Role)
                  </label>
                  <Input
                    value={editRaeRole}
                    onChange={(e) => setEditRaeRole(e.target.value)}
                    placeholder="користувач"
                  />
                </div>
                <div>
                  <label className="block text-[11px] font-medium text-purple-800 mb-0.5">
                    Дія (Action)
                  </label>
                  <Input
                    value={editRaeAction}
                    onChange={(e) => setEditRaeAction(e.target.value)}
                    placeholder="входить"
                  />
                </div>
                <div>
                  <label className="block text-[11px] font-medium text-purple-800 mb-0.5">
                    Сутність (Entity)
                  </label>
                  <Input
                    value={editRaeEntity}
                    onChange={(e) => setEditRaeEntity(e.target.value)}
                    placeholder="система"
                  />
                </div>
              </div>
            </div>
          </div>
        </Modal>
      )}
    </div>
  );
}
