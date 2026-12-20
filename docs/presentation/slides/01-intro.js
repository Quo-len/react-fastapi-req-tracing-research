// Слайди 1–4: титульний, актуальність і мета, завдання, наукова новизна.
module.exports = function addSlides(ctx) {
  const { pres, HEX, THEME, A, G, resetSeq, addContent, card, numCircle, graphMotif, ic } = ctx;
  let s;

  // ===== 1. Титульний =====
  pres.addSection({ title: "Вступ" });
  s = pres.addSlide({ masterName: "DARK", sectionTitle: "Вступ" });
  resetSeq();
  graphMotif(s, 8.0, 1.15, 1.0);
  s.addText("Черкаський національний університет імені Богдана Хмельницького\nКафедра програмного забезпечення автоматизованих систем", {
    x: 0.7, y: 0.5, w: 8.5, h: 0.75, fontSize: 13, color: HEX.onDark, margin: 0, isTextBox: true });
  s.addText("КВАЛІФІКАЦІЙНА РОБОТА МАГІСТРА", { x: 0.7, y: 1.75, w: 7, h: 0.4, fontSize: 14, bold: true,
    color: HEX.acc, charSpacing: 2, margin: 0, isTextBox: true });
  s.addText("Інструментальне середовище для автоматизованого трасування вимог до програмного застосунку", {
    x: 0.7, y: 2.25, w: 7.2, h: 2.3, fontFace: THEME.headFontFace, fontSize: 34, color: HEX.white, valign: "top", margin: 0, isTextBox: true, objectName: A("title") });
  s.addText([
    { text: "Виконав: ", options: { color: HEX.onDark } }, { text: "Імя Фамілія По батькові, група М-25", options: { color: HEX.white, breakLine: true } },
    { text: "Науковий керівник: ", options: { color: HEX.onDark } }, { text: "к.т.н., доцент Імя Фамілія По батькові", options: { color: HEX.white } },
  ], { x: 0.7, y: 5.25, w: 8.5, h: 0.8, fontSize: 15, paraSpaceAfter: 6, margin: 0, isTextBox: true, objectName: A("authors") });
  s.addText("Черкаси – 2026", { x: 0.7, y: 6.55, w: 4, h: 0.35, fontSize: 13, color: HEX.onDark, margin: 0, isTextBox: true });
  s.addNotes("Шановні члени екзаменаційної комісії! Тема моєї кваліфікаційної роботи – «Інструментальне середовище для автоматизованого трасування вимог до програмного застосунку». Науковий керівник – к.т.н., доцент Імя Фамілія По батькові");

  // ===== 2. Актуальність, мета, об’єкт, предмет =====
  s = addContent("Актуальність і мета роботи", "Вступ");
  card(s, 0.6, 1.45, 5.9, 1.45, { name: A("problem1") });
  s.addImage({ data: ic.warn, x: 0.85, y: 1.7, w: 0.45, h: 0.45 });
  s.addText([{ text: "Текстова близькість ≠ залежність", options: { bold: true, breakLine: true } },
    { text: "Лексичні та трансформерні методи пропонують багато кандидатних зв’язків поза еталоном", options: { color: HEX.muted } }],
  { x: 1.5, y: 1.55, w: 4.85, h: 1.25, fontSize: 14, color: HEX.text, margin: 0, valign: "middle", isTextBox: true });
  card(s, 0.6, 3.1, 5.9, 1.45, { name: A("problem2") });
  s.addImage({ data: ic.link, x: 0.85, y: 3.35, w: 0.45, h: 0.45 });
  s.addText([{ text: "Вплив змін – лише за наявними зв’язками", options: { bold: true, breakLine: true } },
    { text: "Промислові засоби (DOORS Next, Polarion, Jama Connect) не формують нові зв’язки з тексту", options: { color: HEX.muted } }],
  { x: 1.5, y: 3.2, w: 4.85, h: 1.25, fontSize: 14, color: HEX.text, margin: 0, valign: "middle", isTextBox: true });
  // мета
  s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x: 6.9, y: 1.45, w: 5.8, h: 3.1, rectRadius: 0.12, fill: { color: HEX.pri }, line: { color: HEX.pri }, objectName: A("goal") });
  s.addImage({ data: ic.target, x: 7.2, y: 1.75, w: 0.5, h: 0.5 });
  s.addText([{ text: "Мета роботи", options: { bold: true, fontSize: 18, breakLine: true } },
    { text: "Розроблення інструментального середовища автоматизованого трасування вимог і дослідження впливу їх структурування на якість кандидатних зв’язків та локалізацію впливу змін вимог", options: { fontSize: 15 } }],
  { x: 7.2, y: 2.35, w: 5.25, h: 2.05, color: HEX.white, margin: 0, valign: "top", paraSpaceAfter: 6, isTextBox: true });
  // об’єкт / предмет
  card(s, 0.6, 4.85, 5.9, 1.9, { fill: HEX.white, line: HEX.line, name: A("obj") });
  s.addText([{ text: "Об’єкт дослідження", options: { bold: true, color: HEX.priDark, breakLine: true } },
    { text: "Процес трасування вимог і аналізу впливу змін під час додавання та модифікації вимог до програмного застосунку" }],
  { x: 0.85, y: 5.1, w: 5.45, h: 1.5, fontSize: 14, color: HEX.text, margin: 0, valign: "top", paraSpaceAfter: 4, isTextBox: true });
  card(s, 6.9, 4.85, 5.8, 1.9, { fill: HEX.white, line: HEX.line, name: G("subj") });
  s.addText([{ text: "Предмет дослідження", options: { bold: true, color: HEX.priDark, breakLine: true } },
    { text: "Способи структурування вимог і методи гібридного оцінювання подібності для формування кандидатних зв’язків і кандидатів впливу змін" }],
  { x: 7.15, y: 5.1, w: 5.35, h: 1.5, fontSize: 14, color: HEX.text, margin: 0, valign: "top", paraSpaceAfter: 4, isTextBox: true });
  s.addNotes("Під час ітеративної розробки вимоги постійно змінюються, тому потрібно відстежувати зв’язки між ними й швидко визначати, які вимоги зачіпає зміна. Лексичні та трансформерні методи оцінюють близькість текстів, але вона не завжди означає функціональну залежність. Промислові засоби аналізують вплив лише за вже встановленими зв’язками. Тому метою роботи є розроблення інструментального середовища трасування вимог і дослідження того, як структурування вимог впливає на якість кандидатних зв’язків та локалізацію впливу змін.");

  // ===== 3. Завдання =====
  s = addContent("Завдання роботи", "Вступ");
  const tasks = [
    "Проаналізувати методи й засоби трасування вимог і проблеми додавання та модифікації вимог",
    "Запропонувати спосіб структурування вимог і порівняти його з неструктурованим текстом",
    "Розробити модель гібридного трасування з компонентним послабленням і зіставленням «дія–умова»",
    "Розробити інструментальне середовище з візуалізацією зв’язків і аналізом впливу змін",
    "Експериментально оцінити якість зв’язків і локалізацію впливу змін",
    "Визначити межі застосовності підходу та сформувати рекомендації",
  ];
  tasks.forEach((t, i) => {
    const col = i % 3, row = Math.floor(i / 3);
    const x = 0.6 + col * 4.1, y = 1.55 + row * 2.6;
    card(s, x, y, 3.85, 2.3, { name: A(`task${i}`) });
    numCircle(s, i + 1, x + 0.3, y + 0.3, 0.6, i === 1 || i === 2 ? HEX.acc : HEX.pri);
    s.addText(t, { x: x + 0.3, y: y + 1.0, w: 3.3, h: 1.15, fontSize: 14, color: HEX.text, margin: 0, valign: "top", isTextBox: true });
  });
  s.addNotes("Для досягнення мети розв’язано шість завдань: від аналізу методів і засобів трасування до експериментальної оцінки та визначення меж застосовності. Ключові з них – друге і третє: спосіб структурування вимог та модель гібридного трасування.");

  // ===== 4. Наукова новизна =====
  s = addContent("Наукова новизна", "Вступ");
  const nov = [
    ["Запропоновано", "спосіб псевдодинамічного подання вимог AOC: дія, об’єкт і умова – окремі канали зіставлення, а зустрічна відповідність дії однієї вимоги та умови іншої слугує ознакою залежності"],
    ["Удосконалено", "метод гібридного оцінювання подібності вимог: оцінка SBERT поєднується зі структурною оцінкою AOC з компонентним послабленням, що обмежує міжкомпонентний шум"],
    ["Набула подальшого розвитку", "оцінка прямого впливу зміни вимоги: зіставлення «дія–умова» (GuardLink) поєднано з компонентним шлюзом"],
  ];
  nov.forEach(([tag, t], i) => {
    const x = 0.6 + i * 4.1;
    card(s, x, 1.55, 3.85, 4.5, { fill: HEX.white, line: HEX.line, shadow: true, name: A(`nov${i}`) });
    s.addText(String(i + 1), { x: x + 0.3, y: 1.8, w: 1, h: 0.9, fontFace: THEME.headFontFace, fontSize: 48, color: HEX.priSoft, margin: 0, isTextBox: true });
    s.addText(tag, { x: x + 0.3, y: 2.8, w: 3.4, h: 0.45, fontSize: 16, bold: true, color: i === 0 ? HEX.accText : HEX.pri, margin: 0, isTextBox: true });
    s.addText(t, { x: x + 0.3, y: 3.35, w: 3.3, h: 2.8, fontSize: 17, color: HEX.text, margin: 0, valign: "top", isTextBox: true });
  });
  s.addNotes("Наукова новизна складає три пункти. Перше – запропоновано псевдодинамічне подання вимог AOC. Друге – удосконалено метод гібридного оцінювання подібності, що поєднує SBERT зі структурною оцінкою з компонентним послабленням. Третє – набула розвитку оцінка прямого впливу зміни вимоги із зіставленням «дія–умова» та компонентним шлюзом.");
};
