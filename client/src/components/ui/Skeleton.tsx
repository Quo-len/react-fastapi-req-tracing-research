import type { HTMLAttributes } from "react";

export interface SkeletonProps extends HTMLAttributes<HTMLDivElement> {
  className?: string;
}

export function Skeleton({ className = "", ...props }: SkeletonProps) {
  return (
    <div
      className={`animate-pulse rounded-[6px] bg-[var(--line)]/50 ${className}`}
      {...props}
    />
  );
}

export function GraphSkeleton() {
  return (
    <div className="w-full h-[520px] rounded-[10px] border border-[var(--line)] bg-[var(--panel)] p-6 flex flex-col justify-between">
      <div className="flex justify-between items-center">
        <Skeleton className="h-6 w-48" />
        <Skeleton className="h-8 w-32" />
      </div>
      <div className="grid grid-cols-3 gap-6 my-auto">
        <Skeleton className="h-28 rounded-[8px]" />
        <Skeleton className="h-28 rounded-[8px]" />
        <Skeleton className="h-28 rounded-[8px]" />
      </div>
      <div className="flex justify-center gap-4">
        <Skeleton className="h-4 w-40" />
      </div>
    </div>
  );
}
