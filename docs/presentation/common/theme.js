// Палітра й тема презентації: спільні для слайдів і для postprocess.py (через JSON-файл теми).
// М’яка палітра «індиго + корал»: індиго – основний колір, корал – акцент для головного результату.
const HEX = {
  ink: "1E2240", ink2: "2B3170", pri: "4B5BD7", priDark: "3442A8", priSoft: "DDE1FA", priLight: "AEB6F0", tint: "F4F5FC",
  acc: "E8784A", accText: "C2562A", accSoft: "FCE6DC", text: "1E2233", muted: "646A80", line: "DADDEB",
  gray: "B7BBC9", onDark: "BCC2EE", motifLine: "4A548F", motifNode: "8E9AF0", grid: "E6E8F0", white: "FFFFFF",
};
const THEME = {
  name: "Трасування вимог",
  headFontFace: "Segoe UI Semibold",
  bodyFontFace: "Segoe UI",
  colors: {
    dk1: HEX.text, lt1: HEX.white, dk2: HEX.ink, lt2: HEX.tint,
    accent1: HEX.pri, accent2: HEX.acc, accent3: HEX.priDark, accent4: HEX.muted,
    accent5: HEX.priSoft, accent6: HEX.accSoft, hlink: HEX.priDark, folHlink: HEX.ink2,
  },
};

module.exports = { HEX, THEME };
