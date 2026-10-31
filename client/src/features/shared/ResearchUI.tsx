import type { JobResponse } from "../../api/client";
import {
  Badge,
  Button,
  EmptyState,
  Panel,
  Skeleton,
} from "../../components/ui";
import { fmt, type useJob } from "./researchState";

export function JobFeedback({
  task,
}: {
  task: Pick<ReturnType<typeof useJob>, "job" | "query" | "busy"> & {
    mutation: { error: Error | null };
  };
}) {
  return (
    <>
      <JobProgress job={task.job} />
      {task.query.isError && (
        <Failure
          message={task.query.error.message}
          retry={() => void task.query.refetch()}
        />
      )}
      {task.mutation.error && <p role="alert">{task.mutation.error.message}</p>}
      {task.busy && <Loading />}
    </>
  );
}

function JobProgress({ job }: { job: JobResponse | null | undefined }) {
  if (!job) return null;
  const progress = Math.min(100, Math.max(0, job.progress * 100));
  const labels: Record<string, string> = {
    pending: "У черзі",
    running: "Обчислення",
    completed: "Завершено",
    failed: "Помилка",
  };
  return (
    <Panel
      title={labels[job.status] || job.status}
      actions={
        <Badge variant={job.status === "failed" ? "bad" : "outline"}>
          {fmt(progress, 0)}%
        </Badge>
      }
    >
      <div
        role="status"
        aria-live="polite"
        className="text-[13px] text-[var(--muted)] mb-2"
      >
        {job.status === "failed" ? job.error : `Задача ${job.id}`}
      </div>
      <progress
        aria-label="Прогрес розрахунку"
        value={progress}
        max={100}
        className="w-full h-2 accent-[var(--accent)]"
      />
    </Panel>
  );
}

export function Loading() {
  return (
    <div role="status" aria-label="Завантаження" className="space-y-3">
      <Skeleton className="h-8 w-48" />
      <Skeleton className="h-48 w-full" />
    </div>
  );
}
export function Failure({
  message,
  retry,
}: {
  message: string;
  retry: () => void;
}) {
  return (
    <div role="alert">
      <EmptyState
        title="Не вдалося отримати дані"
        description={message}
        action={<Button onClick={retry}>Повторити</Button>}
      />
    </div>
  );
}
export function Metric({ label, value }: { label: string; value: string }) {
  return (
    <div className="rounded-lg border border-[var(--line)] bg-[var(--panel)] p-4">
      <p className="text-xs text-[var(--muted)]">{label}</p>
      <p className="mt-2 text-xl font-semibold tabular-nums">{value}</p>
    </div>
  );
}
