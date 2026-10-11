import React, { lazy, Suspense, useState } from "react";
import { BrowserRouter, Routes, Route, Navigate, Link } from "react-router-dom";
import Login from "./pages/Login";
import Register from "./pages/Register";
import Projects from "./pages/Projects";
import ProjectDetails from "./pages/ProjectDetails";
import "./App.css";
import { LogOut, Folders, GitPullRequestIcon, FlaskConical } from "lucide-react";

const Defense = lazy(() => import("./pages/Defense"));

const PrivateRoute = ({
  children,
  isLoggedIn,
}: {
  children: React.ReactNode;
  isLoggedIn: boolean;
}) => {
  return isLoggedIn ? <>{children}</> : <Navigate to="/login" />;
};

function App() {
  const [token, setToken] = useState<string | null>(
    localStorage.getItem("token"),
  );

  const handleLogout = () => {
    localStorage.removeItem("token");
    setToken(null);
    window.location.href = "/login";
  };

  const isLoggedIn = !!token;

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

            {isLoggedIn && (
              <div className="hidden md:flex items-center gap-1">
                <Link
                  to="/projects"
                  className="flex items-center gap-2 px-3 py-2 rounded-md text-sm font-bold text-gray-600 hover:bg-gray-100 hover:text-blue-600 transition"
                >
                  <Folders size={18} />
                  My Projects
                </Link>
              </div>
            )}
          </div>

          <div className="flex items-center gap-4">
            <Link
              to="/benchmark"
              className="flex items-center gap-2 px-3.5 py-1.5 text-sm font-bold text-blue-700 rounded-lg bg-blue-50 hover:bg-blue-100 border border-blue-200 transition shadow-sm"
              title="Експериментальний бенчмарк алгоритмів трасування"
            >
              <FlaskConical size={16} className="text-blue-600" />
              <span>Експериментальний бенчмарк</span>
            </Link>
            {isLoggedIn ? (
              <div className="flex items-center gap-3">
                <div className="h-8 w-[1px] bg-gray-200 mx-2 hidden md:block"></div>
                <button
                  onClick={handleLogout}
                  className="flex items-center gap-2 px-3 py-2 rounded-md text-sm font-bold text-red-600 hover:bg-red-50 transition"
                >
                  <LogOut size={18} />
                  <span>Logout</span>
                </button>
              </div>
            ) : (
              <div className="flex items-center gap-2">
                <Link
                  to="/login"
                  className="px-4 py-2 text-sm font-bold text-gray-600 hover:text-blue-600 transition"
                >
                  Login
                </Link>
                <Link
                  to="/register"
                  className="bg-blue-600 text-white px-4 py-2 rounded-lg text-sm font-bold hover:bg-blue-700 transition shadow-sm"
                >
                  Register
                </Link>
              </div>
            )}
          </div>
        </nav>

        <main className="container mx-auto px-4 py-8 flex-1">
          <Routes>
            <Route
              path="/benchmark"
              element={
                <Suspense fallback={<p role="status" className="p-8 text-center text-gray-500">Завантаження дослідницького бенчмарку…</p>}>
                  <Defense />
                </Suspense>
              }
            />
            <Route path="/defense" element={<Navigate to="/benchmark" replace />} />
            <Route
              path="/login"
              element={<Login onLogin={(t) => setToken(t)} />}
            />
            <Route path="/register" element={<Register />} />
            <Route
              path="/projects"
              element={
                <PrivateRoute isLoggedIn={isLoggedIn}>
                  <Projects />
                </PrivateRoute>
              }
            />
            <Route
              path="/projects/:id"
              element={
                <PrivateRoute isLoggedIn={isLoggedIn}>
                  <ProjectDetails />
                </PrivateRoute>
              }
            />
            <Route path="/" element={<Navigate to="/projects" />} />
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
