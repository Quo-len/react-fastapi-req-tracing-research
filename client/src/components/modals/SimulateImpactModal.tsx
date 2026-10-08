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
          <h2 className="text-2xl font-bold text-gray-800 flex items-center gap-2">
            <Zap className="text-purple-600" /> What-If Requirement Simulator
          </h2>
          <button onClick={onClose} className="text-gray-500 hover:text-gray-800">
            <X size={24} />
          </button>
        </div>
        
        <div className="space-y-4">
          <div>
            <label className="block text-sm font-bold text-gray-700 mb-2">Draft Requirement Text:</label>
            <textarea
              className="w-full border-2 border-purple-100 rounded-lg p-3 h-32 focus:ring-2 focus:ring-purple-500 outline-none"
              placeholder="Enter the draft requirement you want to simulate..."
              value={simulateText}
              onChange={(e) => setSimulateText(e.target.value)}
            />
          </div>
          
          <button
            onClick={handleSimulate}
            disabled={isSimulating || !simulateText.trim()}
            className="w-full bg-purple-600 hover:bg-purple-700 disabled:bg-gray-300 text-white py-3 rounded-lg font-bold text-lg transition-colors"
          >
            {isSimulating ? "Running Hybrid Simulation..." : "Simulate Impact"}
          </button>
          
          {simulateResult && (
            <div className="mt-6 p-6 bg-purple-50 rounded-xl border border-purple-100 animate-in fade-in">
              <h3 className="text-lg font-bold text-purple-900 mb-4">Simulation Results</h3>
              
              <div className="grid grid-cols-2 gap-4 mb-4">
                <div className="bg-white p-4 rounded-lg shadow-sm border border-purple-100 text-center">
                  <div className="text-3xl font-black text-purple-600">{simulateResult.affected_count}</div>
                  <div className="text-sm font-bold text-gray-500 uppercase">Affected Candidates</div>
                </div>
                <div className="bg-white p-4 rounded-lg shadow-sm border border-purple-100 text-center">
                  <div className="text-3xl font-black text-green-600">{simulateResult.reduction_percentage}%</div>
                  <div className="text-sm font-bold text-gray-500 uppercase">Search Space Reduction</div>
                </div>
              </div>
              
              <p className="text-sm text-purple-800 bg-white p-3 rounded-lg border border-purple-100">
                By simulating this requirement using the current Tracing Algorithm constraints (Threshold: {threshold}{selectedMethod === "Hybrid (BERT+AOC)" && `, Alpha: ${alpha}`}), the system automatically reduces the manual verification search space by <strong>{simulateResult.reduction_percentage}%</strong>. The {simulateResult.affected_count} affected candidates have been highlighted in the Graph view.
              </p>
              
              <button
                onClick={onClose}
                className="mt-4 w-full bg-white text-purple-700 border-2 border-purple-200 hover:border-purple-300 py-2 rounded-lg font-bold transition-colors"
              >
                View Highlights on Graph
              </button>
            </div>
          )}
        </div>
      </div>
    </div>
  );
};

export default SimulateImpactModal;
