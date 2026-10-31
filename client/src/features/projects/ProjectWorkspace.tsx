import { Link, useParams, useSearchParams } from "react-router-dom";
import { useQuery } from "@tanstack/react-query";
import { ArrowLeft } from "lucide-react";
import { projectsApi } from "../../api/projects";
import { Segmented } from "../../components/ui";
import { Failure, Loading, Metric } from "../shared/research";
import { RequirementsTab } from "./RequirementsTab";
import { TracingTab } from "./TracingTab";
import { LinksTab } from "./LinksTab";
import { ImpactTab } from "./ImpactTab";
import { useProjectData } from "./useProjectData";

const tabs = [
  { value: "requirements", label: "Вимоги" },
  { value: "tracing", label: "Трасування" },
  { value: "links", label: "Зв’язки проєкту" },
  { value: "impact", label: "Вплив змін" },
] as const;
type Tab = (typeof tabs)[number]["value"];

export function ProjectWorkspace() {
  const { projectId = "" } = useParams();
  const [params, setParams] = useSearchParams();
  const tab = (
    tabs.some((t) => t.value === params.get("tab"))
      ? params.get("tab")
      : "requirements"
  ) as Tab;
  const setTab = (value: Tab) => {
    const next = new URLSearchParams(params);
    next.set("tab", value);
    setParams(next, { replace: true });
  };

  const project = useQuery({
    queryKey: ["p", projectId, "meta"],
    queryFn: () => projectsApi.get(projectId),
    enabled: Boolean(projectId),
  });
  const data = useProjectData(projectId);

  if (project.isPending) return <Loading />;
  if (project.isError)
    return (
      <Failure
        message={project.error.message}
        retry={() => void project.refetch()}
      />
    );

  const manual = data.links.filter((l) => l.is_manual).length;
  const applied = data.links.length - manual;

  return (
    <div className="space-y-4">
      <Link
        to="/projects"
        className="inline-flex items-center gap-1 text-sm text-[var(--muted)] hover:text-[var(--ink)]"
      >
        <ArrowLeft size={14} /> Усі проєкти
      </Link>
      <header>
        <h1 className="text-xl font-semibold">{project.data.name}</h1>
        {project.data.description && (
          <p className="text-sm text-[var(--muted)]">
            {project.data.description}
          </p>
        )}
      </header>

      <div className="grid gap-3 grid-cols-2 md:grid-cols-4">
        <Metric label="Вимог" value={String(data.requirements.length)} />
        <Metric
          label="Компонентів"
          value={String(
            new Set(data.requirements.map((r) => r.component || "Загальні"))
              .size,
          )}
        />
        <Metric label="Ручних зв’язків (еталон)" value={String(manual)} />
        <Metric label="Застосованих зв’язків" value={String(applied)} />
      </div>

      <Segmented
        value={tab}
        onChange={setTab}
        options={tabs.map((t) => ({ value: t.value, label: t.label }))}
      />

      {data.isPending ? (
        <Loading />
      ) : data.error ? (
        <Failure message={data.error.message} retry={data.refetch} />
      ) : (
        <>
          {tab === "requirements" && (
            <RequirementsTab projectId={projectId} data={data} />
          )}
          {tab === "tracing" && (
            <TracingTab projectId={projectId} data={data} />
          )}
          {tab === "links" && <LinksTab projectId={projectId} data={data} />}
          {tab === "impact" && <ImpactTab projectId={projectId} data={data} />}
        </>
      )}
    </div>
  );
}
