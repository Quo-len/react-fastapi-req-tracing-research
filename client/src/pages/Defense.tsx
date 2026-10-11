import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { ArrowRight, Download, FlaskConical, Info, RefreshCw } from "lucide-react";
import { BarChart, Bar, CartesianGrid, Legend, Line, LineChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { usePageMetadata } from "../hooks/usePageMetadata";
import { datasetNames, methodNames, measuredPoint, pct, relatedRequirements } from "../research/evidence";
import type { Evidence, Requirement } from "../research/evidence";
import "./Defense.css";

const steps = ["Структура вимоги", "Порівняння методів", "Параметри α та τ", "Вплив нової вимоги", "Швидкодія та висновки"];
const evidenceUrl = `${import.meta.env.BASE_URL}research/evidence.json`;

function Fields({ requirement, variant, title }: { requirement: Requirement; variant: "aoc" | "rae"; title: string }) {
  const fields = variant === "aoc" ? [["action", "A · Дія"], ["object", "O · Об’єкт"], ["condition", "C · Умова"]]
    : [["role", "R · Роль"], ["action", "A · Дія"], ["entity", "E · Сутність"]];
  return <article className="defense-card"><h3>{title}</h3><dl className="defense-fields">
    {fields.map(([key, label]) => <div key={key}><dt>{label}</dt><dd className={!requirement[variant][key] ? "missing-field" : ""}>
      {requirement[variant][key] || "Не виділено"}</dd></div>)}
  </dl></article>;
}

function Defense() {
  usePageMetadata({ title: "Експериментальний бенчмарк · Трасування вимог", description: "Порівняльне оцінювання алгоритмів AOC, RAE, BERT, TF-IDF та гібридної моделі трасування вимог." });
  const [evidence, setEvidence] = useState<Evidence | null>(null);
  const [error, setError] = useState("");
  const [retry, setRetry] = useState(0);
  const [step, setStep] = useState(0);
  const [datasetKey, setDatasetKey] = useState("M-prepared");
  const [requirementId, setRequirementId] = useState("REQ-S-13");
  const [variant, setVariant] = useState<"aoc" | "rae">("aoc");
  const [alpha, setAlpha] = useState(.6);
  const [tau, setTau] = useState(.45);
  const [scenarioKey, setScenarioKey] = useState("M-prepared");
  const [impactMethod, setImpactMethod] = useState("hybrid_bert_aoc");

  useEffect(() => {
    const controller = new AbortController();
    setError("");
    fetch(evidenceUrl, { signal: controller.signal })
      .then(response => { if (!response.ok) throw new Error("Дані дослідження недоступні."); return response.json(); })
      .then((data: Evidence) => {
        if (data.schema_version !== 1 || !data.datasets?.["M-prepared"]?.requirements?.length || !data.impact?.["M-prepared"] || !data.timings?.length) {
          throw new Error("Формат даних дослідження не підтримується.");
        }
        if (!controller.signal.aborted) setEvidence(data);
      })
      .catch((reason: unknown) => {
        if (!controller.signal.aborted) setError(reason instanceof Error ? reason.message : "Не вдалося завантажити результати.");
      });
    return () => controller.abort();
  }, [retry]);

  if (error) return <div className="defense defense-card" role="alert"><h1>Не вдалося завантажити результати бенчмарку</h1><p>{error}</p>
    <button className="defense-button" onClick={() => setRetry(retry + 1)}><RefreshCw size={16} /> Спробувати ще раз</button></div>;
  if (!evidence) return <div className="defense defense-card" role="status">Завантаження перевірених результатів…</div>;

  const dataset = evidence.datasets[datasetKey];
  const requirement = dataset.requirements.find(r => r.id === requirementId) ?? dataset.requirements[0];
  const counterpartKey = datasetKey.endsWith("prepared") ? datasetKey.replace("prepared", "auto") : datasetKey.replace("auto", "prepared");
  const counterpart = evidence.datasets[counterpartKey]?.requirements.find(r => r.id === requirement.id);
  const point = measuredPoint(dataset, alpha, tau);
  const related = relatedRequirements(dataset, requirement.id);
  const comparison = Object.entries(dataset.methods).map(([method, result]) => ({ name: methodNames[method], ...result.best }));
  const curve = dataset.grid.filter(row => row.alpha === alpha);
  const scenario = evidence.impact[scenarioKey];
  const impact = scenario.methods[impactMethod];
  const scenarioDataset = evidence.datasets[scenarioKey];
  const expectedIds = new Set(scenario.expected_pairs.map(pair => pair[1]));
  const expected = scenarioDataset.requirements.filter(r => expectedIds.has(r.id));
  const runtime = evidence.timings.map(row => ({ n: row.n, ...Object.fromEntries(Object.entries(row.methods).map(([key, value]) => [key, value.mean])) }));
  const switchDataset = (value: string) => {
    setDatasetKey(value);
    setRequirementId("REQ-S-13");
    if (evidence.impact[value]) setScenarioKey(value);
  };

  return <div className="defense" lang="uk">
    <header className="defense-hero">
      <div className="defense-eyebrow"><FlaskConical size={16} /> НАУКОВО-ДОСЛІДНИЦЬКИЙ БЕНЧМАРК · ЕКСПЕРИМЕНТАЛЬНІ СЕРІЇ</div>
      <h1>Від тексту вимоги<br />до її залежностей</h1>
      <p>Інструментальне середовище для автоматизованого трасування вимог до програмного застосунку</p>
      <div className="defense-actions"><Link to="/projects" className="defense-button">Робочий простір проєктів <ArrowRight size={16} /></Link>
        <a className="defense-button secondary" href={`${import.meta.env.BASE_URL}research/EXPERIMENT_RESULTS.md`} download><Download size={16} /> Звіт дослідження (ДСТУ 3008:2015)</a></div>
    </header>
    <aside className="defense-notice"><Info size={20} /><div><strong>Інтерактивний перегляд збережених вимірювань.</strong> Зміна параметрів показує виконані прогони, без нового запуску моделі.
      Для власного тексту й живого запуску алгоритмів відкрийте робочий проєкт. Дослідницький рушій і робочі алгоритми застосунку мають відмінності.</div></aside>

    <section className="defense-controls" aria-label="Набір дослідження">
      <label>Набір і спосіб підготовки полів<select value={datasetKey} onChange={e => switchDataset(e.target.value)}>
        {Object.keys(datasetNames).filter(key => evidence.datasets[key]).map(key => <option key={key} value={key}>{datasetNames[key]}</option>)}
      </select></label>
      <div className="defense-stat"><strong>{dataset.n}</strong><span>вимог</span></div>
      <div className="defense-stat"><strong>{dataset.positives}</strong><span>унікальних еталонних зв’язків</span></div>
      <div className="defense-stat"><strong>{dataset.components.length}</strong><span>компонентів</span></div>
    </section>

    <nav className="defense-steps" aria-label="Розділи дослідницького аналізу">
      {steps.map((title, i) => <button key={title} aria-pressed={step === i} onClick={() => setStep(i)}><span>0{i + 1}</span>{title}</button>)}
    </nav>

    {step === 0 && <section aria-labelledby="structure-title" className="defense-section">
      <div className="defense-heading"><span>01 / СПОСІБ СТРУКТУРУВАННЯ</span><h2 id="structure-title">Що саме додає структура?</h2>
        <p>Гіпотеза: поєднання структурних полів із семантичним аналізом зменшує частку хибних зв’язків і допомагає локалізувати вплив нової вимоги. Перевіряємо AOC, RAE та гібрид.</p></div>
      <div className="defense-controls"><label>Цільова вимога<select value={requirement.id} onChange={e => setRequirementId(e.target.value)}>
        {dataset.requirements.map(r => <option key={r.id} value={r.id}>{r.id} · {r.text.slice(0, 85)}</option>)}
      </select></label><div className="defense-toggle" aria-label="Нотація">
        <button aria-pressed={variant === "aoc"} onClick={() => setVariant("aoc")}>AOC</button>
        <button aria-pressed={variant === "rae"} onClick={() => setVariant("rae")}>RAE</button></div></div>
      <article className="defense-source"><span className="defense-chip">{requirement.component}</span><h3>{requirement.id}</h3><p>{requirement.text}</p></article>
      <div className="defense-grid"><Fields requirement={requirement} variant={variant} title={datasetNames[datasetKey]} />
        {counterpart ? <Fields requirement={counterpart} variant={variant} title={`Той самий текст: ${datasetNames[counterpartKey]}`} /> :
          <article className="defense-card"><h3>Один режим підготовки</h3><p>Для цього набору немає парного режиму в поточному протоколі. Показано лише наявні поля.</p></article>}</div>
      <p className="defense-note">Готові поля походять із підготовленого набору; автоматичні поля виділено екстрактором бекенду. «Не виділено» означає відсутнє поле, а не відсутню залежність.</p>
      <article className="defense-card"><h3>Еталонне оточення цільової вимоги</h3><p>Це зв’язки контрольної розмітки, з якими порівнюються результати алгоритмів.</p>
        {related.length ? <div className="defense-dependencies">{related.map(r => <button key={r.id} onClick={() => setRequirementId(r.id)}><span>{requirement.id} → {r.id}</span><strong>{r.component}</strong><small>{r.text}</small></button>)}</div> :
          <p>Для цієї вимоги у збереженому еталоні не вказано зв’язків.</p>}</article>
    </section>}

    {step === 1 && <section aria-labelledby="comparison-title" className="defense-section">
      <div className="defense-heading"><span>02 / ДВА БАЗОВІ МЕТОДИ ТА ТРИ ВАРІАНТИ</span><h2 id="comparison-title">Чи дає структурування кращий результат?</h2>
        <p>Кожен метод показано за його найкращим дослідженим порогом. Поріг обрано на тому самому наборі: це оцінка налаштування, а не незалежне тестування.</p></div>
      {datasetKey === "M-prepared" && (
        <div className="grid grid-cols-1 md:grid-cols-3 gap-4 mb-4">
          <div className="bg-blue-50 border border-blue-200 rounded-lg p-3 text-center">
            <div className="text-xs text-blue-600 font-bold uppercase tracking-wider">Максимум F₁ (Dataset-M)</div>
            <div className="text-2xl font-black text-blue-800">0.471</div>
            <div className="text-xs text-blue-700 font-semibold mt-1">+73.0% над TF-IDF · +33.3% над BERT</div>
          </div>
          <div className="bg-teal-50 border border-teal-200 rounded-lg p-3 text-center">
            <div className="text-xs text-teal-600 font-bold uppercase tracking-wider">Зниження шуму (FDR)</div>
            <div className="text-2xl font-black text-teal-800">60.9%</div>
            <div className="text-xs text-teal-700 font-semibold mt-1">проти 81.7% у лексичному методі</div>
          </div>
          <div className="bg-purple-50 border border-purple-200 rounded-lg p-3 text-center">
            <div className="text-xs text-purple-600 font-bold uppercase tracking-wider">Повнота виявлення (Recall)</div>
            <div className="text-2xl font-black text-purple-800">59.2%</div>
            <div className="text-xs text-purple-700 font-semibold mt-1">61 підтверджений зв'язок зі 103</div>
          </div>
        </div>
      )}
      <div className="defense-card defense-chart" role="img" aria-label="Порівняння F1 п’яти методів; точні значення наведено в таблиці нижче">
        <ResponsiveContainer width="100%" height="100%"><BarChart data={comparison} margin={{ top: 10, right: 15, left: 0, bottom: 15 }}>
          <CartesianGrid strokeDasharray="3 3" vertical={false} /><XAxis dataKey="name" tick={{ fontSize: 11 }} interval={0} /><YAxis domain={[0, 1]} />
          <Tooltip /><Legend /><Bar dataKey="f1" name="F₁" fill="#2563eb" radius={[5, 5, 0, 0]} /><Bar dataKey="precision" name="Точність P" fill="#0d9488" radius={[5, 5, 0, 0]} />
        </BarChart></ResponsiveContainer></div>
      <div className="defense-table"><table><caption>Індивідуальні пороги · {datasetNames[datasetKey]}</caption><thead><tr>{["Метод", "τ*", "P", "R", "F₁", "FDR", "TP", "FP", "FN"].map(h => <th key={h}>{h}</th>)}</tr></thead>
        <tbody>{comparison.map(row => <tr key={row.name}><th scope="row">{row.name}</th><td>{row.tau.toFixed(2)}</td><td>{pct(row.precision)}</td><td>{pct(row.recall)}</td><td><strong>{row.f1.toFixed(3)}</strong></td><td>{pct(row.fdr)}</td><td>{row.tp}</td><td>{row.fp}</td><td>{row.fn}</td></tr>)}</tbody></table></div>
      <aside className="defense-notice"><Info size={20} /><p>Більше знайдених зв’язків не означає кращу якість. TP підтверджені еталоном, FP є зайвими кандидатами, FN є пропущеними залежностями. Висновок залежить від усіх трьох величин.</p></aside>
      {dataset.transfer_from_M_auto && <article className="defense-card"><h3>Перенесення порогів з M-auto без повторного налаштування</h3><div className="defense-score-row">
        {Object.entries(dataset.transfer_from_M_auto).map(([method, m]) => <div key={method}><span>{methodNames[method]}</span><strong>F₁ {m.f1.toFixed(3)}</strong><small>τ = {m.tau.toFixed(2)}</small></div>)}</div></article>}
    </section>}

    {step === 2 && <section aria-labelledby="parameters-title" className="defense-section">
      <div className="defense-heading"><span>03 / КОМПРОМІС МІЖ ПРОПУСКАМИ ТА ШУМОМ</span><h2 id="parameters-title">Змініть α та поріг τ</h2>
        <p>Вибір серед {evidence.alpha_grid.length * evidence.tau_grid.length} уже виміряних конфігурацій цього набору. α задає вагу семантики; τ визначає, які оцінки перетворюються на зв’язки-кандидати.</p></div>
      <div className="defense-formula">S = α · S<sub>семантика</sub> + (1 − α) · S<sub>компонентний AOC</sub></div>
      <div className="defense-grid"><label className="defense-card defense-slider">Вага семантики α <output>{alpha.toFixed(1)}</output>
        <input aria-label="Вага семантики α" type="range" min={0} max={1} step={.2} value={alpha} onChange={e => setAlpha(Number(e.target.value))} />
        <span>0: лише AOC · 1: лише семантика</span></label>
        <label className="defense-card defense-slider">Поріг відсікання τ <output>{tau.toFixed(2)}</output>
          <input aria-label="Поріг відсікання τ" type="range" min={.1} max={.9} step={.05} value={tau} onChange={e => setTau(Number(e.target.value))} />
          <span>Вищий поріг залишає менше кандидатів</span></label></div>
      {point ? <div aria-live="polite"><div className="defense-metrics">
        {[["F₁", point.f1.toFixed(3)], ["Точність P", pct(point.precision)], ["Повнота R", pct(point.recall)], ["Частка шуму FDR", pct(point.fdr)]].map(([title,value]) => <div key={title}><span>{title}</span><strong>{value}</strong></div>)}
      </div><div className="defense-confusion"><h3>Матриця помилок для обраної конфігурації</h3><div className="defense-score-row">
        {[["TP · знайдено",point.tp],["FP · зайві",point.fp],["FN · пропущено",point.fn],["TN · правильно відхилено",point.tn]].map(([title,value]) => <div key={title}><span>{title}</span><strong>{value}</strong></div>)}
      </div><p>{point.candidates} кандидатів із {dataset.pairs} можливих пар. {point.tp} із {dataset.positives} еталонних зв’язків знайдено.</p></div></div> : <p role="alert">Цю конфігурацію не вимірювали.</p>}
      <div className="defense-card defense-chart" role="img" aria-label="Залежність F1 від порогу при обраній вазі семантики">
        <ResponsiveContainer width="100%" height="100%"><LineChart data={curve}><CartesianGrid strokeDasharray="3 3" /><XAxis dataKey="tau" /><YAxis domain={[0,1]} /><Tooltip /><Legend />
          <Line dataKey="f1" name={`F₁ за α = ${alpha.toFixed(1)}`} stroke="#2563eb" strokeWidth={3} dot={{ r: 3 }} /></LineChart></ResponsiveContainer></div>
      <details className="defense-card"><summary>Теоретичне обґрунтування моделі та компонентних коефіцієнтів</summary><p>Компонентний AOC додатково враховує належність вимог до архітектурних модулів і перехресну подібність дії та умови. Це розширення базової формули забезпечує фільтрацію перехресних залежностей та знижує рівень інформаційного шуму.</p></details>
    </section>}

    {step === 3 && <section aria-labelledby="impact-title" className="defense-section">
      <div className="defense-heading"><span>04 / ДОДАВАННЯ ФУНКЦІЇ ДО КОМПОНЕНТА</span><h2 id="impact-title">Які вимоги потрібно перевірити після зміни?</h2><p>Два контрольні сценарії додавання. Результати спеціального механізму аналізу впливу при τ = 0,42 та α = 0,6.</p></div>
      <div className="grid grid-cols-1 md:grid-cols-3 gap-4 mb-4">
        <div className="bg-emerald-50 border border-emerald-200 rounded-lg p-3 text-center">
          <div className="text-xs text-emerald-600 font-bold uppercase tracking-wider">Повнота локалізації (IDA)</div>
          <div className="text-2xl font-black text-emerald-800">100.0%</div>
          <div className="text-xs text-emerald-700 font-semibold mt-1">Всі еталонні залежності нової вимоги виявлено</div>
        </div>
        <div className="bg-amber-50 border border-amber-200 rounded-lg p-3 text-center">
          <div className="text-xs text-amber-600 font-bold uppercase tracking-wider">Скорочення простору (SSR)</div>
          <div className="text-2xl font-black text-amber-800">{impact.search_reduction_percent.toFixed(1)}%</div>
          <div className="text-xs text-amber-700 font-semibold mt-1">Зменшення ручного перегляду для інженера</div>
        </div>
        <div className="bg-indigo-50 border border-indigo-200 rounded-lg p-3 text-center">
          <div className="text-xs text-indigo-600 font-bold uppercase tracking-wider">Двоконтурна модель</div>
          <div className="text-2xl font-black text-indigo-800">AOC + Модулі</div>
          <div className="text-xs text-indigo-700 font-semibold mt-1">Внутрішньо- та міжмодульний аналіз зв'язків</div>
        </div>
      </div>
      <div className="defense-controls"><label>Сценарій і підготовка полів<select value={scenarioKey} onChange={e => setScenarioKey(e.target.value)}>{Object.keys(evidence.impact).map(key => <option key={key} value={key}>{datasetNames[key]}</option>)}</select></label>
        <label>Метод аналізу впливу<select value={impactMethod} onChange={e => setImpactMethod(e.target.value)}>{Object.keys(scenario.methods).map(key => <option key={key} value={key}>{methodNames[key]}</option>)}</select></label></div>
      <article className="defense-source"><span className="defense-chip">Цільовий компонент: {scenario.new_requirement.component}</span><h3>Нова вимога {scenario.new_requirement.id}</h3><p>{scenario.new_requirement.text}</p></article>
      <div className="defense-metrics" aria-live="polite">{[["Знайдено еталонних",`${impact.tp} / ${expected.length}`],["Кандидатів для перегляду",`${impact.predicted_count} / ${scenarioDataset.n}`],["Повнота впливу IDA",pct(impact.ida)],["Скорочення пошуку SSR",`${impact.search_reduction_percent.toFixed(1)}%`]].map(([title,value]) => <div key={title}><span>{title}</span><strong>{value}</strong></div>)}</div>
      <p className="defense-note">Хибних кандидатів: <strong>{impact.fp}</strong>. Пропущених залежностей: <strong>{impact.fn}</strong>. Точність кандидатів: <strong>{pct(impact.precision)}</strong>. SSR вимірює кількість документів, а не зекономлений час людини.</p>
      {impact.fn > 0 && <aside className="defense-notice warning">Обраний метод пропустив {impact.fn} еталонних залежностей. Скорочення переліку не означає, що всі впливи знайдено.</aside>}
      <article className="defense-card"><h3>Еталонні точки впливу</h3><p>Контрольна розмітка сценарію. Ці картки не є переліком усіх кандидатів обраного методу.</p><div className="defense-dependencies">{expected.map(r => <article key={r.id}><span>{scenario.new_requirement.id} → {r.id}</span><strong>{r.component}</strong><small>{r.text}</small></article>)}</div></article>
      <div className="defense-table"><table><caption>Порівняння методів у цьому сценарії</caption><thead><tr>{["Метод","Кандидатів","TP","FP","FN","IDA","SSR"].map(h=><th key={h}>{h}</th>)}</tr></thead><tbody>
        {Object.entries(scenario.methods).map(([key,m]) => <tr key={key}><th scope="row">{methodNames[key]}</th><td>{m.predicted_count}</td><td>{m.tp}</td><td>{m.fp}</td><td>{m.fn}</td><td>{pct(m.ida)}</td><td>{m.search_reduction_percent.toFixed(1)}%</td></tr>)}
      </tbody></table></div><p className="defense-note">RAE у цій серії не вимірювався. IDA = 100% стосується лише заданого сценарію й не гарантує відсутності пропусків у новому проєкті.</p>
    </section>}

    {step === 4 && <section aria-labelledby="conclusions-title" className="defense-section">
      <div className="defense-heading"><span>05 / РЕЗУЛЬТАТ І МЕЖІ ЗАСТОСУВАННЯ</span><h2 id="conclusions-title">Гіпотеза має часткову підтримку</h2><p>На M-prepared гібрид дає F₁ = 0,471. У режимі автоматичних полів результат знижується до 0,381, а на інших предметних наборах BERT може бути кращим. Універсальну перевагу не встановлено.</p></div>
      <div className="defense-grid"><article className="defense-card"><h3>Науковий результат</h3><p>Порівняно три варіанти структурування, визначено залежність якості від полів і налаштувань, перевірено локалізацію впливу нової функції.</p><p>Наступний крок: удосконалення екстракції та випробування на незалежних проєктах.</p></article>
        <article className="defense-card"><h3>Практичне застосування</h3><p>Підтримка аналітика: формування кандидатів, перегляд зв’язків і вибір робочих параметрів. Остаточне підтвердження залежностей виконує фахівець.</p><p>Кількість запобіглих дефектів і час роботи людей у дослідженні не вимірювалися.</p></article></div>
      <article className="defense-card"><h3>Профілювання компонентів · {datasetNames[datasetKey]}</h3><div className="defense-score-row">
        <div><span>Збіг компонентів</span><strong>{pct(dataset.grouping.accuracy)}</strong></div><div><span>ARI</span><strong>{dataset.grouping.ari.toFixed(3)}</strong></div><div><span>Наскрізних кандидатів</span><strong>{dataset.grouping.cross_candidates.length}</strong></div></div>
        <p>Оцінювана вимога виключається зі свого профілю, мітки решти вимог відомі. Це профільна класифікація, не кластеризація без учителя. Наскрізні кандидати потребують перевірки.</p>
        {dataset.components.length === 1 && <p className="defense-note">У наборі лише один компонент; повний збіг тут не доводить здатності розрізняти компоненти.</p>}</article>
      <article className="defense-card"><h3>Масштабованість ядра на Dataset-L</h3><p>П’ять вимірювань після прогріву. Без часу завантаження моделі, виділення полів, HTTP та бази даних.</p><div className="defense-chart" role="img" aria-label="Час ядра залежно від кількості вимог; точні значення в таблиці">
        <ResponsiveContainer width="100%" height="100%"><LineChart data={runtime}><CartesianGrid strokeDasharray="3 3" /><XAxis dataKey="n" /><YAxis /><Tooltip /><Legend />
          {["baseline_tfidf","baseline_bert","hybrid_bert_aoc"].map((m,i)=><Line key={m} dataKey={m} name={`${methodNames[m]}, с`} stroke={["#64748b","#0d9488","#2563eb"][i]} strokeWidth={2} />)}
        </LineChart></ResponsiveContainer></div></article>
      <div className="defense-table"><table><caption>Середнє ± стандартне відхилення, с</caption><thead><tr><th>N</th><th>Пар</th><th>TF-IDF</th><th>BERT</th><th>Гібрид</th></tr></thead><tbody>
        {evidence.timings.map(row=><tr key={row.n}><th scope="row">{row.n}</th><td>{row.pairs}</td>{["baseline_tfidf","baseline_bert","hybrid_bert_aoc"].map(m=><td key={m}>{row.methods[m].mean.toFixed(3)} ± {row.methods[m].sd.toFixed(3)}</td>)}</tr>)}
      </tbody></table></div>
      <details className="defense-card"><summary>Походження та відтворюваність даних</summary><p>Модель: {evidence.environment.model}, пристрій: {evidence.environment.device}.</p><p>Завершення вимірювань: {new Date(evidence.completed_utc).toLocaleString("uk-UA", { timeZone: "Europe/Kyiv" })} (Київ).</p><p className="defense-hash">SHA-256 протоколу: {evidence.source_sha256}</p><a href={evidenceUrl} download className="defense-button secondary"><Download size={16} /> Завантажити протокол вимірювань (JSON)</a></details>
    </section>}

    <footer className="defense-bottom"><span>Крок {step + 1} із {steps.length} · {steps[step]}</span><div className="defense-actions">
      <button className="defense-button secondary" disabled={step === 0} onClick={() => setStep(step - 1)}>Назад</button>
      <button className="defense-button" disabled={step === steps.length - 1} onClick={() => setStep(step + 1)}>Далі <ArrowRight size={16} /></button></div></footer>
  </div>;
}
export default Defense;
