// Презентація до захисту кваліфікаційної роботи.
// Запуск: npm install (один раз), потім `just presentation` з docs/ або `node build.js`.
// Числа результатів на слайдах читаються з key_numbers.json знімка server/experiments/results/final (common/data.js).
// Після запису postprocess.py додає анімації, переходи, кольори теми й фіксує дати, тож результат детермінований.
// Розширена версія (`--full`) додає після архітектури слайди з діаграмами варіантів використання, послідовності, діяльності та ORM.
// Структура: common/theme.js – палітра й тема; common/deck.js – екземпляр презентації, макети, допоміжні функції, іконки;
// slides/*.js – слайди за розділами доповіді (порядок у SLIDES нижче визначає порядок слайдів).
const path = require("path");
const fs = require("fs");
const { execFileSync } = require("child_process");
const { THEME } = require("./common/theme");
const deck = require("./common/deck");

const SLIDES = [
  require("./slides/01-intro"),
  require("./slides/02-method"),
  require("./slides/03-development"),
  require("./slides/04-experiment"),
  require("./slides/05-conclusions"),
];

const THESIS = path.resolve(__dirname, "..");
const ROOT = path.resolve(THESIS, "..");
// `node build.js [--full] [вихідний.pptx]`: --full додає слайди з діаграмами UML (варіанти використання,
// послідовність, діяльність, ORM) – розширена версія для довшого виступу або відповідей на запитання.
const ARGS = process.argv.slice(2);
const FULL = ARGS.includes("--full");
const OUT = path.resolve(ARGS.find((a) => !a.startsWith("--")) ||
  path.join(THESIS, "output", FULL ? "Презентація_розширена.pptx" : "Презентація.pptx"));
const RAW = path.join(__dirname, FULL ? "presentation.full.raw.pptx" : "presentation.raw.pptx");
const PY = [path.join(ROOT, "server/venv/Scripts/python.exe"), path.join(ROOT, "server/venv/bin/python")].find(fs.existsSync) || "python";

(async () => {
  const ctx = { ...(await deck.init()), FULL };
  for (const addSlides of SLIDES) addSlides(ctx);

  await deck.pres.writeFile({ fileName: RAW });
  const themeFile = path.join(__dirname, FULL ? "presentation.full.theme.json" : "presentation.theme.json");
  fs.writeFileSync(themeFile, JSON.stringify(THEME));
  execFileSync(PY, [path.join(__dirname, "postprocess.py"), RAW, OUT, themeFile], { stdio: "inherit" });
  fs.unlinkSync(RAW);
  fs.unlinkSync(themeFile);
  console.log("Презентацію збережено:", OUT);
})().catch((e) => { console.error(e); process.exit(1); });
