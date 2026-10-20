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
import { Card, Button, Badge, Select } from "../components/ui";

const ProjectDetails: React.FC = () => {
  const { id } = useParams<{ id: string }>();
  const [project, setProject] = useState<any>(null);
  const [requirements, setRequirements] = useState<any[]>([]);
  const [tracingRuns, setTracingRuns] = useState<any[]>([]);
  const [links, setLinks] = useState<any[]>([]);
  const [previewLinks, setPreviewLinks] = useState<any[] | null>(null);
  const [selectedMethod, setSelectedMethod] = useState("TF-IDF");
  const [threshold, setThreshold] = useState(0.1);
  const [alpha, setAlpha] = useState(0.6);
  const [view, setView] = useState<"graph" | "matrix" | "stats" | "research">(
    "graph",
  );

  const viewLabels: Record<string, string> = {
    graph: "Граф зв'язків",
    matrix: "Матриця трасування",
    stats: "Історія запусків",
    research: "Метрики",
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
      return `Traceability matrix, dependency graph, and tracing runs for project ${project.name}.`;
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

  const [groundTruthCount, setGroundTruthCount] = useState<number>(0);
  const [isLoadingPreset, setIsLoadingPreset] = useState(false);

  const [showAddForm, setShowAddForm] = useState(false);
  const [newReqText, setNewReqText] = useState("");
  const [newReqCustomId, setNewReqCustomId] = useState("");
  const [newReqComponent, setNewReqComponent] = useState("Загальні");
  const [newReqCategory, setNewReqCategory] = useState("Functional");

  const [selectedReqs, setSelectedReqs] = useState<Set<string>>(new Set());
  const [selectedRuns, setSelectedRuns] = useState<Set<string>>(new Set());

  const [showSimulateModal, setShowSimulateModal] = useState(false);
  const [simulateMode, setSimulateMode] = useState<"add" | "modify">("add");
  const [targetReqId, setTargetReqId] = useState("");
  const [simulateComponent, setSimulateComponent] = useState("Загальні");
  const [simulateText, setSimulateText] = useState("");
  const [simulateResult, setSimulateResult] = useState<any>(null);
  const [isSimulating, setIsSimulating] = useState(false);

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
      const e = await tracingApi.getTracingRuns(id!);
      const l = await tracingApi.getLinks(id!);
      
      let gtCount = 0;
      try {
        const gt = await projectApi.getGroundTruth(id!);
        gtCount = gt.data.count || 0;
      } catch {
        gtCount = 0;
      }
      setGroundTruthCount(gtCount);
      
      const normReqs = (r.data || []).map((item: any) => {
        let parsedStruct = item.structured_data;
        if (typeof parsedStruct === "string") {
          try {
            parsedStruct = JSON.parse(parsedStruct);
          } catch {
            parsedStruct = null;
          }
        }
        return {
          ...item,
          _id: item.id || item._id,
          id: item.id || item._id,
          component: item.component || "Загальні",
          structured_data: parsedStruct,
        };
      });
      const normRuns = (e.data || []).map((item: any) => ({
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
      setTracingRuns(normRuns);
      setLinks(normLinks);
      setSelectedReqs(new Set());
      setSelectedRuns(new Set());
    } catch (err) {
      console.error(err);
    }
  };

  const handleLoadPreset = async (presetName: string) => {
    if (requirements.length > 0) {
      if (
        !window.confirm(
          `Завантаження еталонного бенчмарку (${presetName}) замінить поточні вимоги та зв'язки в проєкті. Продовжити?`,
        )
      ) {
        return;
      }
    }
    setIsLoadingPreset(true);
    try {
      const res = await projectApi.loadPreset(id!, presetName, true);
      alert(res.data.message || "Еталонний набір успішно завантажено!");
      await fetchData();
      setView("stats");
    } catch (err: any) {
      alert("Помилка завантаження пресету: " + (err.response?.data?.detail || err.message));
    } finally {
      setIsLoadingPreset(false);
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


  const handleRunTracing = async () => {
    try {
      const response = await tracingApi.runTracing(id!, {
        method: selectedMethod,
        threshold,
        alpha,
      });
      setPreviewLinks(response.data.links || []);
      const e = await tracingApi.getTracingRuns(id!);
      setTracingRuns(e.data);
      alert("Tracing completed! Results are shown in preview mode (yellow).");
    } catch (err) {
      alert("Tracing execution error");
    }
  };

  const handleApplyTracingRun = async (runId: string) => {
    try {
      await tracingApi.applyTracingRun(id!, runId);
      setPreviewLinks(null);
      alert("Tracing run links successfully applied to the project!");
      fetchData();
    } catch (err) {
      alert("Failed to apply tracing run");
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

  const handleDeleteRunsBatch = async () => {
    if (window.confirm(`Delete ${selectedRuns.size} selected tracing runs?`)) {
      try {
        await tracingApi.deleteTracingRunsBatch(id!, Array.from(selectedRuns));
        fetchData();
      } catch (err) {
        alert("Error deleting tracing runs");
      }
    }
  };

  const handleDeleteAllTracingRuns = async () => {
    if (
      window.confirm(
        "Are you sure you want to delete ALL tracing runs and their results? This will not affect current project links.",
      )
    ) {
      try {
        await tracingApi.deleteAllTracingRuns(id!);
        fetchData();
      } catch (err) {
        alert("Error deleting tracing runs");
      }
    }
  };

  const toggleRunSelect = (runId: string) => {
    const newSelection = new Set(selectedRuns);
    if (newSelection.has(runId)) {
      newSelection.delete(runId);
    } else {
      newSelection.add(runId);
    }
    setSelectedRuns(newSelection);
  };

  const handleUpload = async () => {
    if (!uploadFile) return;
    try {
      const res = await projectApi.uploadArtifacts(id!, uploadFile);
      setUploadFile(null);
      alert(res.data.message || "Файл успішно завантажено!");
      fetchData();
    } catch (err: any) {
      alert("Помилка завантаження: " + (err.response?.data?.detail || err.message || "Upload failed"));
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

  const handleDeleteTracingRun = async (runId: string) => {
    if (window.confirm("Delete this tracing run and all its results?")) {
      try {
        await tracingApi.deleteTracingRun(id!, runId);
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
        <Card className="flex flex-col md:flex-row justify-between items-start">
          <div className="flex-1">
            <h1 className="text-3xl font-bold text-gray-900">
              {project.name}
            </h1>
            <p className="text-gray-500 mt-1 max-w-2xl">
              {project.description || "No description"}
            </p>
          </div>
          <div className="flex gap-2">
            {previewLinks && (
              <Button
                variant="warning"
                onClick={() => setPreviewLinks(null)}
                icon={<X size={18} />}
                className="mt-4 md:mt-0"
              >
                Скасувати перегляд
              </Button>
            )}
          </div>
        </Card>

        <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
          <div className="lg:col-span-2 space-y-6">
            <Card padding="sm">
              <div className="flex gap-4 mb-4 border-b overflow-x-auto scrollbar-hide justify-between items-center">
                <div className="flex gap-4">
                  <button
                    onClick={() => setView("graph")}
                    className={`pb-2 px-4 flex items-center gap-2 whitespace-nowrap transition-all cursor-pointer ${view === "graph" ? "border-b-2 border-blue-600 text-blue-600 font-bold" : "text-gray-500 hover:text-gray-700"}`}
                  >
                    <Share2 size={18} /> Граф
                  </button>
                  <button
                    onClick={() => setView("matrix")}
                    className={`pb-2 px-4 flex items-center gap-2 whitespace-nowrap transition-all cursor-pointer ${view === "matrix" ? "border-b-2 border-blue-600 text-blue-600 font-bold" : "text-gray-500 hover:text-gray-700"}`}
                  >
                    <TableIcon size={18} /> Матриця
                  </button>
                  <button
                    onClick={() => setView("stats")}
                    className={`pb-2 px-4 flex items-center gap-2 whitespace-nowrap transition-all cursor-pointer ${view === "stats" ? "border-b-2 border-blue-600 text-blue-600 font-bold" : "text-gray-500 hover:text-gray-700"}`}
                  >
                    <BarChart2 size={18} /> Історія запусків
                  </button>
                  <button
                    onClick={() => setView("research")}
                    className={`pb-2 px-4 flex items-center gap-2 whitespace-nowrap transition-all cursor-pointer ${view === "research" ? "border-b-2 border-blue-600 text-blue-600 font-bold" : "text-gray-500 hover:text-gray-700"}`}
                  >
                    <Zap size={18} /> Метрики
                  </button>
                </div>

                <div className="pb-2 flex gap-2">
                  {view === "stats" && selectedRuns.size > 0 && (
                    <Button
                      variant="danger"
                      size="sm"
                      onClick={handleDeleteRunsBatch}
                      icon={<Trash2 size={14} />}
                    >
                      Delete selected ({selectedRuns.size})
                    </Button>
                  )}
                  {view === "stats" && tracingRuns.length > 0 && (
                    <Button
                      variant="danger"
                      size="sm"
                      onClick={handleDeleteAllTracingRuns}
                      icon={<Trash2 size={14} />}
                      title="Delete all tracing runs"
                    >
                      Delete all tracing runs
                    </Button>
                  )}
                  {impactIds.length > 0 && (
                    <Button
                      variant="secondary"
                      size="sm"
                      onClick={() => setImpactIds([])}
                    >
                      Clear Impact View
                    </Button>
                  )}
                  {links.length > 0 && (
                    <Button
                      variant="danger"
                      size="sm"
                      onClick={handleDeleteAllLinks}
                      icon={<Trash2 size={14} />}
                      title="Delete all links"
                    >
                      Delete all links
                    </Button>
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
                  <div className="space-y-4">
                    {groundTruthCount > 0 ? (
                      <div className="bg-emerald-50 border border-emerald-200 rounded-lg p-3 text-xs text-emerald-900 flex items-center justify-between">
                        <span className="font-medium">
                          ✓ <strong>Еталонний набір активний:</strong> у базі {groundTruthCount} зв'язків Ground Truth. Точність (P), Повнота (R), F₁-міра та Шум (FDR) розраховані верифіковано.
                        </span>
                        <Badge variant="success" pill>Ground Truth: {groundTruthCount}</Badge>
                      </div>
                    ) : (
                      <div className="bg-amber-50 border border-amber-200 rounded-lg p-3 text-xs text-amber-900 flex items-center justify-between">
                        <span>
                          <strong>Еталонний набір не підключено:</strong> зв'язки розраховуються алгоритмічно. Для обчислення наукових метрик (F₁, P, R, FDR) завантажте Dataset-M або імпортуйте розмічений JSON-бенчмарк.
                        </span>
                        <Badge variant="warning" pill>Без розмітки</Badge>
                      </div>
                    )}
                    <div className="overflow-x-auto">
                      <table className="min-w-full divide-y divide-gray-200 text-xs">
                        <thead className="bg-gray-50">
                          <tr>
                            <th className="px-3 py-2.5 text-left font-medium text-gray-500 uppercase tracking-wider w-8">
                              <Check size={14} />
                            </th>
                            <th className="px-3 py-2.5 text-left font-bold text-gray-700 uppercase tracking-wider">
                              Метод
                            </th>
                            <th className="px-3 py-2.5 text-center font-medium text-gray-500 uppercase tracking-wider">
                              Поріг (τ)
                            </th>
                            <th className="px-3 py-2.5 text-center font-medium text-gray-500 uppercase tracking-wider">
                              Alpha (α)
                            </th>
                            <th className="px-3 py-2.5 text-center font-medium text-gray-500 uppercase tracking-wider">
                              Точність (P)
                            </th>
                            <th className="px-3 py-2.5 text-center font-medium text-gray-500 uppercase tracking-wider">
                              Повнота (R)
                            </th>
                            <th className="px-3 py-2.5 text-center font-bold text-purple-700 uppercase tracking-wider">
                              F₁-міра
                            </th>
                            <th className="px-3 py-2.5 text-center font-medium text-gray-500 uppercase tracking-wider">
                              Шум (FDR)
                            </th>
                            <th className="px-3 py-2.5 text-center font-medium text-gray-500 uppercase tracking-wider">
                              TP / FP / FN
                            </th>
                            <th className="px-3 py-2.5 text-center font-medium text-gray-500 uppercase tracking-wider">
                              Час (с)
                            </th>
                            <th className="px-3 py-2.5 text-center font-medium text-gray-500 uppercase tracking-wider">
                              Зв'язків
                            </th>
                            <th className="px-3 py-2.5 text-right font-medium text-gray-500 uppercase tracking-wider">
                              Дії
                            </th>
                          </tr>
                        </thead>
                        <tbody className="bg-white divide-y divide-gray-200">
                          {tracingRuns.map((e) => (
                            <tr
                              key={e._id}
                              className={`hover:bg-gray-50 group transition-colors ${
                                selectedRuns.has(e._id) ? "bg-blue-50/50" : ""
                              }`}
                            >
                              <td className="px-3 py-2">
                                <input
                                  type="checkbox"
                                  checked={selectedRuns.has(e._id)}
                                  onChange={() => toggleRunSelect(e._id)}
                                  className="w-4 h-4 rounded border-gray-300 text-blue-600 focus:ring-blue-500 cursor-pointer"
                                />
                              </td>
                              <td className="px-3 py-2 font-bold text-gray-900 whitespace-nowrap">
                                {e.method}
                              </td>
                              <td className="px-3 py-2 text-center text-gray-600 font-mono">
                                {e.threshold}
                              </td>
                              <td className="px-3 py-2 text-center text-gray-600 font-mono">
                                {e.alpha !== null && e.alpha !== undefined ? e.alpha : "—"}
                              </td>
                              <td className="px-3 py-2 text-center font-mono">
                                {e.precision !== null && e.precision !== undefined ? (
                                  <span className="font-semibold text-emerald-700">
                                    {(e.precision * 100).toFixed(1)}%
                                  </span>
                                ) : (
                                  <span className="text-gray-400">—</span>
                                )}
                              </td>
                              <td className="px-3 py-2 text-center font-mono">
                                {e.recall !== null && e.recall !== undefined ? (
                                  <span className="font-semibold text-blue-700">
                                    {(e.recall * 100).toFixed(1)}%
                                  </span>
                                ) : (
                                  <span className="text-gray-400">—</span>
                                )}
                              </td>
                              <td className="px-3 py-2 text-center font-mono">
                                {e.f1 !== null && e.f1 !== undefined ? (
                                  <span className="inline-block px-2 py-0.5 rounded font-black text-xs bg-purple-100 text-purple-900 border border-purple-200">
                                    {e.f1.toFixed(3)}
                                  </span>
                                ) : (
                                  <span className="text-gray-400">—</span>
                                )}
                              </td>
                              <td className="px-3 py-2 text-center font-mono">
                                {e.fdr !== null && e.fdr !== undefined ? (
                                  <span className="text-amber-800">
                                    {(e.fdr * 100).toFixed(1)}%
                                  </span>
                                ) : (
                                  <span className="text-gray-400">—</span>
                                )}
                              </td>
                              <td className="px-3 py-2 text-center font-mono text-[11px] text-gray-500">
                                {e.tp !== null && e.tp !== undefined ? (
                                  `${e.tp} / ${e.fp} / ${e.fn}`
                                ) : (
                                  "—"
                                )}
                              </td>
                              <td className="px-3 py-2 text-center text-gray-500 font-mono">
                                {e.execution_time.toFixed(3)}
                              </td>
                              <td className="px-3 py-2 text-center">
                                <span className="bg-gray-100 px-2 py-0.5 rounded-full text-xs font-bold text-gray-700">
                                  {e.link_count}
                                </span>
                              </td>
                              <td className="px-3 py-2 text-right">
                                <div className="flex justify-end gap-1.5">
                                  <button
                                    onClick={async () => {
                                      const response = await tracingApi.getLinks(id!, e._id);
                                      setPreviewLinks(response.data);
                                      setView("graph");
                                    }}
                                    className="p-1 px-2 text-xs bg-yellow-50 text-yellow-700 rounded hover:bg-yellow-100 font-medium transition cursor-pointer"
                                    title="View links on graph"
                                  >
                                    Граф
                                  </button>
                                  <button
                                    onClick={() => handleApplyTracingRun(e._id)}
                                    className="p-1 px-2 text-xs bg-blue-50 text-blue-600 rounded hover:bg-blue-100 font-medium transition cursor-pointer"
                                    title="Make these links permanent"
                                  >
                                    Застосувати
                                  </button>
                                  <button
                                    onClick={() => handleDeleteTracingRun(e._id)}
                                    className="p-1 text-gray-400 hover:text-red-600 transition cursor-pointer"
                                    title="Delete run"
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
                  </div>
                )}
                {view === "research" && (
                  <ResearchDashboard tracingRuns={tracingRuns} />
                )}
              </div>
            </Card>
          </div>

          <div className="space-y-6">
            <Card>
              <div className="flex justify-between items-center mb-3">
                <h2 className="text-xl font-bold flex items-center gap-2 text-gray-800">
                  <Upload size={20} /> Імпорт даних
                </h2>
                <Badge variant={groundTruthCount > 0 ? "success" : "warning"} pill>
                  {groundTruthCount > 0 ? `GT: ${groundTruthCount}` : "Без GT"}
                </Badge>
              </div>

              <div className="border-2 border-dashed border-gray-200 rounded-lg p-4 text-center hover:border-blue-400 transition-colors cursor-pointer relative bg-gray-50/50">
                <input
                  type="file"
                  accept=".json,.txt,.md"
                  onChange={(e) =>
                    setUploadFile(e.target.files ? e.target.files[0] : null)
                  }
                  className="absolute inset-0 w-full h-full opacity-0 cursor-pointer"
                />
                <div className="flex flex-col items-center">
                  <Upload className="text-blue-600 mb-2" size={28} />
                  <p className="text-sm font-semibold text-gray-800">
                    {uploadFile ? uploadFile.name : "Оберіть файл (.json, .txt, .md)"}
                  </p>
                  <p className="text-xs text-gray-400 mt-1">
                    JSON-бенчмарк або текстова специфікація
                  </p>
                </div>
              </div>

              <Button
                variant="primary"
                onClick={handleUpload}
                disabled={!uploadFile}
                className="mt-3 w-full"
              >
                Обробити та завантажити файл
              </Button>

              <div className="mt-4 pt-3 border-t border-gray-100 space-y-2">
                <div className="flex justify-between items-center">
                  <span className="text-xs font-bold text-gray-500 uppercase tracking-wide">
                    Еталонні бенчмарки (1 клік):
                  </span>
                  {isLoadingPreset && (
                    <span className="text-xs text-blue-600 animate-pulse">Завантаження...</span>
                  )}
                </div>
                <div className="grid grid-cols-1 gap-1.5">
                  <button
                    type="button"
                    onClick={() => handleLoadPreset("dataset_m")}
                    disabled={isLoadingPreset}
                    className="w-full text-left p-2 rounded-lg border border-blue-200 bg-blue-50/60 hover:bg-blue-100 text-blue-900 transition flex items-center justify-between cursor-pointer disabled:opacity-50"
                  >
                    <div>
                      <div className="font-bold text-xs">Dataset-M (Головний бенчмарк)</div>
                      <div className="text-[10px] text-blue-700">60 вимог, 4 модулі, 110 GT зв'язків</div>
                    </div>
                    <Badge variant="blue" pill>Табл. 4.1</Badge>
                  </button>

                  <button
                    type="button"
                    onClick={() => handleLoadPreset("dataset_s")}
                    disabled={isLoadingPreset}
                    className="w-full text-left p-2 rounded-lg border border-gray-200 bg-gray-50 hover:bg-gray-100 text-gray-800 transition flex items-center justify-between cursor-pointer disabled:opacity-50"
                  >
                    <div>
                      <div className="font-medium text-xs">Dataset-S (Експрес-набір)</div>
                      <div className="text-[10px] text-gray-500">20 вимог, швидкий тест</div>
                    </div>
                    <Badge variant="default" pill>20 reqs</Badge>
                  </button>

                  <button
                    type="button"
                    onClick={() => handleLoadPreset("dataset_l")}
                    disabled={isLoadingPreset}
                    className="w-full text-left p-2 rounded-lg border border-gray-200 bg-gray-50 hover:bg-gray-100 text-gray-800 transition flex items-center justify-between cursor-pointer disabled:opacity-50"
                  >
                    <div>
                      <div className="font-medium text-xs">Dataset-L (Стрес-тест)</div>
                      <div className="text-[10px] text-gray-500">300 вимог, 44 850 пар O(N²)</div>
                    </div>
                    <Badge variant="default" pill>300 reqs</Badge>
                  </button>
                </div>
              </div>
            </Card>

            <Card>
              <h2 className="text-xl font-bold mb-4 flex items-center gap-2 text-gray-800">
                <Zap size={20} /> Scientific Control
              </h2>
              <div className="space-y-4">
                <Select
                  label="Tracing Algorithm"
                  value={selectedMethod}
                  onChange={(e) => setSelectedMethod(e.target.value)}
                >
                  <option value="TF-IDF">TF-IDF analysis</option>
                  <option value="BERT">BERT (Transformer)</option>
                  <option value="Structural (AOC)">Structural (AOC)</option>
                  <option value="Structural (RAE)">Structural (RAE)</option>
                  <option value="Hybrid (BERT+AOC)">
                    Hybrid (Semantic+Struct)
                  </option>
                </Select>
                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-1 flex justify-between items-center">
                    <span>Threshold</span>
                    <input
                      type="number"
                      step="0.01"
                      value={threshold}
                      onChange={(e) => setThreshold(parseFloat(e.target.value))}
                      className="w-20 border rounded p-1 text-center font-bold"
                    />
                  </label>
                  <input
                    type="range"
                    step="0.01"
                    min="0"
                    max="1"
                    value={threshold}
                    onChange={(e) => setThreshold(parseFloat(e.target.value))}
                    className="w-full cursor-pointer"
                  />
                </div>
                {selectedMethod === "Hybrid (BERT+AOC)" && (
                  <div>
                    <label className="block text-sm font-medium text-gray-700 mb-1 flex justify-between items-center">
                      <span>Alpha (Semantic vs Structural)</span>
                      <input
                        type="number"
                        step="0.01"
                        value={alpha}
                        onChange={(e) => setAlpha(parseFloat(e.target.value))}
                        className="w-20 border rounded p-1 text-center font-bold"
                      />
                    </label>
                    <input
                      type="range"
                      step="0.01"
                      min="0"
                      max="1"
                      value={alpha}
                      onChange={(e) => setAlpha(parseFloat(e.target.value))}
                      className="w-full cursor-pointer"
                    />
                  </div>
                )}
                <div className="grid grid-cols-2 gap-2">
                  <Button
                    variant="success"
                    onClick={handleRunTracing}
                  >
                    Run Single
                  </Button>
                  <Button
                    variant="primary"
                    onClick={handleBatchRun}
                    isLoading={isBatchRunning}
                  >
                    Batch Run
                  </Button>
                  <button
                    onClick={() => {
                      setShowSimulateModal(true);
                      setSimulateResult(null);
                    }}
                    className="col-span-2 bg-purple-600 text-white p-2 rounded-lg font-bold hover:bg-purple-700 transition shadow-sm cursor-pointer"
                  >
                    Simulate New Requirement Impact
                  </button>
                </div>
              </div>
            </Card>
          </div>
        </div>

        <Card>
          <div className="flex justify-between items-center mb-6">
            <h2 className="text-xl font-bold text-gray-800 flex items-center gap-2">
              <span>Requirement Base</span>
              <Badge variant="default" pill>
                {requirements.length}
              </Badge>
            </h2>
            <div className="flex gap-2">
              {selectedReqs.size > 0 && (
                <Button
                  variant="danger"
                  size="sm"
                  onClick={handleDeleteSelected}
                  icon={<Trash2 size={16} />}
                >
                  Delete selected ({selectedReqs.size})
                </Button>
              )}
              {requirements.length > 0 && (
                <Button
                  variant="danger"
                  size="sm"
                  onClick={handleDeleteAllRequirements}
                  icon={<Trash2 size={16} />}
                  title="Delete all requirements"
                >
                  Delete All
                </Button>
              )}
              <Button
                variant="secondary"
                size="sm"
                onClick={() => setShowAddForm(!showAddForm)}
                icon={<Plus size={16} />}
              >
                Add Manually
              </Button>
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
                          <Badge variant="success" pill className="text-[9px] px-1.5 py-0.5">
                            {r.component || "Загальні"}
                          </Badge>
                          <Badge
                            variant={r.category === "Non-functional" ? "purple" : "blue"}
                            pill
                            className="text-[9px] px-1.5 py-0.5 uppercase"
                          >
                            {r.category}
                          </Badge>
                        </div>
                      </div>
                      <div className="text-[10px] text-gray-400 mb-2">
                        Priority: {r.priority} | v{r.version}
                      </div>
                      <div className="text-sm text-gray-700 leading-relaxed line-clamp-3 group-hover:line-clamp-none">
                        {r.text}
                      </div>
                      {r.structured_data && (
                        <div className="mt-2.5 space-y-1.5 pt-2 border-t border-gray-100 text-[11px]">
                          {r.structured_data.aoc && (
                            <div className="bg-purple-50/70 p-1.5 rounded border border-purple-100/80">
                              <div className="font-bold text-[10px] text-purple-900 mb-0.5 uppercase tracking-wider">
                                Псевдодинамічна структура AOC:
                              </div>
                              <div className="grid grid-cols-1 gap-0.5 text-gray-700">
                                <div><span className="font-semibold text-purple-800">Дія (act):</span> {r.structured_data.aoc.action || "—"}</div>
                                <div><span className="font-semibold text-purple-800">Об'єкт (obj):</span> {r.structured_data.aoc.object || "—"}</div>
                                {r.structured_data.aoc.condition && (
                                  <div><span className="font-semibold text-purple-800">Умова (cond):</span> {r.structured_data.aoc.condition}</div>
                                )}
                              </div>
                            </div>
                          )}
                          {r.structured_data.rae && (
                            <div className="bg-blue-50/60 p-1.5 rounded border border-blue-100/80">
                              <div className="font-bold text-[10px] text-blue-900 mb-0.5 uppercase tracking-wider">
                                Рольова структура RAE:
                              </div>
                              <div className="grid grid-cols-1 gap-0.5 text-gray-700">
                                <div><span className="font-semibold text-blue-800">Роль:</span> {r.structured_data.rae.role || "—"}</div>
                                <div><span className="font-semibold text-blue-800">Дія:</span> {r.structured_data.rae.action || "—"}</div>
                                <div><span className="font-semibold text-blue-800">Сутність:</span> {r.structured_data.rae.entity || "—"}</div>
                              </div>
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
        </Card>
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

    </>
  );
};

export default ProjectDetails;
