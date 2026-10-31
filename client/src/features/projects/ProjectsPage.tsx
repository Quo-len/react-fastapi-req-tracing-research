import { useState } from "react";
import { Link } from "react-router-dom";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { FolderOpen, Trash2 } from "lucide-react";
import { projectsApi } from "../../api/projects";
import {
  Button,
  EmptyState,
  Input,
  Panel,
  Textarea,
  useToast,
} from "../../components/ui";
import { Failure, Loading, tableClass } from "../shared/research";

export function ProjectsPage() {
  const client = useQueryClient();
  const { showToast } = useToast();
  const [name, setName] = useState("");
  const [description, setDescription] = useState("");
  const projects = useQuery({
    queryKey: ["projects"],
    queryFn: projectsApi.list,
  });

  const create = useMutation({
    mutationFn: () =>
      projectsApi.create({
        name: name.trim(),
        description: description.trim() || undefined,
      }),
    onSuccess: (project) => {
      setName("");
      setDescription("");
      showToast(`Проєкт «${project.name}» створено`, "success");
      void client.invalidateQueries({ queryKey: ["projects"] });
    },
    onError: (error) => showToast(error.message, "error"),
  });

  const remove = useMutation({
    mutationFn: (id: string) => projectsApi.remove(id),
    onSuccess: () => {
      showToast("Проєкт видалено", "success");
      void client.invalidateQueries({ queryKey: ["projects"] });
    },
    onError: (error) => showToast(error.message, "error"),
  });

  return (
    <div className="space-y-4">
      <header>
        <h1 className="text-xl font-semibold">Проєкти</h1>
        <p className="text-sm text-[var(--muted)]">
          Проєкт об’єднує власні вимоги аналітика: їх можна завантажити з файлу,
          структурувати, трасувати, підтвердити зв’язки та оцінити вплив змін.
        </p>
      </header>

      <Panel title="Новий проєкт">
        <form
          className="grid gap-3 md:grid-cols-[1fr_2fr_auto] items-end"
          onSubmit={(e) => {
            e.preventDefault();
            if (name.trim()) create.mutate();
          }}
        >
          <Input
            label="Назва"
            value={name}
            onChange={(e) => setName(e.target.value)}
            placeholder="Наприклад, Система бронювання"
            required
          />
          <Textarea
            label="Опис"
            value={description}
            onChange={(e) => setDescription(e.target.value)}
            rows={1}
          />
          <Button
            type="submit"
            disabled={!name.trim()}
            isLoading={create.isPending}
          >
            Створити
          </Button>
        </form>
      </Panel>

      <Panel title="Мої проєкти">
        {projects.isPending ? (
          <Loading />
        ) : projects.isError ? (
          <Failure
            message={projects.error.message}
            retry={() => void projects.refetch()}
          />
        ) : projects.data.length === 0 ? (
          <EmptyState
            title="Проєктів ще немає"
            description="Створіть проєкт, щоб завантажити вимоги."
          />
        ) : (
          <div className="overflow-auto">
            <table className={tableClass}>
              <thead>
                <tr>
                  <th>Назва</th>
                  <th>Опис</th>
                  <th>Створено</th>
                  <th className="text-right">Дії</th>
                </tr>
              </thead>
              <tbody>
                {projects.data.map((p) => (
                  <tr key={p._id}>
                    <td className="font-medium">
                      <Link
                        className="text-[var(--accent)] underline"
                        to={`/projects/${p._id}`}
                      >
                        {p.name}
                      </Link>
                    </td>
                    <td className="text-[var(--muted)]">
                      {p.description || "—"}
                    </td>
                    <td>{new Date(p.created_at).toLocaleString("uk-UA")}</td>
                    <td>
                      <div className="flex justify-end gap-2">
                        <Link to={`/projects/${p._id}`}>
                          <Button
                            size="sm"
                            variant="outline"
                            icon={<FolderOpen size={14} />}
                          >
                            Відкрити
                          </Button>
                        </Link>
                        <Button
                          size="sm"
                          variant="ghost"
                          icon={<Trash2 size={14} />}
                          disabled={remove.isPending}
                          onClick={() => {
                            if (
                              window.confirm(
                                `Видалити проєкт «${p.name}» разом із вимогами та запусками?`,
                              )
                            )
                              remove.mutate(p._id);
                          }}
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
        )}
      </Panel>
    </div>
  );
}
