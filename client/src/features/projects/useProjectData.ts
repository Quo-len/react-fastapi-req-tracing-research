import { useCallback, useMemo } from "react";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { projectsApi, type ProjectLink, type ProjectRequirement } from "../../api/projects";

/** Requirements, project links and ground-truth status of one project, kept in sync. */
export function useProjectData(projectId: string) {
  const client = useQueryClient();
  const enabled = Boolean(projectId);
  const requirements = useQuery({ queryKey: ["p", projectId, "reqs"], queryFn: () => projectsApi.requirements(projectId), enabled });
  const links = useQuery({ queryKey: ["p", projectId, "links"], queryFn: () => projectsApi.links(projectId), enabled });
  const groundTruth = useQuery({ queryKey: ["p", projectId, "gt"], queryFn: () => projectsApi.groundTruth(projectId), enabled });

  const reqs = useMemo<ProjectRequirement[]>(
    () => [...(requirements.data || [])].sort((a, b) => a.custom_id.localeCompare(b.custom_id, "uk", { numeric: true })),
    [requirements.data],
  );
  const byId = useMemo(() => new Map(reqs.map(r => [r._id, r])), [reqs]);
  // Project view = links outside any tracing run (manual reference links and applied ones).
  const projectLinks = useMemo<ProjectLink[]>(() => (links.data || []).filter(l => !l.tracing_run_id), [links.data]);

  const invalidate = useCallback(() => client.invalidateQueries({ queryKey: ["p", projectId] }), [client, projectId]);
  const refetch = useCallback(() => { void requirements.refetch(); void links.refetch(); void groundTruth.refetch(); }, [requirements, links, groundTruth]);

  return {
    requirements: reqs,
    byId,
    links: projectLinks,
    groundTruth: groundTruth.data,
    isPending: requirements.isPending || links.isPending,
    error: requirements.error || links.error,
    invalidate,
    refetch,
    label: (id: string) => byId.get(id)?.custom_id || id.slice(0, 8),
  };
}

export type ProjectData = ReturnType<typeof useProjectData>;
