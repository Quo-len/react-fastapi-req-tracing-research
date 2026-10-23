import { useSearchParams, NavLink, Outlet } from "react-router-dom";
import { useQuery } from "@tanstack/react-query";
import {
  Database,
  FlaskConical,
  Sliders,
  Share2,
  GitPullRequest,
  Gauge,
  History,
  CheckCircle2,
  AlertTriangle,
  XCircle,
} from "lucide-react";
import { apiClient } from "../../api/client";

export function Shell() {
  const [searchParams, setSearchParams] = useSearchParams();

  const dataset = searchParams.get("dataset") || "M";
  const mode = searchParams.get("mode") || "prepared";

  // 1. Live Health Check
  const { data: health, isError: isHealthError } = useQuery({
    queryKey: ["health"],
    queryFn: () => apiClient.getHealth(),
    refetchInterval: 12000,
  });

  // 2. Datasets Metadata
  const { data: datasets = [] } = useQuery({
    queryKey: ["datasets"],
    queryFn: () => apiClient.getDatasets(),
  });

  const activeDatasetMeta = datasets.find((d) => d.id === dataset);

  const handleDatasetChange = (newDs: string) => {
    const targetMeta = datasets.find((d) => d.id === newDs);
    let newMode = mode;
    if (targetMeta && !targetMeta.modes.includes(mode)) {
      newMode = targetMeta.modes[0];
    }
    const nextParams = new URLSearchParams(searchParams);
    nextParams.set("dataset", newDs);
    nextParams.set("mode", newMode);
    setSearchParams(nextParams);
  };

  const handleModeChange = (newMode: string) => {
    const nextParams = new URLSearchParams(searchParams);
    nextParams.set("mode", newMode);
    setSearchParams(nextParams);
  };

  const navItems = [
    { to: "/data", label: "Набори", icon: <Database size={16} /> },
    { to: "/lab", label: "Експеримент", icon: <FlaskConical size={16} /> },
    { to: "/sweep", label: "Параметри", icon: <Sliders size={16} /> },
    { to: "/transfer", label: "Перенесення", icon: <Share2 size={16} /> },
    { to: "/impact", label: "Зміни вимог", icon: <GitPullRequest size={16} /> },
    { to: "/benchmark", label: "Швидкодія", icon: <Gauge size={16} /> },
    { to: "/runs", label: "Журнал", icon: <History size={16} /> },
  ];

  const currentSearch = searchParams.toString() ? `?${searchParams.toString()}` : "";

  return (
    <div className="min-h-screen bg-[var(--bg)] text-[var(--ink)] flex flex-col font-sans">
      {/* Top Bar (Sticky 56px) */}
      <header className="sticky top-0 z-40 h-[56px] border-b border-[var(--line)] bg-[var(--panel)] px-4 sm:px-6 flex items-center justify-between gap-4">
        {/* Logo & Title */}
        <div className="flex items-center gap-3">
          <div className="w-7 h-7 rounded-[6px] bg-[var(--accent)] text-white flex items-center justify-center font-bold text-sm select-none">
            T
          </div>
          <span className="text-[15px] font-semibold text-[var(--ink)] tracking-tight">
            Стенд трасування вимог
          </span>
        </div>

        {/* Global Context Selectors: [Набір] [Режим] */}
        <div className="flex items-center gap-2.5">
          {/* Dataset Selector */}
          <div className="flex items-center gap-1.5">
            <label htmlFor="global-dataset-select" className="text-[12px] font-medium text-[var(--muted)] select-none">
              Набір:
            </label>
            <select
              id="global-dataset-select"
              value={dataset}
              onChange={(e) => handleDatasetChange(e.target.value)}
              className="h-8 text-[12px] font-semibold bg-[var(--bg)] border border-[var(--line)] rounded-[6px] px-2 text-[var(--ink)] cursor-pointer focus:outline-none focus:ring-1 focus:ring-[var(--accent)]"
            >
              {datasets.map((d) => (
                <option key={d.id} value={d.id}>
                  {d.id} ({d.n_requirements} вим.)
                </option>
              ))}
            </select>
          </div>

          {/* Mode Selector */}
          <div className="flex items-center gap-1.5">
            <label htmlFor="global-mode-select" className="text-[12px] font-medium text-[var(--muted)] select-none">
              Режим:
            </label>
            <select
              id="global-mode-select"
              value={mode}
              onChange={(e) => handleModeChange(e.target.value)}
              className="h-8 text-[12px] font-medium bg-[var(--bg)] border border-[var(--line)] rounded-[6px] px-2 text-[var(--ink)] cursor-pointer focus:outline-none focus:ring-1 focus:ring-[var(--accent)]"
            >
              <option
                value="prepared"
                disabled={activeDatasetMeta ? !activeDatasetMeta.modes.includes("prepared") : false}
                title={
                  activeDatasetMeta && !activeDatasetMeta.modes.includes("prepared")
                    ? "Недоступно для набору Eng"
                    : undefined
                }
              >
                Prepared (авторські)
              </option>
              <option value="auto">Auto (правиловий)</option>
            </select>
          </div>
        </div>

        {/* Live Model & API Health Indicator */}
        <div className="flex items-center gap-2 text-[12px] border-l border-[var(--line)] pl-4">
          {isHealthError ? (
            <span className="flex items-center gap-1.5 text-[var(--bad)] font-medium">
              <XCircle size={14} />
              API недоступний
            </span>
          ) : health?.model_loaded ? (
            <span className="flex items-center gap-1.5 text-[var(--ok)] font-medium">
              <CheckCircle2 size={14} />
              Модель готова
            </span>
          ) : (
            <span className="flex items-center gap-1.5 text-[var(--warn)] font-medium">
              <AlertTriangle size={14} className="animate-spin" />
              Модель завантажується
            </span>
          )}
        </div>
      </header>

      {/* Main Body with Sidebar + Content */}
      <div className="flex flex-1">
        {/* Left Navigation (≤7 items, 200px) */}
        <aside className="w-52 border-r border-[var(--line)] bg-[var(--panel)] p-3 shrink-0 hidden md:block">
          <nav className="flex flex-col gap-1 sticky top-[68px]">
            {navItems.map((item) => (
              <NavLink
                key={item.to}
                to={`${item.to}${currentSearch}`}
                className={({ isActive }) =>
                  `flex items-center gap-2.5 px-3 py-2 rounded-[6px] text-[13px] font-medium transition-colors select-none ${
                    isActive
                      ? "bg-[var(--accent-soft)] text-[var(--accent)] font-semibold"
                      : "text-[var(--muted)] hover:text-[var(--ink)] hover:bg-[var(--line)]/25"
                  }`
                }
              >
                {item.icon}
                {item.label}
              </NavLink>
            ))}
          </nav>
        </aside>

        {/* Main Workspace Area (Max 1280px) */}
        <main className="flex-1 p-6 max-w-[1280px] w-full min-w-0">
          <Outlet />
        </main>
      </div>
    </div>
  );
}
