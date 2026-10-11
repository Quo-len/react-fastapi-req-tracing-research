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
import { FlaskConical, TrendingUp, ShieldCheck, CheckCircle2 } from "lucide-react";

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

  const tfidfExp = data.find((d) => d.name === "TF-IDF");
  const bertExp = data.find((d) => d.name === "BERT");
  const hybridExp = data.find((d) => d.name.includes("Hybrid"));

  const gainOverTfidf =
    hybridExp && tfidfExp && tfidfExp.f1 > 0
      ? (((hybridExp.f1 - tfidfExp.f1) / tfidfExp.f1) * 100).toFixed(1)
      : null;

  const gainOverBert =
    hybridExp && bertExp && bertExp.f1 > 0
      ? (((hybridExp.f1 - bertExp.f1) / bertExp.f1) * 100).toFixed(1)
      : null;

  return (
    <div className="space-y-8 animate-in fade-in slide-in-from-bottom-4 duration-500">
      {hasGroundTruth && (
        <div className="bg-white p-6 rounded-xl shadow-sm border border-gray-100 mb-8 space-y-6">
          <div className="flex flex-col sm:flex-row justify-between items-start sm:items-center gap-2 pb-4 border-b border-gray-100">
            <div>
              <h3 className="text-xl font-black text-gray-900 flex items-center gap-2">
                <ShieldCheck className="text-emerald-600" size={24} />
                Наукова оцінка якості (Еталонна розмітка Ground Truth)
              </h3>
              <p className="text-xs text-gray-500 mt-0.5">
                Кількісні метрики за стандартом ДСТУ 3008:2015 на основі матриці невідповідностей
              </p>
            </div>
            <span className="bg-emerald-100 text-emerald-800 text-xs px-3 py-1 rounded-full font-bold uppercase tracking-wider flex items-center gap-1 shadow-2xs">
              <CheckCircle2 size={12} />
              Ground Truth активний
            </span>
          </div>

          {(gainOverTfidf || gainOverBert) && (
            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
              {gainOverTfidf && (
                <div className="bg-gradient-to-r from-blue-50 to-indigo-50 border border-blue-200 p-4 rounded-xl flex items-center gap-3">
                  <div className="p-2.5 bg-blue-600 text-white rounded-lg shadow-sm">
                    <TrendingUp size={20} />
                  </div>
                  <div>
                    <div className="text-xs font-bold text-blue-900 uppercase">
                      Відносний приріст F₁-міри над TF-IDF
                    </div>
                    <div className="text-2xl font-black text-blue-700">
                      +{gainOverTfidf}%
                    </div>
                    <div className="text-[11px] text-gray-600">
                      Гібридне структурування AOC знижує частку лексичного шуму
                    </div>
                  </div>
                </div>
              )}
              {gainOverBert && (
                <div className="bg-gradient-to-r from-purple-50 to-pink-50 border border-purple-200 p-4 rounded-xl flex items-center gap-3">
                  <div className="p-2.5 bg-purple-600 text-white rounded-lg shadow-sm">
                    <FlaskConical size={20} />
                  </div>
                  <div>
                    <div className="text-xs font-bold text-purple-900 uppercase">
                      Приріст якості над семантичним BERT
                    </div>
                    <div className="text-2xl font-black text-purple-700">
                      +{gainOverBert}%
                    </div>
                    <div className="text-[11px] text-gray-600">
                      Архітектурна фільтрація компонентів відсікає хибні міжмодульні зв'язки
                    </div>
                  </div>
                </div>
              )}
            </div>
          )}

          <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
            <div className="h-[320px] bg-gray-50/50 p-4 rounded-xl border border-gray-100">
              <h4 className="text-xs font-bold text-gray-700 mb-3 text-center uppercase tracking-wider">
                Порівняння збалансованої F₁-міри (%)
              </h4>
              <ResponsiveContainer width="100%" height="90%">
                <BarChart data={data}>
                  <CartesianGrid strokeDasharray="3 3" vertical={false} stroke="#e5e7eb" />
                  <XAxis dataKey="name" axisLine={false} tickLine={false} tick={{ fontSize: 11, fill: "#4b5563" }} />
                  <YAxis axisLine={false} tickLine={false} tick={{ fontSize: 11, fill: "#4b5563" }} domain={[0, 100]} />
                  <Tooltip contentStyle={{ borderRadius: "8px", border: "1px solid #e5e7eb", boxShadow: "0 4px 6px -1px rgb(0 0 0 / 0.1)" }} />
                  <Legend />
                  <Bar dataKey="f1" fill="#7c3aed" radius={[4, 4, 0, 0]} name="F₁-Score (%)" />
                </BarChart>
              </ResponsiveContainer>
            </div>

            <div className="h-[320px] bg-gray-50/50 p-4 rounded-xl border border-gray-100">
              <h4 className="text-xs font-bold text-gray-700 mb-3 text-center uppercase tracking-wider">
                Точність (Precision) vs Повнота (Recall) (%)
              </h4>
              <ResponsiveContainer width="100%" height="90%">
                <BarChart data={data}>
                  <CartesianGrid strokeDasharray="3 3" vertical={false} stroke="#e5e7eb" />
                  <XAxis dataKey="name" axisLine={false} tickLine={false} tick={{ fontSize: 11, fill: "#4b5563" }} />
                  <YAxis axisLine={false} tickLine={false} tick={{ fontSize: 11, fill: "#4b5563" }} domain={[0, 100]} />
                  <Tooltip contentStyle={{ borderRadius: "8px", border: "1px solid #e5e7eb", boxShadow: "0 4px 6px -1px rgb(0 0 0 / 0.1)" }} />
                  <Legend />
                  <Bar dataKey="precision" fill="#059669" radius={[4, 4, 0, 0]} name="Precision (%)" />
                  <Bar dataKey="recall" fill="#2563eb" radius={[4, 4, 0, 0]} name="Recall (%)" />
                </BarChart>
              </ResponsiveContainer>
            </div>
          </div>

          <div className="mt-8">
            <h4 className="text-sm font-bold text-gray-800 mb-3 uppercase tracking-wider">
              Аналіз елементів матриці невідповідностей (Confusion Matrix)
            </h4>
            <div className="overflow-x-auto rounded-lg border border-gray-200">
              <table className="w-full text-sm text-left text-gray-600">
                <thead className="text-xs text-gray-700 uppercase bg-gray-100/80">
                  <tr>
                    <th scope="col" className="px-5 py-3">Метод трасування</th>
                    <th scope="col" className="px-5 py-3 text-emerald-700 font-bold">TP (Істинні)</th>
                    <th scope="col" className="px-5 py-3 text-red-700 font-bold">FP (Хибні)</th>
                    <th scope="col" className="px-5 py-3 text-amber-700 font-bold">FN (Пропущені)</th>
                    <th scope="col" className="px-5 py-3 text-blue-700 font-bold">TN (Відхилені)</th>
                    <th scope="col" className="px-5 py-3 text-purple-700 font-bold">Рівень шуму (FDR)</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-gray-100">
                  {data.map((d, idx) => (
                    <tr key={idx} className="bg-white hover:bg-gray-50/80 transition-colors">
                      <th scope="row" className="px-5 py-3.5 font-bold text-gray-900 whitespace-nowrap">
                        {d.name} <span className="text-xs font-normal text-gray-500">(τ = {d.threshold})</span>
                      </th>
                      <td className="px-5 py-3.5 text-emerald-700 font-extrabold">{d.tp}</td>
                      <td className="px-5 py-3.5 text-red-700 font-extrabold">{d.fp}</td>
                      <td className="px-5 py-3.5 text-amber-700 font-extrabold">{d.fn}</td>
                      <td className="px-5 py-3.5 text-blue-700 font-extrabold">{d.tn}</td>
                      <td className="px-5 py-3.5 text-purple-700 font-bold">{d.fdr}%</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        </div>
      )}

      {!hasGroundTruth && (
        <div className="bg-amber-50 border border-amber-200 p-5 rounded-xl text-amber-800 text-sm flex items-start gap-3">
          <FlaskConical className="text-amber-600 shrink-0 mt-0.5" size={20} />
          <div>
            <strong>Режим відносного порівняння активний.</strong>
            <p className="text-xs text-amber-700 mt-1">
              Для обчислення повноти, точності та матриці помилок додайте еталонні зв'язки або створіть проєкт на базі еталонного бенчмарку Dataset-M зі сторінки проєктів.
            </p>
          </div>
        </div>
      )}

      <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
        <div className="bg-white p-6 rounded-xl shadow-sm border border-gray-100">
          <h3 className="text-base font-bold mb-4 text-gray-800 flex items-center justify-between">
            <span>Знайдені зв'язки-кандидати</span>
            <span className="text-xs font-normal text-gray-500">кількість пар</span>
          </h3>
          <div className="h-[280px]">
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
                  name="Знайдено зв'язків"
                />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>

        <div className="bg-white p-6 rounded-xl shadow-sm border border-gray-100">
          <h3 className="text-base font-bold mb-4 text-gray-800 flex items-center justify-between">
            <span>Обчислювальна швидкодія ядра</span>
            <span className="text-xs font-normal text-gray-500">секунди</span>
          </h3>
          <div className="h-[280px]">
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
                  dot={{ r: 5 }}
                  name="Час виконання (с)"
                />
              </LineChart>
            </ResponsiveContainer>
          </div>
        </div>
      </div>

      <div className="bg-slate-900 text-white p-6 rounded-xl shadow-lg border border-slate-800">
        <h3 className="text-lg font-bold mb-2 flex items-center gap-2">
          <FlaskConical size={20} className="text-blue-400" />
          Науковий висновок за результатами експериментів
        </h3>
        <p className="text-slate-300 text-sm leading-relaxed">
          Згідно з отриманими даними досліджується компроміс між повнотою та точністю (Precision-Recall trade-off). Гібридні методи на базі семантичних трансформерів та лінгвістичної структури AOC демонструють вищу стабільність F₁-міри за рахунок фільтрації лексичного шуму при збереженні контекстної зв'язності. Низька латентність структурних методів підтверджує їхню придатність для потокового аналізу впливу змін у реальному часі.
        </p>
      </div>
    </div>
  );
};

export default ResearchDashboard;
