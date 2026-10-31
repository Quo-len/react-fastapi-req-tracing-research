import { BrowserRouter, Routes, Route, Navigate } from "react-router-dom";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { Shell } from "./components/layout/Shell";
import { LabPage } from "./features/lab/LabPage";
import { DataPage } from "./features/data/DataPage";
import { ToastProvider } from "./components/ui";

import { SweepPage } from "./features/sweep/SweepPage";
import { TransferPage } from "./features/transfer/TransferPage";
import { ImpactPage } from "./features/impact/ImpactPage";
import { BenchmarkPage } from "./features/benchmark/BenchmarkPage";
import { RunsPage } from "./features/runs/RunsPage";
import { ProjectsPage } from "./features/projects/ProjectsPage";
import { ProjectWorkspace } from "./features/projects/ProjectWorkspace";
const queryClient = new QueryClient({
  defaultOptions: {
    queries: {
      staleTime: 1000 * 60 * 5,
      refetchOnWindowFocus: false,
    },
  },
});

function App() {
  return (
    <QueryClientProvider client={queryClient}>
      <ToastProvider>
        <BrowserRouter>
          <Routes>
            <Route path="/" element={<Shell />}>
              <Route index element={<Navigate to="/lab" replace />} />
              <Route path="lab" element={<LabPage />} />
              <Route path="data" element={<DataPage />} />
              <Route path="sweep" element={<SweepPage />} />
              <Route path="transfer" element={<TransferPage />} />
              <Route path="impact" element={<ImpactPage />} />
              <Route path="benchmark" element={<BenchmarkPage />} />
              <Route path="runs" element={<RunsPage />} />
              <Route path="projects" element={<ProjectsPage />} />
              <Route
                path="projects/:projectId"
                element={<ProjectWorkspace />}
              />
              <Route path="*" element={<Navigate to="/lab" replace />} />
            </Route>
          </Routes>
        </BrowserRouter>
      </ToastProvider>
    </QueryClientProvider>
  );
}

export default App;
