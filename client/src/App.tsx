import { lazy, Suspense } from "react";
import { BrowserRouter, Routes, Route, Navigate, Link } from "react-router-dom";
import Projects from "./pages/Projects";
import ProjectDetails from "./pages/ProjectDetails";
import { Folders, GitPullRequestIcon } from "lucide-react";

const Defense = lazy(() => import("./pages/Defense"));

function App() {
  return (
    <BrowserRouter>
      <div className="min-h-screen bg-gray-50 flex flex-col">
        <nav className="bg-white border-b border-gray-200 shadow-sm px-4 py-3 flex flex-wrap gap-3 justify-between items-center sticky top-0 z-50">
          <div className="flex items-center gap-8">
            <Link to="/projects" className="flex items-center gap-2 group">
              <div className="bg-blue-600 p-1.5 rounded-lg text-white group-hover:bg-blue-700 transition">
                <GitPullRequestIcon size={20} fill="currentColor" />
              </div>
              <h1 className="text-xl font-black text-gray-900 tracking-tight group-hover:text-blue-600 transition">
                Traceability<span className="text-blue-600">Tool</span>
              </h1>
            </Link>
            <Link to="/projects" className="flex items-center gap-2 px-3 py-2 rounded-md text-sm font-bold text-gray-600 hover:bg-gray-100 hover:text-blue-600 transition">
              <Folders size={18} /> Проєкти
            </Link>
          </div>
          <Link to="/defense" className="px-3 py-2 text-sm font-bold text-blue-700 rounded-lg bg-blue-50 hover:bg-blue-100">Демонстрація захисту</Link>
        </nav>
        <main className="container mx-auto px-4 py-8 flex-1">
          <Routes>
            <Route path="/defense" element={<Suspense fallback={<p role="status">Завантаження демонстрації…</p>}><Defense /></Suspense>} />
            <Route path="/projects" element={<Projects />} />
            <Route path="/projects/:id" element={<ProjectDetails />} />
            <Route path="*" element={<Navigate to="/projects" replace />} />
          </Routes>
        </main>
        <footer className="bg-white border-t border-gray-200 py-6 text-center text-gray-400 text-xs font-medium">
          © 2026 Requirements Traceability Tool. All rights reserved.
        </footer>
      </div>
    </BrowserRouter>
  );
}

export default App;
