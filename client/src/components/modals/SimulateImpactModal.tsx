import React from "react";
import { Zap, X } from "lucide-react";

interface SimulateResult {
  affected_count: number;
  reduction_percentage: number;
}

interface SimulateImpactModalProps {
  onClose: () => void;
  simulateText: string;
  setSimulateText: (text: string) => void;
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
  handleSimulate,
  isSimulating,
  simulateResult,
  threshold,
  selectedMethod,
  alpha,
}) => {
  return (
    <div className="fixed inset-0 bg-black/50 z-50 flex justify-center items-center p-4">
      <div className="bg-white rounded-xl shadow-xl w-full max-w-2xl max-h-[90vh] overflow-y-auto p-6">
        <div className="flex justify-between items-center mb-6">
          <h2 className="text-2xl font-black text-gray-800 flex items-center gap-2">
            <Zap className="text-purple-600" /> Симуляція впливу змін (What-If Requirement Simulator)
          </h2>
          <button onClick={onClose} className="text-gray-500 hover:text-gray-800">
            <X size={24} />
          </button>
        </div>
        
        <div className="space-y-4">
          <div>
            <label className="block text-sm font-bold text-gray-700 mb-2">Текст нової вимоги для оцінювання впливу:</label>
            <textarea
              className="w-full border-2 border-purple-100 rounded-lg p-3 h-32 focus:ring-2 focus:ring-purple-500 outline-none text-sm"
              placeholder="Введіть проєкт вимоги, наприклад: Система повинна вимагати двофакторну автентифікацію перед експортом звіту..."
              value={simulateText}
              onChange={(e) => setSimulateText(e.target.value)}
            />
          </div>
          
          <button
            onClick={handleSimulate}
            disabled={isSimulating || !simulateText.trim()}
            className="w-full bg-purple-600 hover:bg-purple-700 disabled:bg-gray-300 text-white py-3 rounded-lg font-bold text-base transition-colors shadow-sm"
          >
            {isSimulating ? "Виконується гібридна симуляція впливу..." : "Запустити аналіз впливу нової вимоги"}
          </button>
          
          {simulateResult && (
            <div className="mt-6 p-6 bg-purple-50/70 rounded-xl border border-purple-100 animate-in fade-in space-y-4">
              <h3 className="text-lg font-bold text-purple-900">Результати моделювання впливу</h3>
              
              <div className="grid grid-cols-2 gap-4">
                <div className="bg-white p-4 rounded-lg shadow-sm border border-purple-100 text-center">
                  <div className="text-3xl font-black text-purple-600">{simulateResult.affected_count}</div>
                  <div className="text-xs font-bold text-gray-500 uppercase mt-1">Потенційно зачеплені вимоги</div>
                </div>
                <div className="bg-white p-4 rounded-lg shadow-sm border border-purple-100 text-center">
                  <div className="text-3xl font-black text-emerald-600">{simulateResult.reduction_percentage}%</div>
                  <div className="text-xs font-bold text-gray-500 uppercase mt-1">Скорочення простору пошуку (SSR)</div>
                </div>
              </div>
              
              <p className="text-xs text-purple-900 bg-white p-3.5 rounded-lg border border-purple-100 leading-relaxed">
                За поточних обмежень алгоритму трасування (Поріг τ = {threshold}{selectedMethod === "Hybrid (BERT+AOC)" && `, Баланс α = ${alpha}`}) середовище автоматично скорочує обсяг ручної експертної перевірки на <strong>{simulateResult.reduction_percentage}%</strong>. Усі {simulateResult.affected_count} вимог-кандидатів підсвічено помаранчевим кольором у графі залежностей.
              </p>
              
              <button
                onClick={onClose}
                className="w-full bg-white text-purple-700 border-2 border-purple-200 hover:border-purple-300 py-2.5 rounded-lg font-bold text-sm transition-colors shadow-2xs"
              >
                Переглянути виділені вершини на графі
              </button>
            </div>
          )}
        </div>
      </div>
    </div>
  );
};

export default SimulateImpactModal;
