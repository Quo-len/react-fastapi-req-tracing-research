// Слайди 14–16: висновки, апробація, подяка.
module.exports = function addSlides(ctx) {
  const { pres, HEX, THEME, A, G, resetSeq, addContent, card, numCircle, graphMotif, ic } = ctx;
  let s;

  // ===== 14. Висновки =====
  pres.addSection({ title: "Висновки" });
  s = addContent("Висновки", "Висновки");
  const concl = [
    "Запропоновано подання AOC і для порівняння реалізовано рольове подання RAE",
    "Розроблено модель гібридного трасування з компонентним послабленням і оцінку впливу з GuardLink та компонентним шлюзом",
    "Розроблено середовище з режимом проєктів і дослідницьким стендом",
    "На наборі M гібрид SBERT+AOC статистично перевершує SBERT; час для 300 вимог – до 5 с",
  ];
  concl.forEach((t, i) => {
    const y = 1.5 + i * 1.25;
    numCircle(s, i + 1, 0.6, y + 0.15, 0.55, HEX.pri, A(`cn${i}`));
    s.addText(t, { x: 1.35, y, w: 6.2, h: 1.05, fontSize: 15, color: HEX.text, margin: 0, valign: "middle", isTextBox: true, objectName: G(`ct${i}`) });
  });
  card(s, 7.95, 1.5, 4.75, 2.35, { fill: HEX.pri, name: A("pv") });
  s.addText([{ text: "Практична цінність", options: { bold: true, breakLine: true } },
    { text: "Впорядкований список кандидатних зв’язків і кандидатів впливу для перевірки аналітиком" }],
  { x: 8.2, y: 1.6, w: 4.3, h: 2.15, fontSize: 14, color: HEX.white, margin: 0, valign: "middle", paraSpaceAfter: 4, isTextBox: true });
  card(s, 7.95, 4.05, 4.75, 2.6, { fill: HEX.tint, name: A("lim") });
  s.addText([{ text: "Межі та перспективи", options: { bold: true, color: HEX.priDark, breakLine: true } },
    { text: "Гіпотезу підтверджено частково: невеликі авторські набори, пороги потребують калібрування на новому проєкті. Далі – незалежна розмітка, нові проєкти, вимірювання часу аналітиків" }],
  { x: 8.2, y: 4.15, w: 4.3, h: 2.4, fontSize: 13, color: HEX.text, margin: 0, valign: "middle", paraSpaceAfter: 4, isTextBox: true });
  s.addNotes("Усі поставлені завдання виконано. Запропоновано подання AOC, розроблено модель гібридного трасування та оцінки впливу, створено інструментальне середовище. На наборі M гібридний метод статистично перевершує SBERT, а час роботи ядра для 300 вимог не перевищує 5 секунд. Гіпотезу підтверджено частково: результати отримано на невеликих наборах, а пороги потрібно калібрувати для кожного нового проєкту.");

  // ===== 15. Апробація =====
  s = addContent("Апробація результатів", "Висновки");
  const pubs = [
    [ic.file, "Стаття", "Імя Фамілія По батькові, Імя Фамілія По батькові Комбінований метод та інструментальне середовище автоматизованого трасування вимог на основі псевдодинамічного структурування та семантичного аналізу", "«Грааль науки», 2026, № 80 – за матеріалами VIII Міжнар. наук.-практ. конф. «Open Science Nowadays», 27.11.2026, Вінниця–Відень"],
    [ic.mic, "Тези доповіді", "Імя Фамілія По батькові, Імя Фамілія По батькові Гібридне оцінювання зв’язків та прямого впливу змін на основі псевдодинамічного подання AOC", "VII Міжнар. наук. конф. «Технології та суспільство: взаємодія, вплив, трансформація», 02.12.2026, м. Чернівці"],
  ];
  pubs.forEach(([icn, tag, t, where], i) => {
    const x = 0.6 + i * 6.15;
    card(s, x, 1.5, 5.9, 3.9, { fill: HEX.white, line: HEX.line, shadow: true, name: A(`pub${i}`) });
    s.addImage({ data: icn, x: x + 0.3, y: 1.8, w: 0.5, h: 0.5 });
    s.addText(tag, { x: x + 0.95, y: 1.8, w: 4.6, h: 0.5, fontSize: 16, bold: true, color: HEX.priDark, margin: 0, valign: "middle", isTextBox: true });
    s.addText([{ text: t, options: { breakLine: true } }, { text: where, options: { color: HEX.muted, fontSize: 13 } }],
      { x: x + 0.3, y: 2.5, w: 5.3, h: 2.75, fontSize: 14, color: HEX.text, margin: 0, valign: "top", paraSpaceAfter: 8, isTextBox: true });
  });
  card(s, 0.6, 5.7, 12.05, 0.95, { fill: HEX.tint, name: A("repo") });
  s.addImage({ data: ic.git, x: 0.85, y: 5.92, w: 0.5, h: 0.5 });
  s.addText([{ text: "Вихідний код: ", options: { bold: true } }, { text: "github.com/Quo-len/react-fastapi-req-tracing-research", options: { hyperlink: { url: "https://github.com/Quo-len/react-fastapi-req-tracing-research" }, color: HEX.priDark } }],
    { x: 1.55, y: 5.75, w: 10.9, h: 0.85, fontSize: 15, color: HEX.text, margin: 0, valign: "middle", isTextBox: true });
  s.addNotes("Результати роботи опубліковано в статті в журналі «Грааль науки» за матеріалами міжнародної конференції та в тезах доповіді на VII Міжнародній науковій конференції «Технології та суспільство». Вихідний код середовища розміщено у відкритому репозиторії. Дякую за увагу, готовий відповісти на запитання.");

  // ===== 16. Дякую =====
  s = pres.addSlide({ masterName: "DARK", sectionTitle: "Висновки" });
  resetSeq();
  graphMotif(s, 7.6, 2.0, 1.05);
  s.addText("Дякую за увагу!", { x: 0.7, y: 2.6, w: 7, h: 1.2, fontFace: THEME.headFontFace, fontSize: 48, color: HEX.white, margin: 0, isTextBox: true, objectName: A("thanks") });
  s.addText("Імя Фамілія По батькові, група М-25", { x: 0.7, y: 3.9, w: 7, h: 0.5, fontSize: 18, color: HEX.onDark, margin: 0, isTextBox: true });
};
