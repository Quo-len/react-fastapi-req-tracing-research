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

interface ResearchDashboardProps {
  experiments: any[];
}

const ResearchDashboard: React.FC<ResearchDashboardProps> = ({
  experiments,
}) => {
  const data = experiments.map((e) => ({
    name: e.method,
    links: e.link_count,
    time: parseFloat(e.execution_time.toFixed(4)),
    threshold: e.threshold,
    precision: e.precision ? parseFloat((e.precision * 100).toFixed(1)) : 0,
    recall: e.recall ? parseFloat((e.recall * 100).toFixed(1)) : 0,
    f1: e.f1 ? parseFloat((e.f1 * 100).toFixed(1)) : 0,
    fdr: e.fdr ? parseFloat((e.fdr * 100).toFixed(1)) : 0,
    tp: e.tp || 0,
    fp: e.fp || 0,
    fn: e.fn || 0,
    tn: e.tn || 0,
  }));

  const hasGroundTruth = data.some((d) => d.f1 > 0);

  return (
    <div className="space-y-8 animate-in fade-in slide-in-from-bottom-4 duration-500">
      {hasGroundTruth && (
        <div className="bg-white p-6 rounded-xl shadow-sm border border-gray-100 mb-8">
          <div className="flex justify-between items-center mb-6">
            <h3 className="text-xl font-bold text-gray-800">
              Scientific Evaluation (Ground Truth Active)
            </h3>
            <span className="bg-green-100 text-green-800 text-xs px-2 py-1 rounded-full font-bold uppercase tracking-wider">
              Metrics Available
            </span>
          </div>
          
          <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
            <div className="h-[300px]">
              <h4 className="text-sm font-bold text-gray-600 mb-2 text-center">F1-Score Comparison (%)</h4>
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={data}>
                  <CartesianGrid strokeDasharray="3 3" vertical={false} stroke="#f0f0f0" />
                  <XAxis dataKey="name" axisLine={false} tickLine={false} tick={{ fontSize: 11 }} />
                  <YAxis axisLine={false} tickLine={false} tick={{ fontSize: 11 }} domain={[0, 100]} />
                  <Tooltip contentStyle={{ borderRadius: "8px", border: "none", boxShadow: "0 4px 6px -1px rgb(0 0 0 / 0.1)" }} />
                  <Legend />
                  <Bar dataKey="f1" fill="#8b5cf6" radius={[4, 4, 0, 0]} name="F1-Score" />
                </BarChart>
              </ResponsiveContainer>
            </div>

            <div className="h-[300px]">
              <h4 className="text-sm font-bold text-gray-600 mb-2 text-center">Precision vs Recall (%)</h4>
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={data}>
                  <CartesianGrid strokeDasharray="3 3" vertical={false} stroke="#f0f0f0" />
                  <XAxis dataKey="name" axisLine={false} tickLine={false} tick={{ fontSize: 11 }} />
                  <YAxis axisLine={false} tickLine={false} tick={{ fontSize: 11 }} domain={[0, 100]} />
                  <Tooltip contentStyle={{ borderRadius: "8px", border: "none", boxShadow: "0 4px 6px -1px rgb(0 0 0 / 0.1)" }} />
                  <Legend />
                  <Bar dataKey="precision" fill="#10b981" radius={[4, 4, 0, 0]} name="Precision" />
                  <Bar dataKey="recall" fill="#3b82f6" radius={[4, 4, 0, 0]} name="Recall" />
                </BarChart>
              </ResponsiveContainer>
            </div>
          </div>

          <div className="mt-8">
            <h4 className="text-sm font-bold text-gray-600 mb-4">Confusion Matrix Analysis</h4>
            <div className="overflow-x-auto">
              <table className="w-full text-sm text-left text-gray-500">
                <thead className="text-xs text-gray-700 uppercase bg-gray-50 rounded-t-lg">
                  <tr>
                    <th scope="col" className="px-6 py-3">Method</th>
                    <th scope="col" className="px-6 py-3 text-green-600">True Positives (TP)</th>
                    <th scope="col" className="px-6 py-3 text-red-600">False Positives (FP)</th>
                    <th scope="col" className="px-6 py-3 text-yellow-600">False Negatives (FN)</th>
                    <th scope="col" className="px-6 py-3 text-blue-600">True Negatives (TN)</th>
                  </tr>
                </thead>
                <tbody>
                  {data.map((d, idx) => (
                    <tr key={idx} className="bg-white border-b hover:bg-gray-50">
                      <th scope="row" className="px-6 py-4 font-medium text-gray-900 whitespace-nowrap">
                        {d.name} (T={d.threshold})
                      </th>
                      <td className="px-6 py-4 text-green-600 font-bold">{d.tp}</td>
                      <td className="px-6 py-4 text-red-600 font-bold">{d.fp}</td>
                      <td className="px-6 py-4 text-yellow-600 font-bold">{d.fn}</td>
                      <td className="px-6 py-4 text-blue-600 font-bold">{d.tn}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        </div>
      )}

      <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
        <div className="bg-white p-6 rounded-xl shadow-sm border border-gray-100">
          <h3 className="text-lg font-bold mb-4 text-gray-800">
            Method Comparison: Links Found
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
                  name="Number of Links"
                />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>

        <div className="bg-white p-6 rounded-xl shadow-sm border border-gray-100">
          <h3 className="text-lg font-bold mb-4 text-gray-800">
            Computational Efficiency (Execution Time)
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
                  name="Time (seconds)"
                />
              </LineChart>
            </ResponsiveContainer>
          </div>
        </div>
      </div>

      <div className="bg-blue-900 text-white p-6 rounded-xl shadow-lg">
        <h3 className="text-xl font-bold mb-2">Scientific Observation</h3>
        <p className="text-blue-100 text-sm leading-relaxed">
          Based on the collected data, you can analyze the "Precision-Recall"
          trade-off. Hybrid methods (Semantic + Structural) typically show
          higher accuracy (F1-score) by filtering out lexical noise while maintaining
          semantic context. Lower execution time in Structural methods
          highlights their suitability for real-time impact analysis in large
          projects.
        </p>
      </div>
    </div>
  );
};

export default ResearchDashboard;
