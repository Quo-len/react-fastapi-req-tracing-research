import React, { useState, useEffect } from "react";
import { Link } from "react-router-dom";
import { projectApi } from "../api/api";
import { Trash2, Edit2 } from "lucide-react";
import { usePageMetadata } from "../hooks/usePageMetadata";

const Projects: React.FC = () => {
  usePageMetadata({
    title: "Projects - Requirements Traceability Tool",
    description:
      "Manage software projects, upload requirement artifacts, and monitor traceability experiments and matrices.",
  });

  const [projects, setProjects] = useState<any[]>([]);
  const [name, setName] = useState("");
  const [description, setDescription] = useState("");
  const [editingId, setEditingId] = useState<string | null>(null);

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

  const handleDelete = async (id: string) => {
    if (
      window.confirm(
        "Are you sure you want to delete this project and all its data?",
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
      <h1 className="text-3xl font-bold text-gray-900">My Projects</h1>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-8">
        <div className="lg:col-span-1">
          <h2 className="text-xl font-bold mb-4 text-gray-800">
            {editingId ? "Edit project" : "Create new project"}
          </h2>
          <form
            onSubmit={handleCreateOrUpdate}
            className="bg-white p-6 rounded-lg shadow-sm border border-gray-100"
          >
            <div className="mb-4">
              <label className="block mb-1 text-sm font-medium text-gray-700">
                Project Name
              </label>
              <input
                className="w-full border p-2 rounded focus:ring-2 focus:ring-blue-500 outline-none"
                value={name}
                onChange={(e) => setName(e.target.value)}
                required
              />
            </div>
            <div className="mb-4">
              <label className="block mb-1 text-sm font-medium text-gray-700">
                Description
              </label>
              <textarea
                className="w-full border p-2 rounded h-24 focus:ring-2 focus:ring-blue-500 outline-none"
                value={description}
                onChange={(e) => setDescription(e.target.value)}
              />
            </div>
            <div className="flex gap-2">
              <button className="flex-1 bg-blue-600 text-white p-2 rounded font-bold hover:bg-blue-700 transition">
                {editingId ? "Update" : "Create"}
              </button>
              {editingId && (
                <button
                  type="button"
                  onClick={() => {
                    setEditingId(null);
                    setName("");
                    setDescription("");
                  }}
                  className="bg-gray-100 text-gray-600 p-2 rounded font-bold hover:bg-gray-200"
                >
                  Cancel
                </button>
              )}
            </div>
          </form>
        </div>

        <div className="lg:col-span-2">
          <h2 className="text-xl font-bold mb-4 text-gray-800">
            Existing Projects
          </h2>
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            {projects.map((p) => (
              <div
                key={p._id}
                className="bg-white p-6 rounded-lg shadow-sm border border-gray-100 flex flex-col justify-between group relative"
              >
                <div className="absolute top-4 right-4 flex gap-2 opacity-0 group-hover:opacity-100 transition-opacity">
                  <button
                    onClick={() => startEdit(p)}
                    className="p-1 text-gray-400 hover:text-blue-600 transition"
                    title="Edit"
                  >
                    <Edit2 size={16} />
                  </button>
                  <button
                    onClick={() => handleDelete(p._id)}
                    className="p-1 text-gray-400 hover:text-red-600 transition"
                    title="Delete"
                  >
                    <Trash2 size={16} />
                  </button>
                </div>
                <div>
                  <h3 className="text-lg font-bold text-gray-900 mb-2 pr-12">
                    {p.name}
                  </h3>
                  <p className="text-gray-500 text-sm mb-4 line-clamp-3">
                    {p.description || "No description"}
                  </p>
                </div>
                <Link
                  to={`/projects/${p._id}`}
                  className="text-blue-600 font-bold hover:text-blue-800 transition flex items-center gap-1"
                >
                  View details &rarr;
                </Link>
              </div>
            ))}
            {projects.length === 0 && (
              <div className="col-span-2 py-20 text-center bg-gray-50 rounded-lg border-2 border-dashed border-gray-200">
                <p className="text-gray-500 italic">No projects yet.</p>
              </div>
            )}
          </div>
        </div>
      </div>
    </div>
  );
};

export default Projects;
