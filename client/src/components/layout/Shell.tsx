import {
  useSearchParams,
  NavLink,
  Outlet,
  Navigate,
  useLocation,
} from "react-router-dom";
import { useQuery } from "@tanstack/react-query";
import {
  Database,
  FlaskConical,
  Sliders,
  Share2,
  GitPullRequest,
  Gauge,
  History,
  FolderKanban,
  CheckCircle2,
  AlertTriangle,
  XCircle,
} from "lucide-react";
import { apiClient } from "../../api/client";

export function Shell() {
  const [searchParams, setSearchParams] = useSearchParams();
  const location = useLocation();

  const dataset = searchParams.get("dataset") || "M";
  const mode = searchParams.get("mode") || "prepared";

  const { data: health, isError: isHealthError } = useQuery({
    queryKey: ["health"],
    queryFn: () => apiClient.getHealth(),
    refetchInterval: 12000,
  });

  const {
    data: datasets = [],
    isPending,
    isError,
    refetch,
  } = useQuery({
    queryKey: ["datasets"],
    queryFn: () => apiClient.getDatasets(),
  });

  const activeDatasetMeta = datasets.find((d) => d.id === dataset);
  if (
    datasets.length &&
    (!activeDatasetMeta || !activeDatasetMeta.modes.includes(mode))
  ) {
    const meta =
      activeDatasetMeta || datasets.find((d) => d.id === "M") || datasets[0];
    const normalized = new URLSearchParams(searchParams);
    normalized.set("dataset", meta.id);
    normalized.set("mode", meta.modes.includes(mode) ? mode : meta.modes[0]);
    return <Navigate to={`${location.pathname}?${normalized}`} replace />;
  }

  const handleDatasetChange = (newDs: string) => {
    const targetMeta = datasets.find((d) => d.id === newDs);
    let newMode = mode;
    if (targetMeta && !targetMeta.modes.includes(mode)) {
      newMode = targetMeta.modes[0];
    }
    const nextParams = new URLSearchParams(searchParams);
    ["target", "text", "component"].forEach((key) => nextParams.delete(key));
    nextParams.set("dataset", newDs);
    nextParams.set("mode", newMode);
    setSearchParams(nextParams);
  };

  const handleModeChange = (newMode: string) => {
    const nextParams = new URLSearchParams(searchParams);
    nextParams.set("mode", newMode);
    setSearchParams(nextParams);
  };

  const isProjects = location.pathname.startsWith("/projects");

  const navItems = [
    { to: "/projects", label: "Проєкти", icon: <FolderKanban size={16} /> },
    { to: "/data", label: "Набори", icon: <Database size={16} /> },
    { to: "/lab", label: "Трасування", icon: <FlaskConical size={16} /> },
    { to: "/sweep", label: "Параметри", icon: <Sliders size={16} /> },
    { to: "/transfer", label: "Перенесення", icon: <Share2 size={16} /> },
    { to: "/impact", label: "Зміни вимог", icon: <GitPullRequest size={16} /> },
    { to: "/benchmark", label: "Швидкодія", icon: <Gauge size={16} /> },
    { to: "/runs", label: "Журнал", icon: <History size={16} /> },
  ];

  const currentSearch = `?${new URLSearchParams({ dataset, mode })}`;

  return (
    <div className="min-h-screen bg-[var(--bg)] text-[var(--ink)] flex flex-col font-sans">
      <header className="sticky top-0 z-40 h-[56px] border-b border-[var(--line)] bg-[var(--panel)] px-4 sm:px-6 flex items-center justify-between gap-4">
        <div className="flex items-center gap-3">
          <div className="w-7 h-7 rounded-[6px] bg-[var(--accent)] text-white flex items-center justify-center font-bold text-sm select-none">
            T
          </div>
          <span className="text-[15px] font-semibold text-[var(--ink)] tracking-tight">
            Стенд трасування вимог
          </span>
        </div>

        <div
          className={`flex items-center gap-2.5 ${isProjects ? "invisible" : ""}`}
          aria-hidden={isProjects}
        >
          <div className="flex items-center gap-1.5">
            <label
              htmlFor="global-dataset-select"
              className="text-[12px] font-medium text-[var(--muted)] select-none"
            >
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

          <div className="flex items-center gap-1.5">
            <label
              htmlFor="global-mode-select"
              className="text-[12px] font-medium text-[var(--muted)] select-none"
            >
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
                disabled={
                  activeDatasetMeta
                    ? !activeDatasetMeta.modes.includes("prepared")
                    : false
                }
                title={
                  activeDatasetMeta &&
                  !activeDatasetMeta.modes.includes("prepared")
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
              {health ? "Модель ще не готова" : "Перевірка API…"}
            </span>
          )}
        </div>
      </header>

      <div className="flex flex-1">
        <aside className="w-52 border-r border-[var(--line)] bg-[var(--panel)] p-3 shrink-0 hidden md:block">
          <nav className="flex flex-col gap-1 sticky top-[68px]">
            {navItems.map((item) => (
              <NavLink
                key={item.to}
                to={
                  item.to === "/projects"
                    ? item.to
                    : `${item.to}${currentSearch}`
                }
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

        <main className="flex-1 p-6 max-w-[1280px] w-full min-w-0">
          {!isProjects && (
            <nav
              aria-label="Демонстрація"
              className="flex flex-wrap gap-4 mb-5 border-b border-[var(--line)] pb-3 text-sm"
            >
              <span className="font-semibold">Демонстрація:</span>
              {[
                ["/data", "1. Вимоги й AOC / RAE"],
                ["/lab", "2. Кандидатні зв’язки"],
                ["/impact", "3. Зміна та вплив"],
                ["/runs", "4. Підсумок і журнал"],
              ].map(([path, label]) => (
                <NavLink
                  key={path}
                  to={`${path}${currentSearch}`}
                  className={({ isActive }) =>
                    isActive
                      ? "text-[var(--accent)] font-semibold underline"
                      : "text-[var(--muted)] hover:underline"
                  }
                >
                  {label}
                </NavLink>
              ))}
            </nav>
          )}
          {isPending ? (
            <p role="status">Завантаження наборів…</p>
          ) : isError ? (
            <div role="alert">
              API недоступний.{" "}
              <button onClick={() => void refetch()} className="underline">
                Повторити
              </button>
            </div>
          ) : (
            <Outlet key={isProjects ? "projects" : `${dataset}:${mode}`} />
          )}
        </main>
      </div>
    </div>
  );
}
