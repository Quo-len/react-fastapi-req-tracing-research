// Числа результатів для слайдів – із key_numbers.json фінального знімка. З того самого знімка
// згенеровано таблиці записки (verify_audit.py звіряє їх із part-4.md), тож слайди не розходяться з текстом.
// Файл оновлює server/experiments/run_all.py (render_audit.py); тут нічого не перераховується.
const fs = require("fs");
const path = require("path");

const FILE = path.resolve(__dirname, "../../../server/experiments/results/final/key_numbers.json");
const K = JSON.parse(fs.readFileSync(FILE, "utf8"));

// «0,471» → 0.471; «−0,164» → -0.164 (для діаграм).
function toNum(s) {
  const v = Number(String(s).replace("−", "-").replace(",", "."));
  if (!Number.isFinite(v)) throw new Error(`Не число в key_numbers.json: ${s}`);
  return v;
}
// «3,374» → «3,4» (для нотаток доповідача, які читаються вголос).
const round1 = (s) => toNum(s).toFixed(1).replace(".", ",");

// «5 із 5, кандидатів 31, IR 100,0, SSR 48,3, P 16,1» → { found, total, candidates, IR, SSR, P }.
function impact(scenario, method) {
  const s = K["Вплив"][scenario][method];
  const m = /^(\d+) із (\d+), кандидатів (\d+), IR ([\d,]+), SSR ([\d,]+), P ([\d,]+)$/.exec(s);
  if (!m) throw new Error(`Невідомий формат рядка впливу ${scenario}/${method}: ${s}`);
  return { found: m[1], total: m[2], candidates: m[3], IR: m[4], SSR: m[5], P: m[6] };
}

module.exports = { K, toNum, round1, impact };
