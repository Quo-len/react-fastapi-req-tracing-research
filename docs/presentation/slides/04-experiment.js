// Слайди 10–13: план експерименту, якість трасування, усі набори й внесок складових, вплив і швидкодія.
// Усі числа результатів беруться з key_numbers.json фінального знімка (common/data.js).
const { K, toNum, round1, impact } = require("../common/data");

module.exports = function addSlides(ctx) {
  const { pres, HEX, THEME, A, G, addContent, card } = ctx;
  let s;

  // ===== 10. План експерименту =====
  pres.addSection({ title: "Експеримент" });
  s = addContent("Експериментальне дослідження", "Експеримент");
  const tiles = [["6", "конфігурацій:\nTF-IDF, SBERT, AOC, RAE,\nSBERT+AOC, SBERT+RAE"], ["4", "набори вимог\n(S, M, Rent, Eng) –\n6 поєднань із режимами"], ["1000", "бутстреп-вибірок для\n95-відсоткових інтервалів\nрізниці F1-міри"], ["20–300", "вимог у вимірюваннях\nшвидкодії обчислювального\nядра"]];
  tiles.forEach(([big, t], i) => {
    const x = 0.6 + i * 3.08;
    card(s, x, 1.5, 2.85, 2.6, { name: A(`tile${i}`) });
    s.addText(big, { x: x + 0.25, y: 1.6, w: 2.4, h: 0.95, fontFace: THEME.headFontFace, fontSize: 40, color: i === 0 ? HEX.accText : HEX.pri, margin: 0, isTextBox: true });
    s.addText(t, { x: x + 0.25, y: 2.55, w: 2.45, h: 1.45, fontSize: 13, color: HEX.text, margin: 0, valign: "top", isTextBox: true });
  });
  const hdr = (t) => ({ text: t, options: { bold: true, color: HEX.white, fill: { color: HEX.priDark }, align: "center" } });
  // Режими prepared і auto одного набору мають ті самі вимоги й еталон, тому в таблиці вони об’єднані.
  const dsRow = (name, label, mode) => {
    const d = K["Набори"][name];
    return [label, mode, String(d["Вимог"]), String(d["Компонентів"]), String(d["Еталонних зв’язків"])];
  };
  const rowsDS = [dsRow("S-prepared", "S", "prepared"), dsRow("M-prepared", "M", "prepared / auto"),
    dsRow("Eng-auto", "Eng", "auto"), dsRow("Rent-prepared", "Rent", "prepared / auto")];
  s.addTable([[hdr("Набір"), hdr("Режим"), hdr("Вимог"), hdr("Компонентів"), hdr("Еталонних зв’язків")],
    ...rowsDS.map((r, i) => r.map((v, j) => ({ text: v, options: { align: j < 2 ? "left" : "center", fill: { color: i % 2 ? HEX.white : HEX.tint } } })))],
  { x: 0.6, y: 4.4, w: 7.6, colW: [1.1, 2.0, 1.2, 1.5, 1.8], rowH: 0.4, fontSize: 13, color: HEX.text, fontFace: THEME.bodyFontFace,
    border: { type: "solid", pt: 0.5, color: HEX.line }, margin: [0.03, 0.1, 0.03, 0.1], valign: "middle", objectName: A("dsTable") });
  s.addText([{ text: "Метрики", options: { bold: true, color: HEX.priDark, breakLine: true } },
    { text: "Якість зв’язків: P, R, F1-міра, FDR", options: { bullet: true, breakLine: true } },
    { text: "Вплив змін: IR – повнота виявлення залежних вимог, SSR – скорочення простору ручного пошуку", options: { bullet: true, breakLine: true } },
    { text: "prepared – характеристики підготовлено вручну, auto – вилучено автоматично", options: { bullet: true } }],
  { x: 8.6, y: 4.35, w: 4.1, h: 2.35, fontSize: 13, color: HEX.text, margin: 0, valign: "top", paraSpaceAfter: 4, isTextBox: true, objectName: G("metrics") });
  s.addNotes("Порівнювалися шість конфігурацій на чотирьох наборах вимог у шести поєднаннях із режимами підготовлених та автоматично вилучених характеристик. Розкид F1-міри оцінено бутстрепом за тисячею вибірок. Для аналізу впливу використано показники IR та SSR.");

  // ===== 11. F1 M-prepared =====
  s = addContent("Якість трасування на наборі M-prepared", "Експеримент");
  const lbl = ["TF-IDF", "RAE", "AOC", "SBERT", "SBERT+RAE", "SBERT+AOC"];
  const f1 = K["F1 M-prepared"];
  const fdr = K["FDR M-prepared, %"];
  const ci = K["Інтервал різниці F1 гібрида і SBERT"];
  const val = lbl.map((l) => toNum(f1[l.replace("+", " + ")]));
  s.addChart(pres.charts.BAR, [{ name: "F1-міра", labels: lbl, values: val }], {
    x: 0.6, y: 1.4, w: 7.9, h: 5.3, barDir: "col", barGapWidthPct: 45,
    chartColors: [HEX.gray, HEX.priLight, HEX.priLight, HEX.gray, HEX.pri, HEX.acc],
    showValue: true, dataLabelPosition: "outEnd", dataLabelFormatCode: "0.000", dataLabelFontSize: 13, dataLabelColor: HEX.text, dataLabelFontFace: "+mn-lt",
    catAxisLabelColor: HEX.text, catAxisLabelFontSize: 12, catAxisLabelFontFace: "+mn-lt", valAxisHidden: true, valAxisMinVal: 0, valAxisMaxVal: 0.55,
    valGridLine: { style: "none" }, catGridLine: { style: "none" }, showLegend: false, showTitle: true, title: "F1-міра методів",
    titleFontSize: 14, titleColor: HEX.muted, titleFontFace: "+mn-lt", objectName: A("f1chart"),
  });
  s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x: 8.9, y: 1.45, w: 3.8, h: 2.75, rectRadius: 0.12, fill: { color: HEX.ink }, line: { color: HEX.ink }, objectName: A("bigStat") });
  s.addText([{ text: f1["SBERT + AOC"], options: { fontSize: 54, fontFace: THEME.headFontFace, color: HEX.acc, breakLine: true } },
    { text: "F1-міра гібрида SBERT+AOC", options: { fontSize: 14, color: HEX.white, breakLine: true } },
    { text: `проти ${f1.SBERT} у SBERT (+${K["Різниця F1 гібрида і SBERT, M-prepared"]})`, options: { fontSize: 14, color: HEX.onDark } }],
  { x: 9.15, y: 1.55, w: 3.4, h: 2.55, margin: 0, valign: "middle", isTextBox: true });
  s.addText([{ text: "95-відсотковий інтервал різниці", options: { bold: true, color: HEX.priDark, breakLine: true } },
    { text: `від ${ci["M-prepared"].від} до ${ci["M-prepared"].до} – не містить нуля, перевага статистично визначена; на M-auto – від ${ci["M-auto"].від} до ${ci["M-auto"].до}`, options: {} }],
  { x: 8.9, y: 4.45, w: 3.8, h: 1.25, fontSize: 13, color: HEX.text, margin: 0, valign: "top", paraSpaceAfter: 3, isTextBox: true, objectName: A("ci") });
  s.addText(`Частка помилкових кандидатів: ${fdr["SBERT + AOC"]}% проти ${fdr.SBERT}% у SBERT`, { x: 8.9, y: 5.8, w: 3.8, h: 0.8, fontSize: 13, color: HEX.muted, margin: 0, valign: "top", isTextBox: true, objectName: G("fdr") });
  s.addNotes(`На основному наборі M-prepared гібридний метод SBERT+AOC має найвищу F1-міру ${f1["SBERT + AOC"]}, що на ${K["Різниця F1 гібрида і SBERT, M-prepared"]} більше, ніж у SBERT. Бутстреп-інтервал різниці не містить нуля, тобто перевага статистично визначена; так само і в режимі автоматично вилучених характеристик. Частка помилкових кандидатів зменшується з ${fdr.SBERT} до ${fdr["SBERT + AOC"]} відсотка.`);

  // ===== 12. Всі набори + внесок складових =====
  s = addContent("Результати на всіх наборах і внесок складових", "Експеримент");
  const METHODS = ["TF-IDF", "SBERT", "AOC", "RAE", "SBERT + AOC", "SBERT + RAE"];
  const f1rows = Object.entries(K["F1 за наборами"]).map(([name, row]) =>
    [...name.split("-"), ...METHODS.map((m) => toNum(row[m]))]);
  const abl = K["Внесок складових, F1 M-prepared"];
  const fmt = (v) => v.toFixed(3).replace(".", ",");
  const hdr2 = (t) => ({ text: t, options: { bold: true, color: HEX.white, fill: { color: HEX.priDark }, align: "center", fontSize: 12 } });
  s.addTable([[hdr2("Набір"), hdr2("Режим"), hdr2("TF-IDF"), hdr2("SBERT"), hdr2("AOC"), hdr2("RAE"), hdr2("SBERT +AOC"), hdr2("SBERT +RAE")],
    ...f1rows.map((r, i) => {
      const best = Math.max(...r.slice(2));
      return r.map((v, j) => {
        const isBest = j >= 2 && v === best;
        return { text: typeof v === "number" ? fmt(v) : v, options: { align: j < 2 ? "left" : "center", bold: isBest,
          color: isBest ? HEX.accText : HEX.text, fill: { color: isBest ? HEX.accSoft : (i % 2 ? HEX.white : HEX.tint) } } };
      });
    })],
  { x: 0.6, y: 1.5, w: 7.9, colW: [0.8, 1.15, 0.95, 0.95, 0.95, 0.95, 1.1, 1.05], rowH: 0.5, fontSize: 13, fontFace: THEME.bodyFontFace,
    border: { type: "solid", pt: 0.5, color: HEX.line }, margin: [0.03, 0.06, 0.03, 0.06], valign: "middle", objectName: A("f1table") });
  s.addText("Гібрид SBERT+AOC найкращий на 4 з 6 поєднань; на Eng-auto кращий SBERT, на S і Rent різниці статистично не визначені", {
    x: 0.6, y: 5.25, w: 7.9, h: 0.9, fontSize: 13, color: HEX.muted, margin: 0, valign: "top", isTextBox: true, objectName: G("f1note") });
  s.addChart(pres.charts.BAR, [{ name: "F1, M-prepared", labels: ["Без «дія–умова»", "Без компонентного послаблення", "Базова конфігурація"], values: [toNum(abl["Без зустрічного доданка «дія–умова»"]), toNum(abl["Без компонентного послаблення"]), toNum(abl["Базова конфігурація"])] }], {
    x: 8.8, y: 1.4, w: 3.95, h: 3.9, barDir: "bar", barGapWidthPct: 40, chartColors: [HEX.priLight, HEX.gray, HEX.acc],
    showValue: true, dataLabelPosition: "outEnd", dataLabelFormatCode: "0.000", dataLabelFontSize: 12, dataLabelColor: HEX.text, dataLabelFontFace: "+mn-lt",
    catAxisLabelColor: HEX.text, catAxisLabelFontSize: 11, catAxisLabelFontFace: "+mn-lt", valAxisHidden: true, valAxisMinVal: 0, valAxisMaxVal: 0.6,
    valGridLine: { style: "none" }, catGridLine: { style: "none" }, showLegend: false, showTitle: true, title: "Внесок складових (M-prepared)",
    titleFontSize: 13, titleColor: HEX.muted, titleFontFace: "+mn-lt", objectName: A("ablation"),
  });
  s.addText("Внесок дають обидві складові; найбільший – компонентне послаблення", { x: 8.8, y: 5.4, w: 3.95, h: 0.8, fontSize: 13, color: HEX.text, margin: 0, valign: "top", isTextBox: true, objectName: G("ablNote") });
  s.addNotes(`Зведення за всіма наборами показує, що гібридний метод має найвищу F1-міру на чотирьох поєднаннях із шести. На англомовному наборі Eng-auto кращий SBERT, а на малих наборах S і Rent різниці статистично не визначені. Почергове вимкнення складових підтверджує внесок обох: без компонентного послаблення F1 падає до ${abl["Без компонентного послаблення"]}, без зіставлення «дія–умова» – до ${abl["Без зустрічного доданка «дія–умова»"]}.`);

  // ===== 13. Вплив змін і швидкодія =====
  s = addContent("Аналіз впливу змін і швидкодія", "Експеримент");
  const add = impact("M-prepared", "SBERT + AOC");
  const mod = impact("M-mod-REQ-S-13", "SBERT + AOC");
  const st = [[`${add.found} із ${add.total}`, `залежностей знайдено при додаванні вимоги (M-prepared) серед ${add.candidates} кандидата; SSR = ${add.SSR}%`, HEX.accText],
    [`${mod.found} із ${mod.total}`, `залежностей нової редакції при модифікації вимоги REQ-S-13 серед ${mod.candidates} кандидатів`, HEX.pri]];
  st.forEach(([big, t, col], i) => {
    const y = 1.45 + i * 2.65;
    card(s, 0.6, y, 4.6, 2.4, { name: A(`imps${i}`) });
    s.addText(big, { x: 0.85, y: y + 0.15, w: 4.1, h: 0.95, fontFace: THEME.headFontFace, fontSize: 44, color: col, margin: 0, isTextBox: true });
    s.addText(t, { x: 0.85, y: y + 1.1, w: 4.1, h: 1.2, fontSize: 14, color: HEX.text, margin: 0, valign: "top", isTextBox: true });
  });
  const rt = K["Середній час, с"];
  const ns = rt.N;
  // Точкова діаграма: відстані по осі X пропорційні кількості вимог.
  s.addChart(pres.charts.SCATTER, [
    { name: "N", values: ns },
    { name: "TF-IDF", values: rt["TF-IDF"].map(toNum) },
    { name: "SBERT", values: rt.SBERT.map(toNum) },
    { name: "SBERT+AOC", values: rt["SBERT + AOC"].map(toNum) },
  ], {
    x: 5.5, y: 1.4, w: 7.25, h: 4.55, chartColors: [HEX.gray, HEX.motifNode, HEX.acc], lineSize: 2.5, lineDataSymbol: "circle", lineDataSymbolSize: 7,
    catAxisLabelColor: HEX.text, valAxisLabelColor: HEX.text, catAxisLabelFontSize: 12, valAxisLabelFontSize: 12, catAxisLabelFontFace: "+mn-lt", valAxisLabelFontFace: "+mn-lt",
    catAxisMinVal: 0, catAxisMaxVal: 300, catAxisMajorUnit: 50, catAxisTitle: "Кількість вимог", showCatAxisTitle: true, catAxisTitleFontSize: 12, catAxisTitleColor: HEX.muted,
    valAxisMinVal: 0, valAxisMaxVal: 4, valAxisMajorUnit: 1, valAxisLabelFormatCode: "0",
    valGridLine: { color: HEX.grid, size: 0.75 }, catGridLine: { style: "none" },
    showLegend: true, legendPos: "t", legendFontSize: 12, legendColor: HEX.text, legendFontFace: "+mn-lt",
    showTitle: true, title: "Середній час обчислювального ядра, с", titleFontSize: 13, titleColor: HEX.muted, titleFontFace: "+mn-lt",
    objectName: A("runtime"),
  });
  s.addText([{ text: `${K["Гібрид 300 вимог, с"]} с `, options: { bold: true, color: HEX.accText } }, { text: "для 300 вимог; жоден повтор не перевищив межі 5 с" }],
    { x: 5.5, y: 6.05, w: 7.25, h: 0.6, fontSize: 14, color: HEX.text, margin: 0, valign: "middle", isTextBox: true, objectName: G("rtNote") });
  s.addNotes(`У сценарії додавання вимоги гібридний метод знайшов усі п’ять еталонних залежностей серед ${add.candidates} кандидата, проте скорочення простору пошуку ${add.SSR} відсотка не досягло орієнтира 50 відсотків. При модифікації вимоги знайдено ${mod.found} із ${mod.total} залежностей нової редакції. Для 300 вимог середній час обчислювального ядра становить ${round1(rt["SBERT + AOC"].at(-1))} секунди, жоден повтор не перевищив 5 секунд.`);
};
