// Слайди 5–7: подання AOC, гібридна модель, оцінка впливу.
module.exports = function addSlides(ctx) {
  const { pres, C, HEX, THEME, A, G, addContent, card, img, sub, runs } = ctx;
  let s;

  // ===== 5. AOC =====
  pres.addSection({ title: "Моделювання" });
  s = addContent("Псевдодинамічне подання вимог AOC", "Моделювання");
  const reqs = [
    { id: "Вимога 1", text: "«Система повинна надсилати сповіщення при блокуванні облікового запису»", A: "надсилати", O: "сповіщення", C: "при блокуванні облікового запису" },
    { id: "Вимога 2", text: "«Система повинна блокувати обліковий запис після п’яти невдалих спроб входу»", A: "блокувати", O: "обліковий запис", C: "після п’яти невдалих спроб входу" },
  ];
  reqs.forEach((r, i) => {
    const y = 1.5 + i * 2.35;
    card(s, 0.6, y, 7.3, 2.05, { name: A(`req${i}`) });
    s.addText([{ text: r.id + "  ", options: { bold: true, color: HEX.priDark } }, { text: r.text, options: { italic: true } }],
      { x: 0.85, y: y + 0.12, w: 6.9, h: 0.8, fontSize: 14, color: HEX.text, margin: 0, valign: "middle", isTextBox: true });
    const chips = [["Дія", r.A, 1.7], ["Об’єкт", r.O, 2.1], ["Умова", r.C, 3.0]];
    let cx = 0.85;
    chips.forEach(([k, v, w], j) => {
      const isHot = (i === 0 && j === 2) || (i === 1 && j < 2);
      s.addText([{ text: k, options: { fontSize: 10, color: isHot ? HEX.white : HEX.muted, breakLine: true } }, { text: v, options: { fontSize: 13, bold: true, color: isHot ? HEX.white : HEX.text } }],
        { x: cx, y: y + 1.0, w, h: 0.85, shape: pres.shapes.ROUNDED_RECTANGLE, rectRadius: 0.08,
          fill: { color: isHot ? (j === 2 ? HEX.acc : HEX.pri) : HEX.white }, line: { color: isHot ? (j === 2 ? HEX.acc : HEX.pri) : HEX.line },
          margin: [2, 6, 2, 6], valign: "middle", isTextBox: true });
      cx += w + 0.1;
    });
  });
  s.addText([{ text: "Зустрічна відповідність «дія–умова»", options: { bold: true, color: HEX.priDark, breakLine: true } },
    { text: "Дія та об’єкт вимоги 2 описують подію, згадану в умові вимоги 1 – це ознака подійного зв’язку, яку не видно з загальної текстової близькості" }],
  { x: 8.3, y: 1.5, w: 4.4, h: 2.4, fontSize: 14, color: HEX.text, margin: 0, valign: "top", paraSpaceAfter: 6, isTextBox: true, objectName: A("aocExplain") });
  // формула 2.2
  const fb = { fontSize: 15, color: HEX.text, fontFace: "Cambria Math" };
  card(s, 8.3, 3.85, 4.4, 2.05, { fill: HEX.white, line: HEX.line, name: A("formulaCard") });
  s.addText([
    { text: "Структурна оцінка пари вимог", options: { bold: true, color: HEX.priDark, fontSize: 13, fontFace: THEME.bodyFontFace, breakLine: true } },
    ...runs(["s", sub("AOC"), " = 0,45·sim(O", sub("i"), ", O", sub("j"), ")"], fb), { text: "", options: { breakLine: true } },
    ...runs(["  + 0,35·max(sim(A", sub("i"), ", C", sub("j"), "), sim(C", sub("i"), ", A", sub("j"), "))"], fb), { text: "", options: { breakLine: true } },
    ...runs(["  + 0,20·sim(A", sub("i"), ", A", sub("j"), ")"], fb),
  ], { x: 8.55, y: 4.05, w: 4.0, h: 1.75, margin: 0, valign: "top", paraSpaceAfter: 6, isTextBox: true });
  s.addNotes("Основою роботи є псевдодинамічне подання AOC: кожна вимога описується дією, об’єктом та умовою. Розглянемо приклад. Перша вимога надсилає сповіщення при блокуванні облікового запису, друга – блокує обліковий запис після невдалих спроб входу. Дія та об’єкт другої вимоги збігаються з умовою першої, тобто між ними є подійний зв’язок. Структурна оцінка пари поєднує три канали: збіг об’єктів, зустрічну відповідність дії та умови і збіг дій.");

  // ===== 6. Гібридна модель =====
  s = addContent("Модель гібридного трасування вимог", "Моделювання");
  card(s, 0.6, 1.45, 7.7, 4.75, { fill: HEX.white, line: HEX.line, name: A("hybCard") });
  s.addImage(img("diagrams/Модель-гібридного-трасування.png", 0.8, 1.75, 7.3, 1634 / 784));
  s.addText("Вимоги обробляються в поданнях AOC і RAE, векторизуються моделлю SBERT і зіставляються з урахуванням компонентної належності", {
    x: 0.8, y: 5.45, w: 7.3, h: 0.65, fontSize: 12, color: HEX.muted, margin: 0, valign: "top", isTextBox: true });
  const fm = { fontSize: 17, color: HEX.white, fontFace: "Cambria Math" };
  s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x: 8.6, y: 1.45, w: 4.1, h: 1.75, rectRadius: 0.12, fill: { color: HEX.ink }, line: { color: HEX.ink }, objectName: A("hybF") });
  s.addText([{ text: "Гібридна оцінка", options: { fontSize: 12, color: HEX.onDark, fontFace: THEME.bodyFontFace, breakLine: true } },
    ...runs(["S", sub("H"), " = α·s", sub("sem"), " + (1 − α)·k", sub("ij"), "·s", sub("AOC")], fm)],
  { x: 8.85, y: 1.55, w: 3.7, h: 1.55, margin: 0, valign: "middle", paraSpaceAfter: 6, isTextBox: true });
  s.addText([{ text: "Компонентне послаблення k", options: { bold: true, color: HEX.priDark } }, { text: "ij", options: { bold: true, color: HEX.priDark, subscript: true, breakLine: true } },
    { text: "1 – вимоги одного компонента", options: { bullet: true, breakLine: true } },
    { text: "0,85 – різні компоненти, близькі об’єкти", options: { bullet: true, breakLine: true } },
    { text: "0,15 – різні компоненти, слабка відповідність", options: { bullet: true } }],
  { x: 8.6, y: 3.45, w: 4.1, h: 1.7, fontSize: 14, color: HEX.text, margin: 0, valign: "top", paraSpaceAfter: 4, isTextBox: true, objectName: A("hybK") });
  s.addText([{ text: "α = 1 ", options: { bold: true } }, { text: "– лише SBERT;  " }, { text: "α = 0 ", options: { bold: true } }, { text: "– лише структура. Кандидат – пара з оцінкою не нижче порогу τ" }],
    { x: 8.6, y: 5.35, w: 4.1, h: 1.05, fontSize: 13, color: HEX.muted, margin: 0, valign: "top", isTextBox: true, objectName: G("hybA") });
  s.addNotes("Модель гібридного трасування поєднує повнотекстову семантичну оцінку SBERT зі структурною оцінкою AOC. Структурна оцінка множиться на коефіцієнт компонентного послаблення: для вимог одного компонента він дорівнює одиниці, для різних компонентів – 0,85 при близьких об’єктах і 0,15 в інших випадках. Баланс альфа задає частку семантичного каналу, а пара стає кандидатом, якщо її оцінка не нижча за поріг тау.");

  // ===== 7. Оцінка впливу =====
  s = addContent("Оцінка прямого впливу змін вимог", "Моделювання");
  card(s, 0.6, 1.45, 6.6, 5.2, { fill: HEX.white, line: HEX.line, name: A("impCard") });
  s.addImage(img("diagrams/Модель-оцінки-впливу.png", 0.85, 1.65, 6.1, 1176 / 862));
  const imp = [
    ["GuardLink", "зіставляє умову нової вимоги з дією наявної та навпаки – знаходить вимоги, які нова зміна запускає або обмежує"],
    ["Компонентний шлюз", "послаблює вимоги інших компонентів зі слабкою структурною відповідністю"],
    ["Результат", "впорядкований список кандидатів прямого впливу для перевірки аналітиком"],
  ];
  imp.forEach(([h, t], i) => {
    const y = 1.45 + i * 1.75;
    card(s, 7.55, y, 5.15, 1.55, { fill: i === 2 ? HEX.accSoft : HEX.tint, name: A(`imp${i}`) });
    s.addText([{ text: h, options: { bold: true, color: i === 2 ? HEX.accText : HEX.priDark, breakLine: true } }, { text: t }],
      { x: 7.8, y: y + 0.1, w: 4.7, h: 1.35, fontSize: 14, color: HEX.text, margin: 0, valign: "middle", paraSpaceAfter: 3, isTextBox: true });
  });
  s.addNotes("Для аналізу впливу змін нова або змінена вимога порівнюється з вимогами набору. Оцінка GuardLink зіставляє дію та умову в обох напрямках, а компонентний шлюз послаблює вимоги інших компонентів зі слабкою структурною відповідністю. На виході аналітик отримує впорядкований список кандидатів прямого впливу.");
};
