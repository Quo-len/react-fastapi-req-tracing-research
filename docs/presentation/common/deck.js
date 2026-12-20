// Спільний стан колоди: екземпляр pptxgen, макети слайдів, допоміжні функції та іконки.
// Модуль створює один екземпляр презентації на процес: build.js будує одну колоду за запуск.
const pptxgen = require("pptxgenjs");
const path = require("path");
const React = require("react");
const ReactDOMServer = require("react-dom/server");
const sharp = require("sharp");
const fa = require("react-icons/fa6");
const { HEX, THEME } = require("./theme");

const THESIS = path.resolve(__dirname, "..", "..");

const pres = new pptxgen();
pres.layout = "LAYOUT_WIDE"; // 13.333 x 7.5
pres.theme = { headFontFace: THEME.headFontFace, bodyFontFace: THEME.bodyFontFace };
pres.title = "Інструментальне середовище для автоматизованого трасування вимог";
pres.author = "Імя Фамілія По батькові";
const C = pres.SchemeColor;
const W = 13.333;

// ---------- layouts ----------
// Тло темних слайдів – діагональний градієнт (рендериться sharp у PNG, тож детермінований).
async function gradient(c1, c2) {
  const svg = `<svg xmlns="http://www.w3.org/2000/svg" width="1600" height="900"><defs><linearGradient id="g" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#${c1}"/><stop offset="1" stop-color="#${c2}"/></linearGradient></defs><rect width="1600" height="900" fill="url(#g)"/></svg>`;
  return "image/png;base64," + (await sharp(Buffer.from(svg)).png().toBuffer()).toString("base64");
}
function defineLayouts(darkBg) {
pres.defineSlideMaster({
  title: "DARK",
  background: { data: darkBg },
  objects: [],
});
pres.defineSlideMaster({
  title: "CONTENT",
  background: { color: HEX.white },
  margin: [0.5, 0.6, 0.6, 0.6],
  objects: [
    { placeholder: { options: { name: "title", type: "title", x: 0.6, y: 0.6, w: 12.1, h: 0.7,
      fontFace: THEME.headFontFace, fontSize: 28, color: C.text2, align: "left", valign: "middle", margin: 0 }, text: "" } },
  ],
  slideNumber: { x: 12.25, y: 7.0, w: 0.5, h: 0.3, fontSize: 10, color: HEX.gray, align: "right" },
});
}

// ---------- helpers ----------
let seq = 0;
const A = (name) => `a_${String(++seq).padStart(2, "0")}_${name}`; // новий крок анімації
const G = (name) => `a_${String(seq).padStart(2, "0")}_${name}`;   // з’являється разом із попереднім кроком
const resetSeq = () => { seq = 0; };

async function icon(Comp, color, size = 256) {
  const svg = ReactDOMServer.renderToStaticMarkup(React.createElement(Comp, { color: "#" + color, size: String(size) }));
  const buf = await sharp(Buffer.from(svg)).png().toBuffer();
  return "image/png;base64," + buf.toString("base64");
}

function addContent(title, section) {
  const s = pres.addSlide({ masterName: "CONTENT", sectionTitle: section });
  s.addText((section === "Висновки" ? "Підсумки" : section).toUpperCase(), { x: 0.6, y: 0.32, w: 6, h: 0.3, fontSize: 11, bold: true, color: HEX.pri, charSpacing: 3, margin: 0, isTextBox: true });
  s.addText(title, { placeholder: "title" });
  resetSeq();
  return s;
}

function card(s, x, y, w, h, opts = {}) {
  s.addShape(pres.shapes.ROUNDED_RECTANGLE, {
    x, y, w, h, rectRadius: 0.16, fill: { color: opts.fill || HEX.tint },
    line: { color: opts.line || opts.fill || HEX.tint, width: opts.lineW || 0.75 },
    shadow: opts.shadow ? { type: "outer", color: "1E2240", opacity: 0.10, blur: 12, offset: 3, angle: 90 } : undefined,
    objectName: opts.name,
  });
}

function numCircle(s, n, x, y, d = 0.55, fill = HEX.pri, name) {
  s.addText(String(n), { x, y, w: d, h: d, shape: pres.shapes.OVAL, fill: { color: fill }, color: HEX.white,
    fontFace: THEME.headFontFace, fontSize: 18, align: "center", valign: "middle", margin: 0, isTextBox: true, objectName: name });
}

// Ланцюжок вузлів – мотив «граф зв’язків» на темних слайдах.
function graphMotif(s, ox, oy, scale = 1) {
  const nodes = [[0, 1.2], [1.4, 0.3], [1.6, 2.1], [3.0, 1.1], [3.3, 2.9], [4.4, 0.2], [4.7, 2.0]];
  const edges = [[0, 1], [0, 2], [1, 3], [2, 3], [3, 4], [3, 5], [3, 6], [4, 6], [1, 5]];
  for (const [a, b] of edges) {
    const [x1, y1] = nodes[a], [x2, y2] = nodes[b];
    s.addShape(pres.shapes.LINE, { x: ox + Math.min(x1, x2) * scale, y: oy + Math.min(y1, y2) * scale,
      w: Math.abs(x2 - x1) * scale || 0.001, h: Math.abs(y2 - y1) * scale || 0.001,
      flipV: (x2 - x1) * (y2 - y1) < 0, line: { color: HEX.motifLine, width: 1.25 } });
  }
  nodes.forEach(([x, y], i) => {
    const d = (i === 3 ? 0.42 : 0.26) * scale;
    s.addShape(pres.shapes.OVAL, { x: ox + x * scale - d / 2, y: oy + y * scale - d / 2, w: d, h: d,
      fill: { color: i === 3 ? HEX.acc : (i % 2 ? HEX.pri : HEX.motifNode) }, line: { color: HEX.ink2, width: 2 } });
  });
}

// Альтернативний текст – назва файлу діаграми; без нього pptxgenjs записує в опис картинки абсолютний локальний шлях.
const altText = (file) => path.basename(file, path.extname(file)).replace(/-/g, " ");

function img(file, x, y, w, aspect, name) {
  return { path: path.join(THESIS, file), altText: altText(file), x, y, w, h: w / aspect, objectName: name };
}

// Картка з діаграмою: зображення вписується в картку зі збереженням пропорцій і центрується.
function diagramCard(s, file, aspect, x, y, w, h, name, pad = 0.18) {
  card(s, x, y, w, h, { fill: HEX.white, line: HEX.line, name });

  let iw = w - 2 * pad, ih = iw / aspect;
  if (ih > h - 2 * pad) { ih = h - 2 * pad; iw = ih * aspect; }
  s.addImage({ path: path.join(THESIS, file), altText: altText(file), x: x + (w - iw) / 2, y: y + (h - ih) / 2, w: iw, h: ih });
}

// Нумерований список праворуч від діаграми: кружечок і текст з’являються разом.
function stepList(s, items, x, y, w, rowH) {
  items.forEach(([h, t], i) => {
    const yy = y + i * rowH;
    numCircle(s, i + 1, x, yy + 0.1, 0.45, HEX.pri, A(`step${i}`));
    s.addText([{ text: h, options: { bold: true, breakLine: true } }, { text: t, options: { color: HEX.muted, fontSize: 12 } }],
      { x: x + 0.65, y: yy, w: w - 0.65, h: rowH - 0.1, fontSize: 14, color: HEX.text, margin: 0, valign: "top", isTextBox: true, objectName: G(`stepT${i}`) });
  });
}

function sub(t) { return { text: t, options: { subscript: true } }; }
function runs(parts, base) {
  return parts.map((p) => (typeof p === "string" ? { text: p, options: { ...base } } : { text: p.text, options: { ...base, ...p.options } }));
}

// Макети й іконки потребують асинхронного рендерингу (sharp), тому їх готує окремий виклик.
async function init() {
  defineLayouts(await gradient(HEX.ink, HEX.ink2));
  const ic = {
    warn: await icon(fa.FaTriangleExclamation, HEX.acc),
    link: await icon(fa.FaLinkSlash, HEX.acc),
    target: await icon(fa.FaBullseye, HEX.white),
    react: await icon(fa.FaReact, HEX.white),
    py: await icon(fa.FaPython, HEX.white),
    brain: await icon(fa.FaBrain, HEX.white),
    db: await icon(fa.FaDatabase, HEX.white),
    docker: await icon(fa.FaDocker, HEX.white),
    file: await icon(fa.FaFileLines, HEX.pri),
    mic: await icon(fa.FaMicrophoneLines, HEX.pri),
    git: await icon(fa.FaGithub, HEX.pri),
  };
  return { pres, C, W, HEX, THEME, A, G, resetSeq, addContent, card, numCircle, graphMotif, img, diagramCard, stepList, sub, runs, ic };
}

module.exports = { pres, init };
