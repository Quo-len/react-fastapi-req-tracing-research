import React from "react";
import { Zap, X, AlertCircle, ArrowRight, Layers, FileEdit } from "lucide-react";

export interface CandidateBreakdown {
  id: string;
  custom_id: string;
  text: string;
  component?: string;
  similarity_score: number;
  bert_score: number;
  struct_score: number;
  direct_ent: number;
  guard_link: number;
}

export interface SimulateResult {
  mode: "add" | "modify";
  target_requirement_id?: string;
  affected_count: number;
  reduction_percentage: number;
  total_requirements: number;
  affected_requirements: string[];
  candidates: CandidateBreakdown[];
}

interface SimulateImpactModalProps {
  onClose: () => void;
  simulateText: string;
  setSimulateText: (text: string) => void;
  simulateMode: "add" | "modify";
  setSimulateMode: (mode: "add" | "modify") => void;
  targetReqId: string;
  setTargetReqId: (id: string) => void;
  simulateComponent: string;
  setSimulateComponent: (comp: string) => void;
  requirements: any[];
  handleSimulate: () => void;
  isSimulating: boolean;
  simulateResult: SimulateResult | null;
  threshold: number;
  selectedMethod: string;
  alpha: number;
}

const SimulateImpactModal: React.FC<SimulateImpactModalProps> = ({
  onClose,
  simulateText,
  setSimulateText,
  simulateMode,
  setSimulateMode,
  targetReqId,
  setTargetReqId,
  simulateComponent,
  setSimulateComponent,
  requirements,
  handleSimulate,
  isSimulating,
  simulateResult,
  threshold,
  selectedMethod,
  alpha,
}) => {
  // Unique components in current project
  const availableComponents = React.useMemo(() => {
    const set = new Set<string>();
    requirements.forEach((r) => {
      if (r.component) set.add(r.component);
    });
    if (set.size === 0) {
      set.add("Загальні");
    }
    return Array.from(set);
  }, [requirements]);

  const handleSelectTargetReq = (reqId: string) => {
    setTargetReqId(reqId);
    const found = requirements.find((r) => (r.id || r._id) === reqId);
    if (found) {
      setSimulateText(found.text);
      setSimulateComponent(found.component || "Загальні");
    }
  };

  return (
    <div className="fixed inset-0 bg-black/50 z-50 flex justify-center items-center p-4">
      <div className="bg-white rounded-xl shadow-2xl w-full max-w-4xl max-h-[92vh] overflow-y-auto p-6 border border-gray-200">
        <div className="flex justify-between items-center mb-5 pb-3 border-b border-gray-100">
          <div>
            <h2 className="text-xl font-bold text-gray-900 flex items-center gap-2">
              <Zap className="text-purple-600" size={22} /> Моделювання впливу вимоги (Impact Analysis Simulator)
            </h2>
            <p className="text-xs text-gray-500 mt-0.5">
              Оцінка наслідків зміни або додавання вимоги на базі ядра {selectedMethod} (поріг: {threshold}, alpha: {alpha})
            </p>
          </div>
          <button
            onClick={onClose}
            className="text-gray-400 hover:text-gray-700 p-1.5 rounded-lg hover:bg-gray-100 transition-colors"
          >
            <X size={20} />
          </button>
        </div>

        <div className="space-y-5">
          {/* Mode Switcher */}
          <div className="grid grid-cols-2 gap-2 p-1 bg-gray-100 rounded-lg">
            <button
              type="button"
              onClick={() => {
                setSimulateMode("add");
                setTargetReqId("");
              }}
              className={`py-2 px-4 rounded-md text-sm font-semibold transition-all flex items-center justify-center gap-2 ${
                simulateMode === "add"
                  ? "bg-white text-purple-700 shadow-sm"
                  : "text-gray-600 hover:text-gray-900"
              }`}
            >
              <Zap size={16} /> Додавання нової вимоги (Add)
            </button>
            <button
              type="button"
              onClick={() => {
                setSimulateMode("modify");
                if (!targetReqId && requirements.length > 0) {
                  handleSelectTargetReq(requirements[0].id || requirements[0]._id);
                }
              }}
              className={`py-2 px-4 rounded-md text-sm font-semibold transition-all flex items-center justify-center gap-2 ${
                simulateMode === "modify"
                  ? "bg-white text-purple-700 shadow-sm"
                  : "text-gray-600 hover:text-gray-900"
              }`}
            >
              <FileEdit size={16} /> Зміна існуючої вимоги (Modify)
            </button>
          </div>

          {/* Mode-specific settings */}
          {simulateMode === "modify" && (
            <div className="p-4 bg-purple-50/60 rounded-lg border border-purple-100 space-y-3">
              <div>
                <label className="block text-xs font-bold text-purple-900 uppercase tracking-wide mb-1">
                  Оберіть існуючу вимогу для модифікації:
                </label>
                <select
                  className="w-full border border-purple-200 rounded-lg p-2 text-sm bg-white focus:ring-2 focus:ring-purple-500 outline-none"
                  value={targetReqId}
                  onChange={(e) => handleSelectTargetReq(e.target.value)}
                >
                  <option value="">-- Оберіть вимогу зі списку --</option>
                  {requirements.map((r) => {
                    const rid = r.id || r._id;
                    return (
                      <option key={rid} value={rid}>
                        [{r.custom_id}] {r.component ? `(${r.component}) ` : ""}{r.text.slice(0, 80)}...
                      </option>
                    );
                  })}
                </select>
              </div>
              <div className="flex items-center gap-2 text-xs text-purple-700 bg-white/80 p-2.5 rounded border border-purple-100">
                <AlertCircle size={15} className="shrink-0 text-purple-600" />
                <span>
                  <strong>Захист від самозв'язку:</strong> Обрана вимога автоматично виключається зі списку кандидатів, щоб не спотворювати оцінку впливу тривіальним збігом (S_ii = 1.0).
                </span>
              </div>
            </div>
          )}

          {/* Component selection */}
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            <div>
              <label className="block text-xs font-bold text-gray-700 uppercase tracking-wide mb-1">
                Компонент / Підсистема:
              </label>
              <div className="flex gap-2">
                <select
                  className="w-1/2 border border-gray-300 rounded-lg p-2 text-sm bg-white focus:ring-2 focus:ring-purple-500 outline-none"
                  value={availableComponents.includes(simulateComponent) ? simulateComponent : "custom"}
                  onChange={(e) => {
                    if (e.target.value !== "custom") {
                      setSimulateComponent(e.target.value);
                    }
                  }}
                >
                  {availableComponents.map((c) => (
                    <option key={c} value={c}>{c}</option>
                  ))}
                  <option value="custom">+ Інший компонент</option>
                </select>
                <input
                  type="text"
                  placeholder="Вкажіть компонент"
                  value={simulateComponent}
                  onChange={(e) => setSimulateComponent(e.target.value)}
                  className="w-1/2 border border-gray-300 rounded-lg p-2 text-sm bg-white focus:ring-2 focus:ring-purple-500 outline-none"
                />
              </div>
            </div>
            <div className="text-xs text-gray-500 flex items-center bg-gray-50 p-2.5 rounded-lg border border-gray-200">
              <Layers size={16} className="text-gray-400 mr-2 shrink-0" />
              Міжкомпонентний бар'єр b_ij послаблює шум між різними підсистемами, дозволяючи зв'язки лише за наявності сильного динамічного відношення (Sim &ge; 0.42).
            </div>
          </div>

          {/* Requirement Text */}
          <div>
            <label className="block text-xs font-bold text-gray-700 uppercase tracking-wide mb-1">
              {simulateMode === "modify" ? "Оновлений (модифікований) текст вимоги:" : "Текст нової драфт-вимоги:"}
            </label>
            <textarea
              className="w-full border border-gray-300 rounded-lg p-3 h-28 text-sm focus:ring-2 focus:ring-purple-500 outline-none font-sans"
              placeholder="Введіть текст вимоги для аналізу потенційного впливу..."
              value={simulateText}
              onChange={(e) => setSimulateText(e.target.value)}
            />
          </div>

          {/* Action button */}
          <button
            onClick={handleSimulate}
            disabled={isSimulating || !simulateText.trim() || (simulateMode === "modify" && !targetReqId)}
            className="w-full bg-purple-600 hover:bg-purple-700 disabled:bg-gray-300 text-white py-3 rounded-lg font-bold text-sm transition-all shadow hover:shadow-md flex items-center justify-center gap-2"
          >
            {isSimulating ? (
              <span>Виконується спрямований гібридний розрахунок...</span>
            ) : (
              <>
                <Zap size={16} />
                <span>
                  {simulateMode === "modify" ? "Розрахувати вплив модифікації" : "Розрахувати вплив нової вимоги"}
                </span>
              </>
            )}
          </button>

          {/* Results Display */}
          {simulateResult && (
            <div className="mt-5 p-5 bg-purple-50/50 rounded-xl border border-purple-200 space-y-4 animate-in fade-in">
              <div className="flex justify-between items-center">
                <h3 className="text-base font-bold text-purple-950 flex items-center gap-2">
                  <span>Результати аналізу впливу</span>
                  <span className="text-xs px-2 py-0.5 rounded-full font-bold bg-purple-200 text-purple-900 uppercase">
                    {simulateResult.mode === "modify" ? "Модифікація" : "Додавання"}
                  </span>
                </h3>
                <span className="text-xs text-gray-500">
                  Поріг: {threshold}, Alpha: {alpha}
                </span>
              </div>

              {/* KPI Cards */}
              <div className="grid grid-cols-3 gap-3">
                <div className="bg-white p-3 rounded-lg shadow-sm border border-purple-100 text-center">
                  <div className="text-2xl font-black text-purple-700">{simulateResult.affected_count}</div>
                  <div className="text-[11px] font-bold text-gray-500 uppercase mt-0.5">Потенційно зачеплені</div>
                </div>
                <div className="bg-white p-3 rounded-lg shadow-sm border border-purple-100 text-center">
                  <div className="text-2xl font-black text-emerald-600">{simulateResult.reduction_percentage}%</div>
                  <div className="text-[11px] font-bold text-gray-500 uppercase mt-0.5">Скорочення простору (SSR)</div>
                </div>
                <div className="bg-white p-3 rounded-lg shadow-sm border border-purple-100 text-center">
                  <div className="text-2xl font-black text-blue-700">{simulateResult.total_requirements}</div>
                  <div className="text-[11px] font-bold text-gray-500 uppercase mt-0.5">Вимог у базі проєкту</div>
                </div>
              </div>

              {/* Candidates Breakdown */}
              {simulateResult.candidates && simulateResult.candidates.length > 0 ? (
                <div className="space-y-2">
                  <h4 className="text-xs font-bold text-gray-700 uppercase tracking-wide">
                    Деталізація знайдених кандидатів ({simulateResult.candidates.length}):
                  </h4>
                  <div className="max-h-60 overflow-y-auto space-y-2 pr-1">
                    {simulateResult.candidates.map((cand) => (
                      <div
                        key={cand.id}
                        className="bg-white p-3 rounded-lg border border-purple-100 hover:border-purple-300 transition-all text-xs"
                      >
                        <div className="flex justify-between items-start mb-1.5">
                          <div className="flex items-center gap-2">
                            <span className="font-bold text-purple-900 bg-purple-100 px-1.5 py-0.5 rounded">
                              {cand.custom_id}
                            </span>
                            <span className="text-[10px] text-gray-600 bg-gray-100 px-1.5 py-0.5 rounded">
                              {cand.component || "Загальні"}
                            </span>
                          </div>
                          <div className="flex items-center gap-1 font-mono font-bold text-purple-700 bg-purple-50 px-2 py-0.5 rounded border border-purple-200">
                            <span>S = {cand.similarity_score.toFixed(3)}</span>
                          </div>
                        </div>
                        <p className="text-gray-700 line-clamp-2 mb-2 leading-relaxed">
                          {cand.text}
                        </p>
                        <div className="grid grid-cols-4 gap-1 text-[10px] bg-gray-50 p-1.5 rounded border border-gray-100">
                          <div>
                            <span className="text-gray-400">BERT: </span>
                            <span className="font-bold text-gray-800">{cand.bert_score.toFixed(3)}</span>
                          </div>
                          <div>
                            <span className="text-gray-400">AOC: </span>
                            <span className="font-bold text-gray-800">{cand.struct_score.toFixed(3)}</span>
                          </div>
                          <div>
                            <span className="text-gray-400">Об'єкт: </span>
                            <span className="font-bold text-gray-800">{cand.direct_ent.toFixed(3)}</span>
                          </div>
                          <div>
                            <span className="text-gray-400">Дія/Умова: </span>
                            <span className="font-bold text-gray-800">{cand.guard_link.toFixed(3)}</span>
                          </div>
                        </div>
                      </div>
                    ))}
                  </div>
                </div>
              ) : (
                <div className="bg-white p-4 rounded-lg border border-purple-100 text-center text-xs text-gray-600">
                  При заданому порозі залежних вимог не виявлено. Вимога ізольована або поріг занадто строгий.
                </div>
              )}

              <button
                onClick={onClose}
                className="w-full bg-white text-purple-700 border-2 border-purple-200 hover:border-purple-300 py-2 rounded-lg font-bold text-xs transition-colors flex items-center justify-center gap-1"
              >
                <span>Переглянути підсвічування на графі зв'язків</span>
                <ArrowRight size={14} />
              </button>
            </div>
          )}
        </div>
      </div>
    </div>
  );
};

export default SimulateImpactModal;
