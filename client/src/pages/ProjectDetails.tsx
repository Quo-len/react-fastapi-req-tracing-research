import React, { useState, useEffect, useMemo } from "react";
import { useParams } from "react-router-dom";
import { projectApi, tracingApi } from "../api/api";
import Graph from "../components/Graph";
import TraceabilityMatrix from "../components/Matrix";
import ResearchDashboard from "../components/ResearchDashboard";
import { usePageMetadata } from "../hooks/usePageMetadata";
import { MarkerType } from "reactflow";
import {
  Upload,
  Download,
  BarChart2,
  Table as TableIcon,
  Share2,
  Trash2,
  Edit2,
  Check,
  X,
  Plus,
  Zap,
} from "lucide-react";
import SimulateImpactModal from "../components/modals/SimulateImpactModal";
import AcademicReportModal from "../components/modals/AcademicReportModal";

const ProjectDetails: React.FC = () => {
  const { id } = useParams<{ id: string }>();
  const [project, setProject] = useState<any>(null);
  const [requirements, setRequirements] = useState<any[]>([]);
  const [experiments, setExperiments] = useState<any[]>([]);
  const [links, setLinks] = useState<any[]>([]);
  const [previewLinks, setPreviewLinks] = useState<any[] | null>(null);
  const [selectedMethod, setSelectedMethod] = useState("TF-IDF");
  const [threshold, setThreshold] = useState(0.1);
  const [alpha, setAlpha] = useState(0.6);
  const [view, setView] = useState<"graph" | "matrix" | "stats" | "research">(
    "graph",
  );

  const viewLabels: Record<string, string> = {
    graph: "Graph View",
    matrix: "Matrix View",
    stats: "Analytics",
    research: "Research Dashboard",
  };

  const pageTitle = useMemo(() => {
    const viewName = viewLabels[view] || "Details";
    if (project?.name) {
      return `${project.name} (${viewName}) - Requirements Traceability Tool`;
    }
    return `Project Details (${viewName}) - Requirements Traceability Tool`;
  }, [project?.name, view]);

  const pageDescription = useMemo(() => {
    if (project?.description) {
      return project.description;
    }
    if (project?.name) {
      return `Traceability matrix, dependency graph, and NLP experiments for project ${project.name}.`;
    }
    return "Explore requirements traceability, dependencies, and semantic links for this project.";
  }, [project?.name, project?.description]);

  usePageMetadata({
    title: pageTitle,
    description: pageDescription,
  });

  const [uploadFile, setUploadFile] = useState<File | null>(null);

  const [isBatchRunning, setIsBatchRunning] = useState(false);
  const [impactIds, setImpactIds] = useState<string[]>([]);

  const [editingReqId, setEditingId] = useState<string | null>(null);
  const [editReqText, setEditReqText] = useState("");
  const [editReqCustomId, setEditReqCustomId] = useState("");
  const [editReqComponent, setEditReqComponent] = useState("Загальні");
  const [editReqStructured, setEditReqStructured] = useState<any>(null);
  const [showEditStruct, setShowEditStruct] = useState(false);

  const [showAddForm, setShowAddForm] = useState(false);
  const [newReqText, setNewReqText] = useState("");
  const [newReqCustomId, setNewReqCustomId] = useState("");
  const [newReqComponent, setNewReqComponent] = useState("Загальні");
  const [newReqCategory, setNewReqCategory] = useState("Functional");

  const [selectedReqs, setSelectedReqs] = useState<Set<string>>(new Set());
  const [selectedExps, setSelectedExps] = useState<Set<string>>(new Set());

  const [showSimulateModal, setShowSimulateModal] = useState(false);
  const [simulateMode, setSimulateMode] = useState<"add" | "modify">("add");
  const [targetReqId, setTargetReqId] = useState("");
  const [simulateComponent, setSimulateComponent] = useState("Загальні");
  const [simulateText, setSimulateText] = useState("");
  const [simulateResult, setSimulateResult] = useState<any>(null);
  const [isSimulating, setIsSimulating] = useState(false);

  const [showReportModal, setShowReportModal] = useState(false);
  const [reportContent, setReportContent] = useState("");

  const availableComponents = useMemo(() => {
    const set = new Set<string>();
    requirements.forEach((r) => {
      if (r.component) set.add(r.component);
    });
    if (set.size === 0) set.add("Загальні");
    return Array.from(set);
  }, [requirements]);

  useEffect(() => {
    if (id) {
      fetchData();
    }
  }, [id]);

  const fetchData = async () => {
    try {
      const p = await projectApi.getProject(id!);
      const r = await projectApi.getRequirements(id!);
      const e = await tracingApi.getExperiments(id!);
      const l = await tracingApi.getLinks(id!);
      
      const normReqs = (r.data || []).map((item: any) => ({
        ...item,
        _id: item.id || item._id,
        id: item.id || item._id,
        component: item.component || "Загальні",
      }));
      const normExps = (e.data || []).map((item: any) => ({
        ...item,
        _id: item.id || item._id,
        id: item.id || item._id,
      }));
      const normLinks = (l.data || []).map((item: any) => ({
        ...item,
        _id: item.id || item._id,
        id: item.id || item._id,
      }));

      setProject(p.data);
      setRequirements(normReqs);
      setExperiments(normExps);
      setLinks(normLinks);
      setSelectedReqs(new Set());
      setSelectedExps(new Set());
    } catch (err) {
      console.error(err);
    }
  };

  const handleBatchRun = async () => {
    if (
      !window.confirm(
        "Run all available algorithms for comparison? This may take a while.",
      )
    )
      return;
    setIsBatchRunning(true);
    try {
      await tracingApi.runBatchTracing(id!, threshold, alpha);
      alert("Batch processing complete! Methods compared.");
      fetchData();
    } catch (err) {
      alert("Batch run failed");
    } finally {
      setIsBatchRunning(false);
    }
  };

  const analyzeImpact = async (reqId: string) => {
    try {
      const res = await tracingApi.getImpact(id!, reqId);
      setImpactIds(res.data.affected_requirements);
      setView("graph");
      alert(
        `Impact Analysis: ${res.data.affected_requirements.length} requirements potentially affected by changes in this node.`,
      );
    } catch (err) {
      console.error(err);
    }
  };

  const handleSimulate = async () => {
    if (!simulateText.trim()) return;
    setIsSimulating(true);
    try {
      const res = await tracingApi.simulateImpact(id!, {
        text: simulateText,
        threshold,
        alpha,
        mode: simulateMode,
        target_requirement_id: simulateMode === "modify" ? targetReqId : undefined,
        component: simulateComponent || "Загальні",
      });
      setSimulateResult(res.data);
      setImpactIds(res.data.affected_requirements);
      setView("graph");
    } catch (err) {
      alert("Simulation failed");
    } finally {
      setIsSimulating(false);
    }
  };

  const handleViewReport = async () => {
    try {
      const res = await tracingApi.getAcademicReport();
      setReportContent(res.data.content);
      setShowReportModal(true);
    } catch (err) {
      alert("Could not load academic report");
    }
  };

  const handleRunTracing = async () => {
    try {
      const response = await tracingApi.runTracing(id!, {
        method: selectedMethod,
        threshold,
        alpha,
      });
      setPreviewLinks(response.data.links || []);
      const e = await tracingApi.getExperiments(id!);
      setExperiments(e.data);
      alert("Tracing completed! Results are shown in preview mode (yellow).");
    } catch (err) {
      alert("Tracing execution error");
    }
  };

  const handleApplyExperiment = async (expId: string) => {
    try {
      await tracingApi.applyExperiment(id!, expId);
      setPreviewLinks(null);
      alert("Experiment links successfully applied to the project!");
      fetchData();
    } catch (err) {
      alert("Failed to apply experiment");
    }
  };

  const handleDeleteAllLinks = async () => {
    if (
      window.confirm(
        "Are you sure you want to delete ALL links in this project?",
      )
    ) {
      try {
        await tracingApi.deleteAllLinks(id!);
        fetchData();
      } catch (err) {
        alert("Error deleting links");
      }
    }
  };

  const handleDeleteExpsBatch = async () => {
    if (window.confirm(`Delete ${selectedExps.size} selected experiments?`)) {
      try {
        await tracingApi.deleteExperimentsBatch(id!, Array.from(selectedExps));
        fetchData();
      } catch (err) {
        alert("Error deleting experiments");
      }
    }
  };

  const handleDeleteAllExperiments = async () => {
    if (
      window.confirm(
        "Are you sure you want to delete ALL experiments and their results? This will not affect current project links.",
      )
    ) {
      try {
        await tracingApi.deleteAllExperiments(id!);
        fetchData();
      } catch (err) {
        alert("Error deleting experiments");
      }
    }
  };

  const toggleExpSelect = (expId: string) => {
    const newSelection = new Set(selectedExps);
    if (newSelection.has(expId)) {
      newSelection.delete(expId);
    } else {
      newSelection.add(expId);
    }
    setSelectedExps(newSelection);
  };

  const handleUpload = async () => {
    if (!uploadFile) return;
    try {
      await projectApi.uploadArtifacts(id!, uploadFile);
      setUploadFile(null);
      fetchData();
    } catch (err) {
      alert("Upload failed");
    }
  };

  const handleAddManual = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!newReqText.trim()) return;
    try {
      await projectApi.addRequirementManual(id!, {
        text: newReqText,
        custom_id: newReqCustomId || `REQ-${requirements.length + 1}`,
        file_name: "Manual",
        category: newReqCategory || "Functional",
        component: newReqComponent || "Загальні",
        priority: "Medium",
      });
      setNewReqText("");
      setNewReqCustomId("");
      setNewReqComponent("Загальні");
      setShowAddForm(false);
      fetchData();
    } catch (err) {
      console.error(err);
    }
  };

  const handleExport = async () => {
    try {
      const response = await tracingApi.exportCsv(id!);
      const url = window.URL.createObjectURL(new Blob([response.data]));
      const link = document.createElement("a");
      link.href = url;
      link.setAttribute("download", `traceability_${project.name}.csv`);
      document.body.appendChild(link);
      link.click();
      link.remove();
    } catch (err) {
      alert("File export error");
    }
  };

  const onToggleLink = async (
    sourceId: string,
    targetId: string,
    exists: boolean,
  ) => {
    try {
      if (exists) {
        await tracingApi.deleteLinksBetween(id!, sourceId, targetId);
      } else {
        await tracingApi.addManualLink(id!, {
          source_id: sourceId,
          target_id: targetId,
          similarity_score: 1.0,
          method: "Manual",
        });
      }
      fetchData();
    } catch (err) {
      alert("Action failed");
    }
  };

  const handleDeleteReq = async (reqId: string) => {
    if (window.confirm("Delete this requirement and all its links?")) {
      try {
        await projectApi.deleteRequirement(id!, reqId);
        fetchData();
      } catch (err) {
        console.error(err);
      }
    }
  };

  const startEditReq = (r: any) => {
    setEditingId(r._id);
    setEditReqText(r.text);
    setEditReqCustomId(r.custom_id);
    setEditReqComponent(r.component || "Загальні");
    setEditReqStructured(r.structured_data || null);
    setShowEditStruct(false);
  };

  const handleUpdateReq = async () => {
    try {
      await projectApi.updateRequirement(id!, editingReqId!, {
        text: editReqText,
        custom_id: editReqCustomId,
        component: editReqComponent,
        structured_data: editReqStructured,
        file_name: "Updated",
      });
      setEditingId(null);
      fetchData();
    } catch (err) {
      console.error(err);
    }
  };

  const handleDeleteAllRequirements = async () => {
    if (
      window.confirm(
        "Are you sure you want to delete ALL requirements in this project? This action cannot be undone.",
      )
    ) {
      try {
        await projectApi.deleteRequirements(id!);
        fetchData();
      } catch (err) {
        console.error(err);
      }
    }
  };

  const handleDeleteSelected = async () => {
    if (window.confirm(`Delete ${selectedReqs.size} selected requirements?`)) {
      try {
        await projectApi.deleteRequirementsBatch(id!, Array.from(selectedReqs));
        fetchData();
      } catch (err) {
        console.error(err);
      }
    }
  };

  const toggleSelect = (reqId: string) => {
    const newSelection = new Set(selectedReqs);
    if (newSelection.has(reqId)) {
      newSelection.delete(reqId);
    } else {
      newSelection.add(reqId);
    }
    setSelectedReqs(newSelection);
  };

  const handleDeleteExperiment = async (expId: string) => {
    if (window.confirm("Delete this experiment and all its results?")) {
      try {
        await tracingApi.deleteExperiment(id!, expId);
        fetchData();
      } catch (err) {
        console.error(err);
      }
    }
  };

  const nodes = useMemo(() => {
    return requirements.map((r) => {
      const isAffected = impactIds.includes(r._id);
      return {
        id: r._id,
        data: {
          label: r.custom_id,
          fullText: r.text,
        },
        position: { x: 0, y: 0 },
        style: {
          border: isAffected ? "3px solid #f97316" : "1px solid #3b82f6",
          boxShadow: isAffected ? "0 0 15px #fb923c" : "none",
          backgroundColor: isAffected ? "#fff7ed" : "#ffffff",
        },
      };
    });
  }, [requirements, impactIds]);

  const groundTruthCount = useMemo(
    () => (links || []).filter((l) => l.is_manual).length,
    [links]
  );

  const onConnect = async (params: any) => {
    try {
      await tracingApi.addManualLink(id!, {
        source_id: params.source,
        target_id: params.target,
        similarity_score: 1.0,
        method: "Manual",
      });
      fetchData();
    } catch (err) {
      alert("Failed to create link");
    }
  };

  const onEdgeDelete = async (edgeId: string) => {
    try {
      if (previewLinks?.some((l) => l._id === edgeId)) {
        setPreviewLinks(previewLinks.filter((l) => l._id !== edgeId));
        return;
      }
      await tracingApi.deleteLink(id!, edgeId);
      fetchData();
    } catch (err) {
      alert("failed to delete link");
    }
  };

  const onEdgeAccept = async (edgeId: string) => {
    try {
      await tracingApi.acceptLink(id!, edgeId);
      if (previewLinks) {
        setPreviewLinks(previewLinks.filter((l) => l._id !== edgeId));
      }
      fetchData();
    } catch (err) {
      alert("failed to accept link");
    }
  };

  const allLinks = useMemo(() => {
    const baseLinks = links || [];
    const preview = previewLinks || [];
    const combined = [...baseLinks];
    preview.forEach((pl) => {
      if (
        !combined.some(
          (bl) =>
            (bl.source_id === pl.source_id && bl.target_id === pl.target_id) ||
            (bl.source_id === pl.target_id && bl.target_id === pl.source_id),
        )
      ) {
        combined.push(pl);
      }
    });
    return combined;
  }, [links, previewLinks]);

  const edges = useMemo(() => {
    return allLinks.map((l) => {
      const isPreview = previewLinks?.some((pl) => pl._id === l._id);
      const isManual =
        l.is_manual || l.method === "Manual" || l.method === "Ручний";
      const isApplied = l.is_applied;

      let label = l.similarity_score.toFixed(2);
      if (isManual) label = "Manual";

      let strokeColor = "#3b82f6";
      if (isPreview) strokeColor = "#fbbf24";
      if (isManual) strokeColor = "#10b981";
      if (isApplied) strokeColor = "#6366f1";

      return {
        id: l._id,
        source: l.source_id,
        target: l.target_id,
        label: label,
        animated: isPreview,
        markerEnd: {
          type: MarkerType.ArrowClosed,
          color: strokeColor,
        },
        style: {
          stroke: strokeColor,
          strokeDasharray: isPreview ? "5,5" : "none",
          strokeWidth: isPreview ? 2 : 1.5,
        },
        data: {
          method: l.method,
          isManual,
          isApplied,
          isPreview,
          score: l.similarity_score,
        },
      };
    });
  }, [allLinks, previewLinks]);

  if (!project)
    return (
      <div className="flex justify-center mt-20 italic text-blue-600">
        Loading...
      </div>
    );

  return (
    <>
      <div className="space-y-6">
        <div className="flex flex-col md:flex-row justify-between items-start bg-white p-6 rounded-xl shadow-sm border border-gray-100">
          <div className="flex-1">
            <div className="flex items-center gap-3">
              <h1 className="text-2xl md:text-3xl font-black text-gray-900 tracking-tight">
                {project.name}
              </h1>
              <span className="bg-blue-100 text-blue-700 text-xs px-2.5 py-0.5 rounded-full font-bold uppercase tracking-wider">
                Робочий проєкт
              </span>
            </div>
            <p className="text-gray-500 mt-1 max-w-2xl text-xs md:text-sm">
              {project.description || "Опис відсутній"}
            </p>
            <div className="flex flex-wrap items-center gap-2 mt-3">
              <span className="bg-gray-100 text-gray-700 text-xs px-2.5 py-1 rounded-full font-bold">
                Вимог: {requirements.length}
              </span>
              <span className="bg-blue-50 text-blue-700 text-xs px-2.5 py-1 rounded-full font-bold">
                Зв'язків у графі: {links.length}
              </span>
              {groundTruthCount > 0 ? (
                <span className="bg-emerald-100 text-emerald-800 text-xs px-2.5 py-1 rounded-full font-extrabold flex items-center gap-1 shadow-2xs">
                  <Check size={12} /> Ground Truth активний ({groundTruthCount} еталонних пар)
                </span>
              ) : (
                <span className="bg-amber-50 text-amber-800 text-xs px-2.5 py-1 rounded-full font-medium">
                  Без еталонної розмітки Ground Truth
                </span>
              )}
            </div>
          </div>
          <div className="flex flex-wrap gap-2 mt-4 md:mt-0">
            {previewLinks && (
              <button
                onClick={() => setPreviewLinks(null)}
                className="flex items-center gap-1.5 bg-yellow-50 hover:bg-yellow-100 p-2 px-3.5 rounded-lg transition font-bold text-yellow-700 border border-yellow-200 text-xs"
              >
                <X size={15} /> Скинути попередній перегляд
              </button>
            )}
            <button
              onClick={handleViewReport}
              className="flex items-center gap-1.5 bg-purple-50 hover:bg-purple-100 p-2 px-3.5 rounded-lg transition font-bold text-purple-800 border border-purple-200 text-xs"
            >
              <TableIcon size={15} /> Звіт (ДСТУ 3008)
            </button>
            <button
              onClick={handleExport}
              className="flex items-center gap-1.5 bg-gray-100 hover:bg-gray-200 p-2 px-3.5 rounded-lg transition font-bold text-gray-700 text-xs"
            >
              <Download size={15} /> Експорт CSV
            </button>
          </div>
        </div>

        <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
          <div className="lg:col-span-2 space-y-6">
            <div className="bg-white p-4 rounded-xl shadow-sm border border-gray-100">
              <div className="flex gap-4 mb-4 border-b overflow-x-auto scrollbar-hide justify-between items-center">
                <div className="flex gap-2 sm:gap-4">
                  <button
                    onClick={() => setView("graph")}
                    className={`pb-2 px-3 flex items-center gap-2 whitespace-nowrap transition-all text-xs sm:text-sm ${view === "graph" ? "border-b-2 border-blue-600 text-blue-600 font-bold" : "text-gray-500 hover:text-gray-700 font-medium"}`}
                  >
                    <Share2 size={16} /> Граф зв'язків
                  </button>
                  <button
                    onClick={() => setView("matrix")}
                    className={`pb-2 px-3 flex items-center gap-2 whitespace-nowrap transition-all text-xs sm:text-sm ${view === "matrix" ? "border-b-2 border-blue-600 text-blue-600 font-bold" : "text-gray-500 hover:text-gray-700 font-medium"}`}
                  >
                    <TableIcon size={16} /> Матриця RTM
                  </button>
                  <button
                    onClick={() => setView("stats")}
                    className={`pb-2 px-3 flex items-center gap-2 whitespace-nowrap transition-all text-xs sm:text-sm ${view === "stats" ? "border-b-2 border-blue-600 text-blue-600 font-bold" : "text-gray-500 hover:text-gray-700 font-medium"}`}
                  >
                    <BarChart2 size={16} /> Історія запусків ({experiments.length})
                  </button>
                  <button
                    onClick={() => setView("research")}
                    className={`pb-2 px-3 flex items-center gap-2 whitespace-nowrap transition-all text-xs sm:text-sm ${view === "research" ? "border-b-2 border-blue-600 text-blue-600 font-bold" : "text-gray-500 hover:text-gray-700 font-medium"}`}
                  >
                    <Zap size={16} /> Науковий аналіз
                  </button>
                </div>

                <div className="pb-2 flex gap-2">
                  {view === "stats" && selectedExps.size > 0 && (
                    <button
                      onClick={handleDeleteExpsBatch}
                      className="flex items-center gap-1 text-xs bg-red-600 text-white p-1.5 px-3 rounded-lg hover:bg-red-700 transition font-bold shadow-sm"
                    >
                      <Trash2 size={14} /> Видалити обрані ({selectedExps.size})
                    </button>
                  )}
                  {view === "stats" && experiments.length > 0 && (
                    <button
                      onClick={handleDeleteAllExperiments}
                      className="flex items-center gap-1 text-xs bg-red-50 text-red-600 p-1.5 px-3 rounded-lg hover:bg-red-100 transition font-bold"
                      title="Видалити всі експерименти"
                    >
                      <Trash2 size={14} /> Видалити всі
                    </button>
                  )}
                  {impactIds.length > 0 && (
                    <button
                      onClick={() => setImpactIds([])}
                      className="flex items-center gap-1 text-xs bg-orange-50 text-orange-600 p-1.5 px-3 rounded-lg hover:bg-orange-100 transition font-bold"
                    >
                      Скинути підсвітку впливу
                    </button>
                  )}
                  {links.length > 0 && (
                    <button
                      onClick={handleDeleteAllLinks}
                      className="flex items-center gap-1 text-xs bg-red-50 text-red-600 p-1.5 px-3 rounded-lg hover:bg-red-100 transition font-bold"
                      title="Видалити всі зв'язки"
                    >
                      <Trash2 size={14} /> Очистити зв'язки
                    </button>
                  )}
                </div>
              </div>

              <div className="min-h-[500px]">
                {view === "graph" && (
                  <Graph
                    nodes={nodes}
                    edges={edges}
                    onConnect={onConnect}
                    onEdgeDelete={onEdgeDelete}
                    onEdgeAccept={onEdgeAccept}
                  />
                )}
                {view === "matrix" && (
                  <TraceabilityMatrix
                    requirements={requirements}
                    links={allLinks}
                    onToggleLink={onToggleLink}
                    onAcceptLink={onEdgeAccept}
                  />
                )}
                {view === "stats" && (
                  <div className="overflow-x-auto">
                    <table className="min-w-full divide-y divide-gray-200">
                      <thead className="bg-gray-50">
                        <tr>
                          <th className="px-4 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider w-10">
                            <Check size={14} />
                          </th>
                          <th className="px-4 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                            Method
                          </th>
                          <th className="px-4 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                            Threshold
                          </th>
                          <th className="px-4 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                            Time (s)
                          </th>
                          <th className="px-4 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                            Links found
                          </th>
                          <th className="px-4 py-3 text-right text-xs font-medium text-gray-500 uppercase tracking-wider">
                            Actions
                          </th>
                        </tr>
                      </thead>
                      <tbody className="bg-white divide-y divide-gray-200">
                        {experiments.map((e) => (
                          <tr
                            key={e._id}
                            className={`hover:bg-gray-50 group ${selectedExps.has(e._id) ? "bg-blue-50/50" : ""}`}
                          >
                            <td className="px-4 py-2">
                              <input
                                type="checkbox"
                                checked={selectedExps.has(e._id)}
                                onChange={() => toggleExpSelect(e._id)}
                                className="w-4 h-4 rounded border-gray-300 text-blue-600 focus:ring-blue-500 cursor-pointer"
                              />
                            </td>
                            <td className="px-4 py-2 text-sm text-gray-900 font-medium">
                              {e.method}
                            </td>
                            <td className="px-4 py-2 text-sm text-gray-500">
                              {e.threshold}
                            </td>
                            <td className="px-4 py-2 text-sm text-gray-500">
                              {e.execution_time.toFixed(4)}
                            </td>
                            <td className="px-4 py-2 text-sm text-gray-500">
                              <span className="bg-gray-100 px-2 py-0.5 rounded-full text-xs font-bold text-gray-600">
                                {e.link_count}
                              </span>
                            </td>
                            <td className="px-4 py-2 text-right">
                              <div className="flex justify-end gap-2">
                                <button
                                  onClick={async () => {
                                    const response = await tracingApi.getLinks(
                                      id!,
                                      e._id,
                                    );
                                    setPreviewLinks(response.data);
                                    setView("graph");
                                  }}
                                  className="flex items-center gap-1 text-xs bg-yellow-50 text-yellow-700 p-1.5 px-3 rounded-lg hover:bg-yellow-100 transition font-bold"
                                  title="View links on graph"
                                >
                                  <Share2 size={14} /> View
                                </button>
                                <button
                                  onClick={() => handleApplyExperiment(e._id)}
                                  className="flex items-center gap-1 text-xs bg-blue-50 text-blue-600 p-1.5 px-3 rounded-lg hover:bg-blue-100 transition font-bold"
                                  title="Make these links permanent"
                                >
                                  <Check size={14} /> Apply
                                </button>
                                <button
                                  onClick={() => handleDeleteExperiment(e._id)}
                                  className="text-gray-400 hover:text-red-600 transition-colors p-1.5"
                                  title="Delete experiment"
                                >
                                  <Trash2 size={14} />
                                </button>
                              </div>
                            </td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>
                )}
                {view === "research" && (
                  <ResearchDashboard experiments={experiments} />
                )}
              </div>
            </div>
          </div>

          <div className="space-y-6">
            <div className="bg-white p-6 rounded-xl shadow-sm border border-gray-100 space-y-4">
              <h2 className="text-lg font-bold flex items-center gap-2 text-gray-800">
                <Upload size={18} className="text-blue-600" /> Імпорт специфікацій
              </h2>
              <div className="border-2 border-dashed border-gray-200 rounded-lg p-4 text-center hover:border-blue-300 transition-colors cursor-pointer relative bg-gray-50/50">
                <input
                  type="file"
                  accept=".txt,.json"
                  onChange={(e) =>
                    setUploadFile(e.target.files ? e.target.files[0] : null)
                  }
                  className="absolute inset-0 w-full h-full opacity-0 cursor-pointer"
                />
                <div className="flex flex-col items-center">
                  <Upload className="text-gray-400 mb-2" size={28} />
                  <p className="text-xs text-gray-600 font-medium">
                    {uploadFile ? uploadFile.name : "Завантажити артефакти (.txt або .json)"}
                  </p>
                  <p className="text-[10px] text-gray-400 mt-1">
                    Підтримуються як текстові файли, так і JSON-набори з Ground Truth
                  </p>
                </div>
              </div>
              <button
                onClick={handleUpload}
                disabled={!uploadFile}
                className="w-full bg-blue-600 text-white p-2.5 rounded-lg font-bold disabled:bg-gray-300 hover:bg-blue-700 transition shadow-sm text-sm"
              >
                Обробити та імпортувати
              </button>
            </div>

            <div className="bg-white p-6 rounded-xl shadow-sm border border-gray-100 space-y-4">
              <h2 className="text-lg font-bold flex items-center gap-2 text-gray-800">
                <Zap size={18} className="text-blue-600" /> Параметри трасування
              </h2>
              <div className="space-y-4">
                <div>
                  <label className="block text-xs font-bold text-gray-700 mb-1 uppercase">
                    Алгоритм трасування
                  </label>
                  <select
                    value={selectedMethod}
                    onChange={(e) => setSelectedMethod(e.target.value)}
                    className="w-full border rounded-lg p-2 text-sm focus:ring-2 focus:ring-blue-500 outline-none bg-white font-medium"
                  >
                    <option value="Hybrid (BERT+AOC)">Гібридний (BERT + AOC двоконтурний)</option>
                    <option value="Structural (AOC)">Структурний (AOC компонентний)</option>
                    <option value="Structural (RAE)">Структурний (RAE рольовий)</option>
                    <option value="BERT">Семантичний (Sentence-BERT MiniLM)</option>
                    <option value="TF-IDF">Лексичний (TF-IDF частотний)</option>
                  </select>
                </div>
                <div>
                  <label className="block text-xs font-bold text-gray-700 mb-1 flex justify-between items-center uppercase">
                    <span>Поріг чутливості (τ)</span>
                    <span className="font-mono text-sm font-black text-blue-700">{threshold.toFixed(2)}</span>
                  </label>
                  <input
                    type="range"
                    step="0.01"
                    min="0.05"
                    max="0.95"
                    value={threshold}
                    onChange={(e) => setThreshold(parseFloat(e.target.value))}
                    className="w-full accent-blue-600"
                  />
                  <div className="flex justify-between text-[10px] text-gray-400 mt-0.5">
                    <span>0.05 (повнота)</span>
                    <span>0.95 (точність)</span>
                  </div>
                </div>
                {selectedMethod === "Hybrid (BERT+AOC)" && (
                  <div>
                    <label className="block text-xs font-bold text-gray-700 mb-1 flex justify-between items-center uppercase">
                      <span>Баланс: Семантика / Структура (α)</span>
                      <span className="font-mono text-sm font-black text-indigo-700">{alpha.toFixed(2)}</span>
                    </label>
                    <input
                      type="range"
                      step="0.05"
                      min="0"
                      max="1"
                      value={alpha}
                      onChange={(e) => setAlpha(parseFloat(e.target.value))}
                      className="w-full accent-indigo-600"
                    />
                    <div className="flex justify-between text-[10px] text-gray-400 mt-0.5">
                      <span>0.0 (лише AOC)</span>
                      <span>0.6 (рекомендований)</span>
                      <span>1.0 (лише BERT)</span>
                    </div>
                  </div>
                )}
                <div className="grid grid-cols-2 gap-2 pt-1">
                  <button
                    onClick={handleRunTracing}
                    className="bg-emerald-600 text-white p-2.5 rounded-lg font-bold hover:bg-emerald-700 transition shadow-sm text-sm"
                  >
                    Запуск алгоритму
                  </button>
                  <button
                    onClick={handleBatchRun}
                    disabled={isBatchRunning}
                    className="bg-blue-600 text-white p-2.5 rounded-lg font-bold hover:bg-blue-700 transition shadow-sm disabled:bg-gray-400 text-sm"
                    title="Запустити всі 5 алгоритмів для порівняння"
                  >
                    {isBatchRunning ? "Обчислення…" : "Пакетне порівняння"}
                  </button>
                  <button
                    onClick={() => {
                      setShowSimulateModal(true);
                      setSimulateResult(null);
                    }}
                    className="col-span-2 bg-purple-600 text-white p-2.5 rounded-lg font-bold hover:bg-purple-700 transition shadow-sm text-sm flex items-center justify-center gap-2"
                  >
                    <Zap size={16} />
                    <span>Симуляція впливу нової вимоги</span>
                  </button>
                </div>
              </div>
            </div>
          </div>
        </div>

        <div className="bg-white p-6 rounded-xl shadow-sm border border-gray-100">
          <div className="flex justify-between items-center mb-6">
            <h2 className="text-xl font-bold text-gray-800 flex items-center gap-2">
              <span>База специфікацій вимог</span>
              <span className="text-xs font-bold text-gray-500 bg-gray-100 px-2.5 py-0.5 rounded-full">
                {requirements.length}
              </span>
            </h2>
            <div className="flex gap-2">
              {selectedReqs.size > 0 && (
                <button
                  onClick={handleDeleteSelected}
                  className="flex items-center gap-1 text-xs bg-red-600 text-white p-2 px-3 rounded-lg hover:bg-red-700 transition font-bold shadow-sm"
                >
                  <Trash2 size={14} /> Видалити обрані ({selectedReqs.size})
                </button>
              )}
              {requirements.length > 0 && (
                <button
                  onClick={handleDeleteAllRequirements}
                  className="flex items-center gap-1 text-xs bg-red-50 text-red-600 p-2 px-3 rounded-lg hover:bg-red-100 transition font-bold"
                  title="Видалити всі вимоги"
                >
                  <Trash2 size={14} /> Видалити всі
                </button>
              )}
              <button
                onClick={() => setShowAddForm(!showAddForm)}
                className="flex items-center gap-1 text-xs bg-blue-50 text-blue-600 p-2 px-3 rounded-lg hover:bg-blue-100 transition font-bold"
              >
                <Plus size={14} /> Додати вручну
              </button>
            </div>
          </div>

          {showAddForm && (
            <form
              onSubmit={handleAddManual}
              className="mb-6 p-6 border-2 border-blue-100 rounded-xl bg-blue-50/20 space-y-4"
            >
              <div className="grid grid-cols-1 md:grid-cols-6 gap-4">
                <div className="md:col-span-1">
                  <label className="block text-xs font-bold text-gray-500 uppercase mb-1">
                    ID
                  </label>
                  <input
                    className="w-full border p-2 rounded-lg bg-white"
                    value={newReqCustomId}
                    onChange={(e) => setNewReqCustomId(e.target.value)}
                    placeholder="REQ-01"
                  />
                </div>
                <div className="md:col-span-1">
                  <label className="block text-xs font-bold text-gray-500 uppercase mb-1">
                    Category
                  </label>
                  <select
                    className="w-full border p-2 rounded-lg bg-white"
                    value={newReqCategory}
                    onChange={(e) => setNewReqCategory(e.target.value)}
                  >
                    <option value="Functional">Functional</option>
                    <option value="Non-functional">Non-functional</option>
                  </select>
                </div>
                <div className="md:col-span-1">
                  <label className="block text-xs font-bold text-gray-500 uppercase mb-1">
                    Component
                  </label>
                  <input
                    className="w-full border p-2 rounded-lg bg-white"
                    value={newReqComponent}
                    onChange={(e) => setNewReqComponent(e.target.value)}
                    list="available-components-list"
                    placeholder="Component"
                  />
                  <datalist id="available-components-list">
                    {availableComponents.map((c) => (
                      <option key={c} value={c} />
                    ))}
                  </datalist>
                </div>
                <div className="md:col-span-3">
                  <label className="block text-xs font-bold text-gray-500 uppercase mb-1">
                    Text content
                  </label>
                  <input
                    className="w-full border p-2 rounded-lg bg-white"
                    value={newReqText}
                    onChange={(e) => setNewReqText(e.target.value)}
                    placeholder="Вимога до функціональності..."
                    required
                  />
                </div>
              </div>
              <div className="flex justify-end gap-2">
                <button
                  type="submit"
                  className="px-6 py-2 bg-blue-600 text-white rounded-lg font-bold"
                >
                  Save
                </button>
              </div>
            </form>
          )}

          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
            {requirements.map((r) => (
              <div
                key={r._id}
                className={`p-4 border rounded-lg transition-all group shadow-sm bg-white relative flex flex-col justify-between ${impactIds.includes(r._id) ? "ring-2 ring-orange-500 bg-orange-50 border-orange-200" : "border-gray-100 hover:border-blue-200"}`}
              >
                {editingReqId === r._id ? (
                  <div className="space-y-2">
                    <div className="flex gap-2">
                      <input
                        className="w-1/3 border p-1.5 text-sm font-bold rounded bg-white"
                        value={editReqCustomId}
                        onChange={(e) => setEditReqCustomId(e.target.value)}
                        placeholder="ID"
                      />
                      <input
                        className="w-2/3 border p-1.5 text-sm rounded bg-white"
                        value={editReqComponent}
                        onChange={(e) => setEditReqComponent(e.target.value)}
                        placeholder="Component"
                      />
                    </div>
                    <textarea
                      className="w-full border p-1.5 text-sm rounded h-24 bg-white"
                      value={editReqText}
                      onChange={(e) => setEditReqText(e.target.value)}
                      placeholder="Requirement text..."
                    />
                    {editReqStructured && (
                      <div className="text-xs bg-gray-50 p-2 rounded border border-gray-200 space-y-1">
                        <button
                          type="button"
                          onClick={() => setShowEditStruct(!showEditStruct)}
                          className="text-purple-700 font-bold hover:underline block"
                        >
                          {showEditStruct ? "Сховати структуровані поля" : "Редагувати поля структури (AOC)..."}
                        </button>
                        {showEditStruct && (
                          <div className="space-y-1 pt-1">
                            <div>
                              <span className="text-[10px] text-gray-500">Action:</span>
                              <input
                                className="w-full border p-1 rounded bg-white text-xs"
                                value={editReqStructured?.aoc?.action || ""}
                                onChange={(e) =>
                                  setEditReqStructured({
                                    ...editReqStructured,
                                    aoc: { ...(editReqStructured.aoc || {}), action: e.target.value },
                                  })
                                }
                              />
                            </div>
                            <div>
                              <span className="text-[10px] text-gray-500">Object:</span>
                              <input
                                className="w-full border p-1 rounded bg-white text-xs"
                                value={editReqStructured?.aoc?.object || ""}
                                onChange={(e) =>
                                  setEditReqStructured({
                                    ...editReqStructured,
                                    aoc: { ...(editReqStructured.aoc || {}), object: e.target.value },
                                  })
                                }
                              />
                            </div>
                            <div>
                              <span className="text-[10px] text-gray-500">Condition:</span>
                              <input
                                className="w-full border p-1 rounded bg-white text-xs"
                                value={editReqStructured?.aoc?.condition || ""}
                                onChange={(e) =>
                                  setEditReqStructured({
                                    ...editReqStructured,
                                    aoc: { ...(editReqStructured.aoc || {}), condition: e.target.value },
                                  })
                                }
                              />
                            </div>
                          </div>
                        )}
                      </div>
                    )}
                    <div className="flex justify-end gap-2 pt-1">
                      <button
                        onClick={handleUpdateReq}
                        className="flex items-center gap-1 bg-green-600 text-white px-3 py-1 rounded text-xs font-bold hover:bg-green-700 transition"
                      >
                        <Check size={14} /> Save
                      </button>
                      <button
                        onClick={() => setEditingId(null)}
                        className="flex items-center gap-1 bg-gray-200 text-gray-700 px-3 py-1 rounded text-xs font-bold hover:bg-gray-300 transition"
                      >
                        <X size={14} /> Cancel
                      </button>
                    </div>
                  </div>
                ) : (
                  <>
                    <div className="absolute top-2 left-2 z-10">
                      <input
                        type="checkbox"
                        checked={selectedReqs.has(r._id)}
                        onChange={() => toggleSelect(r._id)}
                        className="w-4 h-4 rounded border-gray-300 text-blue-600 focus:ring-blue-500 cursor-pointer"
                      />
                    </div>
                    <div className="absolute top-2 right-2 flex gap-1 opacity-0 group-hover:opacity-100 transition-opacity">
                      <button
                        onClick={() => startEditReq(r)}
                        className="p-1.5 text-gray-400 hover:text-blue-600"
                        title="Edit"
                      >
                        <Edit2 size={14} />
                      </button>
                      <button
                        onClick={() => handleDeleteReq(r._id)}
                        className="p-1.5 text-gray-400 hover:text-red-600"
                        title="Delete"
                      >
                        <Trash2 size={14} />
                      </button>
                    </div>
                    <div className="pl-6">
                      <div className="font-bold text-blue-600 mb-1 flex justify-between items-center pr-10">
                        <span>{r.custom_id}</span>
                        <div className="flex items-center gap-1">
                          <span className="text-[9px] px-1.5 py-0.5 rounded-full font-bold bg-emerald-50 text-emerald-700 border border-emerald-200">
                            {r.component || "Загальні"}
                          </span>
                          <span
                            className={`text-[9px] px-1.5 py-0.5 rounded-full font-bold uppercase ${r.category === "Non-functional" ? "bg-purple-100 text-purple-700" : "bg-blue-100 text-blue-700"}`}
                          >
                            {r.category}
                          </span>
                        </div>
                      </div>
                      <div className="text-[10px] text-gray-400 mb-2">
                        Priority: {r.priority} | v{r.version}
                      </div>
                      <div className="text-sm text-gray-700 leading-relaxed line-clamp-3 group-hover:line-clamp-none">
                        {r.text}
                      </div>
                      {r.structured_data && (
                        <div className="mt-2 text-[10px] bg-gray-50 p-1.5 rounded border border-gray-100 font-mono space-y-0.5">
                          {r.structured_data.aoc && (
                            <div className="text-gray-600 truncate" title={`AOC: [A: ${r.structured_data.aoc.action}] [O: ${r.structured_data.aoc.object}] [C: ${r.structured_data.aoc.condition}]`}>
                              <span className="font-bold text-purple-700">AOC:</span> {r.structured_data.aoc.action || "-"} | {r.structured_data.aoc.object || "-"}
                            </div>
                          )}
                        </div>
                      )}
                      <button
                        onClick={() => analyzeImpact(r._id)}
                        className="mt-4 text-[10px] font-bold text-orange-600 hover:text-orange-700 flex items-center gap-1 uppercase tracking-widest border border-orange-200 p-1.5 px-3 rounded hover:bg-orange-100 transition-colors"
                      >
                        <Share2 size={12} /> Impact Analysis
                      </button>
                    </div>
                  </>
                )}
              </div>
            ))}
          </div>
        </div>
      </div>

      {showSimulateModal && (
        <SimulateImpactModal
          onClose={() => setShowSimulateModal(false)}
          simulateText={simulateText}
          setSimulateText={setSimulateText}
          simulateMode={simulateMode}
          setSimulateMode={setSimulateMode}
          targetReqId={targetReqId}
          setTargetReqId={setTargetReqId}
          simulateComponent={simulateComponent}
          setSimulateComponent={setSimulateComponent}
          requirements={requirements}
          handleSimulate={handleSimulate}
          isSimulating={isSimulating}
          simulateResult={simulateResult}
          threshold={threshold}
          selectedMethod={selectedMethod}
          alpha={alpha}
        />
      )}

      {showReportModal && (
        <AcademicReportModal
          onClose={() => setShowReportModal(false)}
          reportContent={reportContent}
        />
      )}
    </>
  );
};

export default ProjectDetails;
