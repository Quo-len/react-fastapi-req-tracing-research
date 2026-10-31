const { chromium } = require(process.argv[2] || "playwright");
const assert = require("node:assert/strict");
const { spawn } = require("node:child_process");
const fs = require("node:fs");
const path = require("node:path");
const http = require("node:http");
const root = path.resolve(__dirname, "../..");
const artifacts = path.join(root, ".test-runs/defense");
fs.mkdirSync(artifacts, { recursive: true });
const base =
  process.env.DEFENSE_BASE_URL ||
  (process.env.DEFENSE_ISOLATED
    ? "http://127.0.0.1:5175"
    : "http://127.0.0.1:5173");
let api, preview, browser, activePage;

async function isolatedServers() {
  const python =
    process.env.DEFENSE_PYTHON ||
    path.join(
      root,
      "server/venv",
      process.platform === "win32" ? "Scripts/python.exe" : "bin/python",
    );
  const log = fs.openSync(path.join(artifacts, "api.log"), "w");
  api = spawn(
    python,
    ["-m", "uvicorn", "main:app", "--host", "127.0.0.1", "--port", "8011"],
    {
      cwd: path.join(root, "server"),
      windowsHide: true,
      env: {
        ...process.env,
        DATABASE_URL: "sqlite+aiosqlite:///:memory:",
        HF_HUB_OFFLINE: "1",
        TRANSFORMERS_OFFLINE: "1",
        PYTHONUTF8: "1",
      },
      stdio: ["ignore", log, log],
    },
  );
  api.on("error", (error) => console.error(error));
  const deadline = Date.now() + 180000;
  while (true) {
    if (api.exitCode !== null)
      throw new Error(
        `API exited: ${fs.readFileSync(path.join(artifacts, "api.log"), "utf8")}`,
      );
    try {
      if ((await fetch("http://127.0.0.1:8011/health")).ok) break;
    } catch {}
    if (Date.now() > deadline)
      throw new Error("API readiness timeout; see api.log");
    await new Promise((resolve) => setTimeout(resolve, 500));
  }
  const dist = path.join(root, "client/dist");
  preview = http.createServer((req, res) => {
    if (
      req.headers.accept?.includes("text/html") ||
      req.url.startsWith("/assets/") ||
      req.url === "/favicon.svg"
    ) {
      const relative = req.url.startsWith("/assets/")
        ? req.url.split("?")[0].slice(1)
        : "index.html";
      const file = path.resolve(dist, relative);
      if (!file.startsWith(dist + path.sep) || !fs.existsSync(file)) {
        res.writeHead(404);
        return res.end();
      }
      res.setHeader(
        "Content-Type",
        file.endsWith(".js")
          ? "application/javascript"
          : file.endsWith(".css")
            ? "text/css"
            : "text/html",
      );
      return fs.createReadStream(file).pipe(res);
    }
    const proxy = http.request(
      {
        hostname: "127.0.0.1",
        port: 8011,
        path: req.url,
        method: req.method,
        headers: req.headers,
      },
      (upstream) => {
        res.writeHead(upstream.statusCode, upstream.headers);
        upstream.pipe(res);
      },
    );
    proxy.on("error", (error) => {
      res.writeHead(502);
      res.end(error.message);
    });
    req.pipe(proxy);
  });
  await new Promise((resolve, reject) => {
    preview.once("error", reject);
    preview.listen(5175, "127.0.0.1", resolve);
  });
}

(async () => {
  if (process.env.DEFENSE_ISOLATED) await isolatedServers();
  browser = await chromium.launch({
    headless: true,
    executablePath: process.env.PLAYWRIGHT_CHROMIUM_EXECUTABLE_PATH,
  });
  const page = await browser.newPage({
    viewport: { width: 1366, height: 768 },
  });
  activePage = page;
  page.setDefaultTimeout(30000);
  const errors = [],
    responses = [];
  page.on("pageerror", (e) => errors.push(e.message));
  page.on("response", (r) => {
    if (/\/(lab|impact)\/run$/.test(r.url())) responses.push(r);
  });
  const goto = (route) => page.goto(`${base}${route}?dataset=M&mode=prepared`);
  const screenshot = (name) =>
    page.screenshot({
      path: path.join(artifacts, `${name}.png`),
      fullPage: false,
    });
  const noOverflow = async () =>
    assert(
      await page.evaluate(
        () => document.documentElement.scrollWidth <= innerWidth + 1,
      ),
      "horizontal page overflow",
    );
  await goto("/data");
  await page.getByRole("heading", { name: "Вимоги та їх структура" }).waitFor();
  await page
    .getByText("M · 60 вимог · 4 компонентів", { exact: true })
    .waitFor();
  await page.getByRole("button", { name: "Приклад з умовою" }).click();
  await page
    .getByRole("button", { name: "Порівняти prepared та auto" })
    .click();
  await page
    .getByRole("heading", { name: "Ті самі вихідні дані · auto" })
    .waitFor();
  await screenshot("data");
  await noOverflow();
  await page.getByLabel("Пошук вимог").fill("no-such-requirement-xyz");
  await page.getByText("Вимог не знайдено", { exact: true }).waitFor();
  await page.getByLabel("Пошук вимог").fill("");
  await page.getByRole("link", { name: "2. Кандидатні зв’язки" }).click();
  assert.equal(responses.length, 0, "navigation must not run calculations");
  const runButton = page.getByRole("button", {
    name: "Запустити трасування",
    exact: true,
  });
  await page.getByLabel("Вага семантики α", { exact: true }).fill("2");
  assert(await runButton.isDisabled());
  await page.getByLabel("Вага семантики α", { exact: true }).fill("0.60");
  await page.getByRole("radio", { name: "Калібрувати кожен метод" }).click();
  const runResponse = page.waitForResponse(
    (r) => r.url().endsWith("/lab/run") && r.request().method() === "POST",
    { timeout: 120000 },
  );
  await runButton.click();
  assert(await runButton.isDisabled());
  const lab = await (await runResponse).json();
  assert.equal(lab.results.length, 5);
  assert.equal(lab.candidate_method, "hybrid");
  await page
    .getByRole("heading", { name: "Порівняння методів", exact: true })
    .waitFor();
  await screenshot("lab");
  await noOverflow();
  await page
    .getByRole("button", {
      name: `${lab.links[0].source_id} ↔ ${lab.links[0].target_id}`,
      exact: true,
    })
    .click();
  const dialog = page.getByRole("dialog");
  await dialog.getByText("Зміст вибраної пари").waitFor();
  assert.equal(await dialog.locator("article").count(), 2);
  await screenshot("pair");
  await page.keyboard.press("Escape");
  await page.getByRole("radio", { name: "Матриця", exact: true }).click();
  await page
    .getByTitle(`${lab.links[0].source_id} ↔ ${lab.links[0].target_id}`, {
      exact: true,
    })
    .click();
  await dialog.waitFor();
  await page.keyboard.press("Escape");
  await page.getByRole("radio", { name: "Граф", exact: true }).click();
  await page
    .locator(".react-flow__edge")
    .first()
    .waitFor({ state: "attached" });
  await page.locator(".react-flow").scrollIntoViewIfNeeded();
  await page.getByRole("button", { name: "Умістити", exact: true }).click();
  await page.waitForTimeout(900);
  await screenshot("graph");
  await noOverflow();
  assert.equal(
    await page.getByTitle("Видалити зв’язок", { exact: true }).count(),
    0,
  );
  await page
    .getByRole("button", { name: /^Відкрити пару / })
    .first()
    .click();
  await dialog.waitFor();
  await page.keyboard.press("Escape");
  await page
    .getByRole("button", { name: "Порівняти з auto", exact: true })
    .click();
  await page
    .getByRole("heading", {
      name: "Prepared та auto · однакові налаштування запуску",
    })
    .waitFor({ timeout: 120000 });
  await page.getByLabel("Вага семантики α", { exact: true }).fill("0.8");
  await page
    .getByText("Потрібен запуск для поточних параметрів", { exact: true })
    .waitFor();
  assert.equal(
    await page
      .getByRole("heading", { name: "Порівняння методів", exact: true })
      .count(),
    0,
  );
  await page
    .getByRole("radio", { name: "Спільний поріг", exact: true })
    .click();
  await page.getByLabel("Поріг τ", { exact: true }).fill("1");
  await runButton.click();
  await page.getByRole("radio", { name: /^Зв’язки \(/ }).click();
  await page
    .getByText("Кандидатних пар немає", { exact: true })
    .waitFor({ timeout: 120000 });
  await page.route("**/lab/run", (route) =>
    route.fulfill({
      status: 503,
      json: { detail: "Контрольована помилка API" },
    }),
  );
  await runButton.click();
  await page.getByText("Контрольована помилка API", { exact: true }).waitFor();
  await page.unroute("**/lab/run");
  await page.getByRole("button", { name: "Повторити", exact: true }).click();
  await page.getByText("Кандидатних пар немає", { exact: true }).waitFor();
  await page.getByRole("link", { name: "3. Зміна та вплив" }).click();
  await page.locator("#impact-scenario").selectOption("scenario-new-01");
  const impactButton = page.getByRole("button", {
    name: "Розрахувати вектор впливу",
  });
  const impactResponse = page.waitForResponse(
    (r) => r.url().endsWith("/impact/run"),
    { timeout: 120000 },
  );
  await impactButton.click();
  const impact = await (await impactResponse).json();
  assert.equal(impact.has_ground_truth, true);
  await page
    .getByRole("heading", { name: "Цільова вимога та структурні поля" })
    .waitFor();
  assert(impact.candidates.length > 0);
  await screenshot("impact");
  await noOverflow();
  await page.locator("#impact-scenario").selectOption("scenario-mod-s13");
  assert.equal(
    await page
      .getByRole("heading", { name: "Цільова вимога та структурні поля" })
      .count(),
    0,
  );
  const modResponse = page.waitForResponse(
    (r) => r.url().endsWith("/impact/run"),
    { timeout: 120000 },
  );
  await impactButton.click();
  const modified = await (await modResponse).json();
  assert(modified.methods.every((m) => m.total_requirements === 59));
  assert(modified.candidates.every((c) => c.id !== "REQ-S-13"));
  await page
    .getByRole("heading", { name: "Цільова вимога та структурні поля" })
    .waitFor();
  await page.locator("#impact-scenario").selectOption("custom");
  await page
    .getByLabel("Текст нової або зміненої вимоги")
    .fill(
      "Система повинна надсилати сповіщення після блокування облікового запису.",
    );
  await page
    .getByLabel("Компонент", { exact: true })
    .fill("Автентифікація та доступ");
  await page
    .getByText("Розширені параметри α, τ та GuardLink", { exact: true })
    .click();
  await page.getByLabel("Баланс α: числове значення").fill("2");
  assert(await impactButton.isDisabled());
  await page.getByLabel("Баланс α: числове значення").fill("0.6");
  const customResponse = page.waitForResponse(
    (r) => r.url().endsWith("/impact/run"),
    { timeout: 120000 },
  );
  await impactButton.click();
  const custom = await (await customResponse).json();
  assert.equal(custom.has_ground_truth, false);
  assert(custom.methods.every((m) => m.ida === null && m.precision === null));
  await page.getByText("не оцінено", { exact: true }).first().waitFor();
  await page.getByLabel("Текст нової або зміненої вимоги").fill(" ");
  assert(await impactButton.isDisabled());
  assert.equal(
    await page
      .getByRole("heading", { name: "Цільова вимога та структурні поля" })
      .count(),
    0,
  );
  await page.getByRole("link", { name: "4. Підсумок і журнал" }).click();
  await page
    .getByRole("button", { name: /^Переглянути запуск / })
    .first()
    .click();
  await page.getByRole("heading", { name: "Деталі запуску" }).waitFor();
  await screenshot("runs");
  await page.keyboard.press("Escape");
  const csv = await page.request.get(`${base}/runs/export`);
  assert(csv.ok() && csv.headers()["content-type"].includes("text/csv"));
  await page.goto(`${base}/lab?dataset=Eng&mode=prepared`);
  await page.waitForURL("**/lab?dataset=Eng&mode=auto");
  assert.equal(await page.locator("#global-mode-select").inputValue(), "auto");
  await page.locator("#global-dataset-select").selectOption("L");
  assert(await runButton.isDisabled());
  assert.deepEqual(errors, []);
  fs.writeFileSync(
    path.join(artifacts, "result.json"),
    JSON.stringify(
      {
        viewport: "1366x768",
        lab,
        impact,
        modified,
        custom,
        browserErrors: errors,
      },
      null,
      2,
    ),
  );
  console.log(
    "PASS: real API, data/AOC/RAE, five methods, prepared/auto, pairs/matrix/graph, add/modify/custom, journal/CSV, validation, empty results and stale-result protection at 1366x768.",
  );
  if (process.env.DEFENSE_RUN_RESEARCH_SMOKE) {
    await new Promise((resolve, reject) => {
      const child = spawn(
        process.execPath,
        [
          path.join(__dirname, "research-smoke.cjs"),
          process.argv[2] || "playwright",
        ],
        {
          windowsHide: true,
          stdio: "inherit",
          env: { ...process.env, RESEARCH_BASE_URL: base },
        },
      );
      child.on("error", reject);
      child.on("exit", (code) =>
        code === 0
          ? resolve()
          : reject(new Error(`Research smoke exited ${code}`)),
      );
    });
  }
})()
  .catch(async (error) => {
    console.error(error);
    if (activePage) {
      await activePage.screenshot({
        path: path.join(artifacts, "failure.png"),
      });
      fs.writeFileSync(
        path.join(artifacts, "failure.html"),
        await activePage.content(),
      );
    }
    process.exitCode = 1;
  })
  .finally(async () => {
    await browser?.close();
    if (preview) {
      preview.closeAllConnections();
      preview.close();
    }
    api?.kill();
  });
