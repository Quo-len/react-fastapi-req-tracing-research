import React, { useState, useEffect } from "react";
import { Link, useNavigate } from "react-router-dom";
import { projectApi } from "../api/api";
import { Trash2, Edit2, FlaskConical, Plus } from "lucide-react";
import { usePageMetadata } from "../hooks/usePageMetadata";

const Projects: React.FC = () => {
  usePageMetadata({
    title: "Проєкти · Інструментальне середовище трасування вимог",
    description:
      "Керування програмними проєктами, завантаження артефактів специфікацій, дослідження матриць та графів трасування.",
  });

  const navigate = useNavigate();
  const [projects, setProjects] = useState<any[]>([]);
  const [name, setName] = useState("");
  const [description, setDescription] = useState("");
  const [editingId, setEditingId] = useState<string | null>(null);
  const [loadingPreset, setLoadingPreset] = useState<string | null>(null);

  useEffect(() => {
    fetchProjects();
  }, []);

  const fetchProjects = async () => {
    try {
      const res = await projectApi.getProjects();
      setProjects(res.data);
    } catch (err) {
      console.error(err);
    }
  };

  const handleCreateOrUpdate = async (e: React.FormEvent) => {
    e.preventDefault();
    try {
      if (editingId) {
        await projectApi.updateProject(editingId, { name, description });
        setEditingId(null);
      } else {
        await projectApi.createProject({ name, description });
      }
      setName("");
      setDescription("");
      fetchProjects();
    } catch (err) {
      console.error(err);
    }
  };

  const handleLoadPreset = async (presetKey: string) => {
    try {
      setLoadingPreset(presetKey);
      const res = await projectApi.createPresetProject(presetKey);
      setLoadingPreset(null);
      if (res.data?._id || res.data?.id) {
        navigate(`/projects/${res.data._id || res.data.id}`);
      } else {
        fetchProjects();
      }
    } catch (err) {
      console.error(err);
      alert("Помилка завантаження пресету");
      setLoadingPreset(null);
    }
  };

  const handleDelete = async (id: string) => {
    if (
      window.confirm(
        "Ви дійсно бажаєте видалити цей проєкт і всі пов'язані артефакти?",
      )
    ) {
      try {
        await projectApi.deleteProject(id);
        fetchProjects();
      } catch (err) {
        console.error(err);
      }
    }
  };

  const startEdit = (p: any) => {
    setEditingId(p._id);
    setName(p.name);
    setDescription(p.description || "");
    window.scrollTo({ top: 0, behavior: "smooth" });
  };

  return (
    <div className="space-y-8">
      <div className="flex flex-col md:flex-row justify-between items-start md:items-center gap-4">
        <div>
          <h1 className="text-3xl font-extrabold text-gray-900 tracking-tight">Робочі проєкти</h1>
          <p className="text-gray-500 text-sm mt-1">
            Керування вимогами, запуск алгоритмів трасування та аналітична оцінка
          </p>
        </div>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-8">
        <div className="lg:col-span-1 space-y-6">
          <div className="bg-white p-6 rounded-xl shadow-sm border border-gray-100">
            <h2 className="text-lg font-bold mb-4 text-gray-800 flex items-center gap-2">
              <Plus size={18} className="text-blue-600" />
              {editingId ? "Редагувати проєкт" : "Створити новий проєкт"}
            </h2>
            <form onSubmit={handleCreateOrUpdate} className="space-y-4">
              <div>
                <label className="block mb-1 text-xs font-bold text-gray-600 uppercase">
                  Назва проєкту
                </label>
                <input
                  className="w-full border p-2 rounded-lg focus:ring-2 focus:ring-blue-500 outline-none text-sm"
                  value={name}
                  onChange={(e) => setName(e.target.value)}
                  placeholder="Наприклад: Банківська система платежів"
                  required
                />
              </div>
              <div>
                <label className="block mb-1 text-xs font-bold text-gray-600 uppercase">
                  Опис
                </label>
                <textarea
                  className="w-full border p-2 rounded-lg h-24 focus:ring-2 focus:ring-blue-500 outline-none text-sm"
                  value={description}
                  onChange={(e) => setDescription(e.target.value)}
                  placeholder="Короткий опис архітектури чи цілей системи..."
                />
              </div>
              <div className="flex gap-2">
                <button className="flex-1 bg-blue-600 text-white p-2.5 rounded-lg font-bold hover:bg-blue-700 transition shadow-sm text-sm">
                  {editingId ? "Зберегти зміни" : "Створити проєкт"}
                </button>
                {editingId && (
                  <button
                    type="button"
                    onClick={() => {
                      setEditingId(null);
                      setName("");
                      setDescription("");
                    }}
                    className="bg-gray-100 text-gray-600 p-2.5 rounded-lg font-bold hover:bg-gray-200 text-sm"
                  >
                    Скасувати
                  </button>
                )}
              </div>
            </form>
          </div>

          <div className="bg-gradient-to-br from-blue-50 to-indigo-50/40 p-6 rounded-xl border border-blue-100 shadow-sm space-y-3">
            <div className="flex items-center gap-2 text-blue-900 font-bold text-sm">
              <FlaskConical size={18} className="text-blue-600" />
              <span>Еталонні наукові бенчмарки</span>
            </div>
            <p className="text-xs text-gray-600 leading-relaxed">
              Завантаження каліброваного набору вимог з розміткою Ground Truth для дослідження метрик (P, R, F₁, FDR) в один клік:
            </p>
            <div className="space-y-2 pt-1">
              <button
                onClick={() => handleLoadPreset("dataset-m")}
                disabled={!!loadingPreset}
                className="w-full flex items-center justify-between p-2.5 bg-white hover:bg-blue-50 border border-blue-200 rounded-lg text-left text-xs font-bold text-blue-900 transition shadow-2xs disabled:opacity-50"
              >
                <div>
                  <div className="font-extrabold text-blue-700">Dataset-M (Головний бенчмарк)</div>
                  <div className="text-[10px] text-gray-500 font-normal">60 вимог · 4 модулі · 103 зв'язки Ground Truth</div>
                </div>
                {loadingPreset === "dataset-m" ? (
                  <span className="text-[10px] text-blue-600 font-semibold animate-pulse">Завантаження…</span>
                ) : (
                  <span className="text-xs text-blue-600 font-bold">&rarr;</span>
                )}
              </button>
              <button
                onClick={() => handleLoadPreset("dataset-s")}
                disabled={!!loadingPreset}
                className="w-full flex items-center justify-between p-2.5 bg-white hover:bg-blue-50 border border-blue-200 rounded-lg text-left text-xs font-bold text-blue-900 transition shadow-2xs disabled:opacity-50"
              >
                <div>
                  <div className="font-extrabold text-blue-700">Dataset-S (Компактний)</div>
                  <div className="text-[10px] text-gray-500 font-normal">20 вимог · 19 зв'язків Ground Truth</div>
                </div>
                {loadingPreset === "dataset-s" ? (
                  <span className="text-[10px] text-blue-600 font-semibold animate-pulse">Завантаження…</span>
                ) : (
                  <span className="text-xs text-blue-600 font-bold">&rarr;</span>
                )}
              </button>
              <button
                onClick={() => handleLoadPreset("dataset-eng")}
                disabled={!!loadingPreset}
                className="w-full flex items-center justify-between p-2.5 bg-white hover:bg-blue-50 border border-blue-200 rounded-lg text-left text-xs font-bold text-blue-900 transition shadow-2xs disabled:opacity-50"
              >
                <div>
                  <div className="font-extrabold text-blue-700">Dataset-Eng (Banking System)</div>
                  <div className="text-[10px] text-gray-500 font-normal">50 вимог · 7 модулів · 18 зв'язків Ground Truth</div>
                </div>
                {loadingPreset === "dataset-eng" ? (
                  <span className="text-[10px] text-blue-600 font-semibold animate-pulse">Завантаження…</span>
                ) : (
                  <span className="text-xs text-blue-600 font-bold">&rarr;</span>
                )}
              </button>
            </div>
          </div>
        </div>

        <div className="lg:col-span-2">
          <h2 className="text-lg font-bold mb-4 text-gray-800">
            Наявні робочі проєкти ({projects.length})
          </h2>
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            {projects.map((p) => (
              <div
                key={p._id}
                className="bg-white p-6 rounded-xl shadow-sm border border-gray-100 flex flex-col justify-between group relative hover:border-blue-200 transition"
              >
                <div className="absolute top-4 right-4 flex gap-2 opacity-0 group-hover:opacity-100 transition-opacity">
                  <button
                    onClick={() => startEdit(p)}
                    className="p-1.5 text-gray-400 hover:text-blue-600 transition"
                    title="Редагувати"
                  >
                    <Edit2 size={16} />
                  </button>
                  <button
                    onClick={() => handleDelete(p._id)}
                    className="p-1.5 text-gray-400 hover:text-red-600 transition"
                    title="Видалити"
                  >
                    <Trash2 size={16} />
                  </button>
                </div>
                <div>
                  <h3 className="text-base font-bold text-gray-900 mb-2 pr-12 line-clamp-2">
                    {p.name}
                  </h3>
                  <p className="text-gray-500 text-xs mb-4 line-clamp-3 leading-relaxed">
                    {p.description || "Опис відсутній"}
                  </p>
                </div>
                <div className="pt-2 border-t border-gray-50 flex items-center justify-between">
                  <Link
                    to={`/projects/${p._id}`}
                    className="text-blue-600 text-xs font-bold hover:text-blue-800 transition flex items-center gap-1"
                  >
                    Відкрити проєкт &rarr;
                  </Link>
                </div>
              </div>
            ))}
            {projects.length === 0 && (
              <div className="col-span-2 py-20 text-center bg-gray-50 rounded-xl border-2 border-dashed border-gray-200">
                <FlaskConical size={32} className="mx-auto text-gray-300 mb-2" />
                <p className="text-gray-500 text-sm font-medium">Проєкти відсутні</p>
                <p className="text-gray-400 text-xs mt-1">
                  Створіть власний проєкт або завантажте еталонний бенчмарк Dataset-M з панелі ліворуч
                </p>
              </div>
            )}
          </div>
        </div>
      </div>
    </div>
  );
};

export default Projects;
