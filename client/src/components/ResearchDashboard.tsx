import React from "react";
import {
  BarChart,
  Bar,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  Legend,
  ResponsiveContainer,
  LineChart,
  Line,
} from "recharts";
import { Info, CheckCircle2, AlertTriangle } from "lucide-react";

interface ResearchDashboardProps {
  tracingRuns: any[];
}

const ResearchDashboard: React.FC<ResearchDashboardProps> = ({
  tracingRuns,
}) => {
  const data = tracingRuns.map((e) => {
    const hasPrecision = e.precision !== null && e.precision !== undefined;
    const hasRecall = e.recall !== null && e.recall !== undefined;
    const hasF1 = e.f1 !== null && e.f1 !== undefined;
    const hasFdr = e.fdr !== null && e.fdr !== undefined;

    return {
      name: e.method,
      links: e.link_count,
      time: parseFloat(e.execution_time.toFixed(4)),
      threshold: e.threshold,
      precision: hasPrecision ? parseFloat((e.precision * 100).toFixed(1)) : null,
      recall: hasRecall ? parseFloat((e.recall * 100).toFixed(1)) : null,
      f1: hasF1 ? parseFloat((e.f1 * 100).toFixed(1)) : null,
      fdr: hasFdr ? parseFloat((e.fdr * 100).toFixed(1)) : null,
      tp: e.tp ?? null,
      fp: e.fp ?? null,
      fn: e.fn ?? null,
      tn: e.tn ?? null,
      evaluated: hasPrecision,
    };
  });

  const hasGroundTruth = data.some((d) => d.evaluated);

  return (
    <div className="space-y-8 animate-in fade-in slide-in-from-bottom-4 duration-500">
      {/* Ground truth banner */}
      {!hasGroundTruth ? (
        <div className="bg-amber-50 border border-amber-200 rounded-xl p-4 text-amber-900 text-sm flex items-start gap-3 shadow-sm">
          <AlertTriangle className="text-amber-600 shrink-0 mt-0.5" size={18} />
          <div>
            <div className="font-bold text-amber-950 mb-0.5">
              Експертна розмітка (Ground Truth) для проєкту не зафіксована
            </div>
            <p className="text-xs text-amber-800 leading-relaxed">
              Метрики точності (Precision, Recall, F1, FDR) позначені як <em>«не оцінено»</em>, оскільки в проєкті відсутні затверджені ручні еталонні зв'язки. Для активації наукового розрахунку метрик додайте верифіковані зв'язки вручну або імпортуйте калібрований бенчмарк.
            </p>
          </div>
        </div>
      ) : (
        <div className="bg-white p-6 rounded-xl shadow-sm border border-gray-100 mb-8">
          <div className="flex justify-between items-center mb-6">
            <h3 className="text-xl font-bold text-gray-800 flex items-center gap-2">
              <CheckCircle2 className="text-emerald-600" size={20} />
              Наукова оцінка точності (Ground Truth активний)
            </h3>
            <span className="bg-emerald-100 text-emerald-800 text-xs px-2.5 py-1 rounded-full font-bold uppercase tracking-wider">
              Метрики розраховано
            </span>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
            <div className="h-[300px]">
              <h4 className="text-sm font-bold text-gray-600 mb-2 text-center">F1-Score Порівняння (%)</h4>
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={data.filter((d) => d.evaluated)}>
                  <CartesianGrid strokeDasharray="3 3" vertical={false} stroke="#f0f0f0" />
                  <XAxis dataKey="name" axisLine={false} tickLine={false} tick={{ fontSize: 11 }} />
                  <YAxis axisLine={false} tickLine={false} tick={{ fontSize: 11 }} domain={[0, 100]} />
                  <Tooltip contentStyle={{ borderRadius: "8px", border: "none", boxShadow: "0 4px 6px -1px rgb(0 0 0 / 0.1)" }} />
                  <Legend />
                  <Bar dataKey="f1" fill="#8b5cf6" radius={[4, 4, 0, 0]} name="F1-Score (%)" />
                </BarChart>
              </ResponsiveContainer>
            </div>

            <div className="h-[300px]">
              <h4 className="text-sm font-bold text-gray-600 mb-2 text-center">Precision проти Recall (%)</h4>
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={data.filter((d) => d.evaluated)}>
                  <CartesianGrid strokeDasharray="3 3" vertical={false} stroke="#f0f0f0" />
                  <XAxis dataKey="name" axisLine={false} tickLine={false} tick={{ fontSize: 11 }} />
                  <YAxis axisLine={false} tickLine={false} tick={{ fontSize: 11 }} domain={[0, 100]} />
                  <Tooltip contentStyle={{ borderRadius: "8px", border: "none", boxShadow: "0 4px 6px -1px rgb(0 0 0 / 0.1)" }} />
                  <Legend />
                  <Bar dataKey="precision" fill="#10b981" radius={[4, 4, 0, 0]} name="Precision (%)" />
                  <Bar dataKey="recall" fill="#3b82f6" radius={[4, 4, 0, 0]} name="Recall (%)" />
                </BarChart>
              </ResponsiveContainer>
            </div>
          </div>

          {/* Table with Precision, Recall, F1, FDR */}
          <div className="mt-8">
            <h4 className="text-sm font-bold text-gray-700 mb-3">Зведена таблиця наукових показників</h4>
            <div className="overflow-x-auto">
              <table className="w-full text-xs text-left text-gray-600 border border-gray-200 rounded-lg">
                <thead className="bg-gray-50 text-gray-700 uppercase font-bold border-b border-gray-200">
                  <tr>
                    <th className="px-4 py-2.5">Метод</th>
                    <th className="px-4 py-2.5">Поріг $\tau$</th>
                    <th className="px-4 py-2.5">Зв'язків</th>
                    <th className="px-4 py-2.5 text-emerald-700">Precision</th>
                    <th className="px-4 py-2.5 text-blue-700">Recall</th>
                    <th className="px-4 py-2.5 text-purple-700">F1-Score</th>
                    <th className="px-4 py-2.5 text-amber-700">FDR (Шум)</th>
                    <th className="px-4 py-2.5">TP / FP / FN</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-gray-100">
                  {data.map((d, idx) => (
                    <tr key={idx} className="hover:bg-gray-50">
                      <td className="px-4 py-2 font-semibold text-gray-900">{d.name}</td>
                      <td className="px-4 py-2 font-mono">{d.threshold}</td>
                      <td className="px-4 py-2 font-bold">{d.links}</td>
                      <td className="px-4 py-2 font-mono font-bold text-emerald-700">
                        {d.precision !== null ? `${d.precision}%` : <span className="text-gray-400 font-normal italic">не оцінено</span>}
                      </td>
                      <td className="px-4 py-2 font-mono font-bold text-blue-700">
                        {d.recall !== null ? `${d.recall}%` : <span className="text-gray-400 font-normal italic">не оцінено</span>}
                      </td>
                      <td className="px-4 py-2 font-mono font-bold text-purple-700">
                        {d.f1 !== null ? `${d.f1}%` : <span className="text-gray-400 font-normal italic">не оцінено</span>}
                      </td>
                      <td className="px-4 py-2 font-mono font-bold text-amber-700">
                        {d.fdr !== null ? `${d.fdr}%` : <span className="text-gray-400 font-normal italic">не оцінено</span>}
                      </td>
                      <td className="px-4 py-2 font-mono text-[11px]">
                        {d.tp !== null ? `${d.tp} / ${d.fp} / ${d.fn}` : "-"}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        </div>
      )}

      {/* Links & Time Comparison */}
      <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
        <div className="bg-white p-6 rounded-xl shadow-sm border border-gray-100">
          <h3 className="text-lg font-bold mb-4 text-gray-800">
            Кількість знайдених зв'язків
          </h3>
          <div className="h-[300px]">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={data}>
                <CartesianGrid
                  strokeDasharray="3 3"
                  vertical={false}
                  stroke="#f0f0f0"
                />
                <XAxis
                  dataKey="name"
                  axisLine={false}
                  tickLine={false}
                  tick={{ fontSize: 11 }}
                />
                <YAxis
                  axisLine={false}
                  tickLine={false}
                  tick={{ fontSize: 11 }}
                />
                <Tooltip
                  contentStyle={{
                    borderRadius: "8px",
                    border: "none",
                    boxShadow: "0 4px 6px -1px rgb(0 0 0 / 0.1)",
                  }}
                />
                <Legend />
                <Bar
                  dataKey="links"
                  fill="#f59e0b"
                  radius={[4, 4, 0, 0]}
                  name="Кількість зв'язків"
                />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>

        <div className="bg-white p-6 rounded-xl shadow-sm border border-gray-100">
          <h3 className="text-lg font-bold mb-4 text-gray-800">
            Обчислювальні витрати часу (Execution Time)
          </h3>
          <div className="h-[300px]">
            <ResponsiveContainer width="100%" height="100%">
              <LineChart data={data}>
                <CartesianGrid
                  strokeDasharray="3 3"
                  vertical={false}
                  stroke="#f0f0f0"
                />
                <XAxis
                  dataKey="name"
                  axisLine={false}
                  tickLine={false}
                  tick={{ fontSize: 11 }}
                />
                <YAxis
                  axisLine={false}
                  tickLine={false}
                  tick={{ fontSize: 11 }}
                />
                <Tooltip
                  contentStyle={{
                    borderRadius: "8px",
                    border: "none",
                    boxShadow: "0 4px 6px -1px rgb(0 0 0 / 0.1)",
                  }}
                />
                <Legend />
                <Line
                  type="monotone"
                  dataKey="time"
                  stroke="#ef4444"
                  strokeWidth={3}
                  dot={{ r: 6 }}
                  name="Час (секунди)"
                />
              </LineChart>
            </ResponsiveContainer>
          </div>
        </div>
      </div>

      <div className="bg-blue-900 text-white p-6 rounded-xl shadow-lg">
        <h3 className="text-base font-bold mb-2 flex items-center gap-2">
          <Info size={18} /> Науковий аналіз результатів
        </h3>
        <p className="text-blue-100 text-xs leading-relaxed">
          На основі збережених результатів запусків трасування вимог аналізується компроміс між повнотою та точністю (Precision-Recall). Гібридні семантично-структурні моделі поєднують BERT та лінгвістичну типізацію (AOC/RAE), що дозволяє фільтрувати лексичний шум за рахунок міжкомпонентного бар'єра та узгодження дієслівно-іменникових компонентів.
        </p>
      </div>
    </div>
  );
};

export default ResearchDashboard;
