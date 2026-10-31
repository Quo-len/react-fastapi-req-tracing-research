import { useMemo, useRef, useState } from "react";
import { useMutation } from "@tanstack/react-query";
import { Pencil, Trash2, Upload } from "lucide-react";
import {
  parseStructured,
  projectsApi,
  type ProjectRequirement,
} from "../../api/projects";
import {
  Button,
  EmptyState,
  Input,
  Modal,
  Panel,
  Select,
  Textarea,
  useToast,
} from "../../components/ui";
import { tableClass } from "../shared/research";
import type { ProjectData } from "./useProjectData";

const presets = [
  { value: "dataset_m", label: "M – 60 вимог, 4 компоненти" },
  { value: "dataset_s", label: "S – 20 вимог, 1 компонент" },
  { value: "dataset_eng", label: "Eng – 50 англомовних вимог" },
  { value: "dataset_rent", label: "Rent – 20 вимог прокату" },
];

type Fields = {
  action: string;
  object: string;
  condition: string;
  role: string;
  raeAction: string;
  entity: string;
};

function fieldsOf(req: ProjectRequirement): Fields {
  const s = parseStructured(req.structured_data);
  return {
    action: s.aoc?.action || "",
    object: s.aoc?.object || "",
    condition: s.aoc?.condition || "",
    role: s.rae?.role || "",
    raeAction: s.rae?.action || "",
    entity: s.rae?.entity || "",
  };
}

export function RequirementsTab({
  projectId,
  data,
}: {
  projectId: string;
  data: ProjectData;
}) {
  const { showToast } = useToast();
  const fileInput = useRef<HTMLInputElement>(null);
  const [file, setFile] = useState<File | null>(null);
  const [preset, setPreset] = useState(presets[0].value);
  const [replace, setReplace] = useState(true);
  const [search, setSearch] = useState("");
  const [draft, setDraft] = useState({
    custom_id: "",
    component: "",
    text: "",
  });
  const [editing, setEditing] = useState<ProjectRequirement | null>(null);

  const onError = (error: Error) => showToast(error.message, "error");
  const upload = useMutation({
    mutationFn: (f: File) => projectsApi.upload(projectId, f),
    onSuccess: (r) => {
      showToast(`Імпортовано вимог: ${r.count}`, "success");
      setFile(null);
      if (fileInput.current) fileInput.current.value = "";
      void data.invalidate();
    },
    onError,
  });
  const loadPreset = useMutation({
    mutationFn: () => projectsApi.loadPreset(projectId, preset, replace),
    onSuccess: (r) => {
      showToast(
        `Завантажено вимог: ${r.count}, еталонних зв’язків: ${r.ground_truth_count}`,
        "success",
      );
      void data.invalidate();
    },
    onError,
  });
  const add = useMutation({
    mutationFn: () =>
      projectsApi.addRequirement(projectId, {
        custom_id: draft.custom_id.trim(),
        text: draft.text.trim(),
        component: draft.component.trim() || "Загальні",
      }),
    onSuccess: (r) => {
      showToast(
        `Вимогу ${r.custom_id} додано, поля AOC і RAE вилучено автоматично`,
        "success",
      );
      setDraft({ custom_id: "", component: draft.component, text: "" });
      void data.invalidate();
    },
    onError,
  });
  const remove = useMutation({
    mutationFn: (id: string) => projectsApi.deleteRequirement(projectId, id),
    onSuccess: () => {
      showToast("Вимогу видалено", "success");
      void data.invalidate();
    },
    onError,
  });
  const removeAll = useMutation({
    mutationFn: () => projectsApi.deleteAllRequirements(projectId),
    onSuccess: () => {
      showToast("Усі вимоги видалено", "success");
      void data.invalidate();
    },
    onError,
  });

  const components = useMemo(
    () => [...new Set(data.requirements.map((r) => r.component || "Загальні"))],
    [data.requirements],
  );
  const needle = search.trim().toLowerCase();
  const visible = data.requirements.filter(
    (r) =>
      !needle ||
      r.custom_id.toLowerCase().includes(needle) ||
      r.text.toLowerCase().includes(needle) ||
      (r.component || "").toLowerCase().includes(needle),
  );
  const duplicateId = data.requirements.some(
    (r) => r.custom_id === draft.custom_id.trim(),
  );

  return (
    <div className="space-y-4">
      <div className="grid gap-4 lg:grid-cols-2">
        <Panel title="Імпорт з файлу">
          <p className="text-sm text-[var(--muted)] mb-3">
            Текстовий файл (.txt, UTF-8 або CP1251): рядок-заголовок задає
            компонент, далі рядки «ID: текст вимоги». Також приймається JSON із
            полем requirements. Поля AOC і RAE вилучаються автоматично.
          </p>
          <div className="flex flex-wrap items-center gap-3">
            <input
              ref={fileInput}
              type="file"
              accept=".txt,.md,.json,text/plain,application/json"
              onChange={(e) => setFile(e.target.files?.[0] || null)}
              className="text-sm"
            />
            <Button
              icon={<Upload size={14} />}
              disabled={!file}
              isLoading={upload.isPending}
              onClick={() => file && upload.mutate(file)}
            >
              Завантажити
            </Button>
          </div>
        </Panel>
        <Panel title="Тестовий набір з еталоном">
          <p className="text-sm text-[var(--muted)] mb-3">
            Набір дослідження разом з еталонними зв’язками. Еталон потрібен для
            обчислення точності, повноти та F1 у запусках трасування.
          </p>
          <div className="grid gap-3 md:grid-cols-[1fr_auto] items-end">
            <Select
              label="Набір"
              value={preset}
              onChange={(e) => setPreset(e.target.value)}
            >
              {presets.map((p) => (
                <option key={p.value} value={p.value}>
                  {p.label}
                </option>
              ))}
            </Select>
            <Button
              variant="outline"
              isLoading={loadPreset.isPending}
              onClick={() => {
                if (
                  !replace ||
                  data.requirements.length === 0 ||
                  window.confirm(
                    "Замінити наявні вимоги та еталонні зв’язки проєкту?",
                  )
                )
                  loadPreset.mutate();
              }}
            >
              Завантажити набір
            </Button>
          </div>
          <label className="flex items-center gap-2 text-sm mt-3">
            <input
              type="checkbox"
              checked={replace}
              onChange={(e) => setReplace(e.target.checked)}
            />{" "}
            Замінити наявні вимоги
          </label>
          <p className="text-sm mt-2">
            Еталон проєкту:{" "}
            {data.groundTruth?.has_ground_truth
              ? `${data.groundTruth.count} зв’язків`
              : "відсутній – метрики якості не обчислюються"}
          </p>
        </Panel>
      </div>

      <Panel title="Додати вимогу">
        <form
          className="grid gap-3 md:grid-cols-[160px_200px_1fr_auto] items-end"
          onSubmit={(e) => {
            e.preventDefault();
            if (draft.custom_id.trim() && draft.text.trim() && !duplicateId)
              add.mutate();
          }}
        >
          <Input
            label="Ідентифікатор"
            value={draft.custom_id}
            onChange={(e) => setDraft({ ...draft, custom_id: e.target.value })}
            placeholder="REQ-001"
            required
            error={duplicateId ? "Такий ID уже є" : undefined}
          />
          <Input
            label="Компонент"
            list="project-components"
            value={draft.component}
            onChange={(e) => setDraft({ ...draft, component: e.target.value })}
            placeholder="Загальні"
          />
          <Textarea
            label="Текст вимоги"
            rows={1}
            value={draft.text}
            onChange={(e) => setDraft({ ...draft, text: e.target.value })}
            placeholder="Система повинна…"
            required
          />
          <Button
            type="submit"
            disabled={
              !draft.custom_id.trim() || !draft.text.trim() || duplicateId
            }
            isLoading={add.isPending}
          >
            Додати
          </Button>
          <datalist id="project-components">
            {components.map((c) => (
              <option key={c} value={c} />
            ))}
          </datalist>
        </form>
      </Panel>

      <Panel
        title={`Вимоги (${data.requirements.length})`}
        actions={
          data.requirements.length > 0 && (
            <Button
              size="sm"
              variant="ghost"
              icon={<Trash2 size={14} />}
              isLoading={removeAll.isPending}
              onClick={() => {
                if (window.confirm("Видалити всі вимоги проєкту?"))
                  removeAll.mutate();
              }}
            >
              Видалити всі
            </Button>
          )
        }
      >
        {data.requirements.length === 0 ? (
          <EmptyState
            title="Вимог ще немає"
            description="Завантажте файл, тестовий набір або додайте вимогу вручну."
          />
        ) : (
          <>
            <Input
              aria-label="Пошук вимог"
              placeholder="Пошук за ID, текстом або компонентом"
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              className="mb-3"
            />
            <div className="overflow-auto max-h-[560px]">
              <table className={tableClass}>
                <thead>
                  <tr>
                    <th>ID</th>
                    <th>Компонент</th>
                    <th>Текст</th>
                    <th>AOC: дія / об’єкт / умова</th>
                    <th>RAE: роль / дія / сутність</th>
                    <th>Версія</th>
                    <th className="text-right">Дії</th>
                  </tr>
                </thead>
                <tbody>
                  {visible.map((r) => {
                    const f = fieldsOf(r);
                    return (
                      <tr key={r._id}>
                        <td className="font-medium whitespace-nowrap">
                          {r.custom_id}
                        </td>
                        <td>{r.component || "Загальні"}</td>
                        <td className="min-w-[260px]">{r.text}</td>
                        <td className="text-[12px]">
                          {[f.action, f.object, f.condition]
                            .map((v) => v || "—")
                            .join(" / ")}
                        </td>
                        <td className="text-[12px]">
                          {[f.role, f.raeAction, f.entity]
                            .map((v) => v || "—")
                            .join(" / ")}
                        </td>
                        <td>{r.version || "1.0.0"}</td>
                        <td>
                          <div className="flex justify-end gap-1">
                            <Button
                              size="sm"
                              variant="ghost"
                              icon={<Pencil size={14} />}
                              aria-label={`Редагувати ${r.custom_id}`}
                              onClick={() => setEditing(r)}
                            />
                            <Button
                              size="sm"
                              variant="ghost"
                              icon={<Trash2 size={14} />}
                              aria-label={`Видалити ${r.custom_id}`}
                              disabled={remove.isPending}
                              onClick={() => {
                                if (
                                  window.confirm(
                                    `Видалити вимогу ${r.custom_id} та її зв’язки?`,
                                  )
                                )
                                  remove.mutate(r._id);
                              }}
                            />
                          </div>
                        </td>
                      </tr>
                    );
                  })}
                </tbody>
              </table>
            </div>
          </>
        )}
      </Panel>

      {editing && (
        <EditRequirementModal
          key={editing._id}
          projectId={projectId}
          requirement={editing}
          onClose={() => setEditing(null)}
          onSaved={() => {
            setEditing(null);
            void data.invalidate();
          }}
        />
      )}
    </div>
  );
}

function EditRequirementModal({
  projectId,
  requirement,
  onClose,
  onSaved,
}: {
  projectId: string;
  requirement: ProjectRequirement;
  onClose: () => void;
  onSaved: () => void;
}) {
  const { showToast } = useToast();
  const initial = fieldsOf(requirement);
  const [form, setForm] = useState({
    custom_id: requirement.custom_id,
    component: requirement.component || "Загальні",
    text: requirement.text,
  });
  const [fields, setFields] = useState<Fields>(initial);
  const fieldsChanged = (Object.keys(initial) as (keyof Fields)[]).some(
    (k) => initial[k] !== fields[k],
  );
  const textChanged = form.text.trim() !== requirement.text.trim();

  const save = useMutation({
    mutationFn: () => {
      const payload: Parameters<typeof projectsApi.updateRequirement>[2] = {
        custom_id: form.custom_id.trim(),
        component: form.component.trim() || "Загальні",
        text: form.text.trim(),
      };
      if (fieldsChanged) {
        const base = parseStructured(requirement.structured_data);
        payload.structured_data = JSON.stringify({
          ...base,
          aoc: {
            ...(base.aoc || {}),
            action: fields.action,
            object: fields.object,
            condition: fields.condition,
          },
          rae: {
            ...(base.rae || {}),
            role: fields.role,
            action: fields.raeAction,
            entity: fields.entity,
          },
          confirmed: true,
        });
      }
      return projectsApi.updateRequirement(projectId, requirement._id, payload);
    },
    onSuccess: (r) => {
      showToast(
        `Вимогу ${r.custom_id} збережено, версія ${r.version}`,
        "success",
      );
      onSaved();
    },
    onError: (error) => showToast(error.message, "error"),
  });

  const field = (key: keyof Fields, label: string) => (
    <Input
      label={label}
      value={fields[key]}
      onChange={(e) => setFields({ ...fields, [key]: e.target.value })}
    />
  );

  return (
    <Modal
      isOpen
      onClose={onClose}
      title={`Редагування ${requirement.custom_id}`}
      maxWidth="2xl"
      footer={
        <>
          <Button variant="outline" onClick={onClose}>
            Скасувати
          </Button>
          <Button
            isLoading={save.isPending}
            disabled={!form.custom_id.trim() || !form.text.trim()}
            onClick={() => save.mutate()}
          >
            Зберегти
          </Button>
        </>
      }
    >
      <div className="space-y-3">
        <div className="grid gap-3 md:grid-cols-2">
          <Input
            label="Ідентифікатор"
            value={form.custom_id}
            onChange={(e) => setForm({ ...form, custom_id: e.target.value })}
          />
          <Input
            label="Компонент"
            value={form.component}
            onChange={(e) => setForm({ ...form, component: e.target.value })}
          />
        </div>
        <Textarea
          label="Текст вимоги"
          rows={3}
          value={form.text}
          onChange={(e) => setForm({ ...form, text: e.target.value })}
        />
        <div className="grid gap-3 md:grid-cols-3">
          {field("action", "AOC: дія")}
          {field("object", "AOC: об’єкт")}
          {field("condition", "AOC: умова")}
        </div>
        <div className="grid gap-3 md:grid-cols-3">
          {field("role", "RAE: роль")}
          {field("raeAction", "RAE: дія")}
          {field("entity", "RAE: сутність")}
        </div>
        <p className="text-sm text-[var(--muted)]">
          {fieldsChanged
            ? "Структурні поля буде збережено в зміненому вигляді."
            : textChanged
              ? "Текст змінено: поля AOC і RAE буде вилучено повторно з нового тексту."
              : "Після зміни тексту або компонента попередні запуски трасування позначаються застарілими."}
        </p>
      </div>
    </Modal>
  );
}
