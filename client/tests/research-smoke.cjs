const { chromium } = require(process.argv[2] || "playwright");
const assert = require("node:assert/strict");
const base = process.env.RESEARCH_BASE_URL || "http://127.0.0.1:5175";
(async () => {
  const browser = await chromium.launch({
    headless: true,
    executablePath: process.env.PLAYWRIGHT_CHROMIUM_EXECUTABLE_PATH,
  });
  const page = await browser.newPage({
    viewport: { width: 1440, height: 1000 },
  });
  const errors = [];
  page.on("pageerror", (e) => errors.push(e.message));
  let kind = "",
    polls = 0,
    deleted = false;
  const run = {
    id: "run-123456",
    created_at: "2026-11-19T10:00:00",
    dataset: "M",
    mode: "prepared",
    method: "hybrid",
    alpha: 0.6,
    tau: 0.42,
    tau_source: "manual",
    model_name: "test-model",
    metrics: { f1: 0.47, precision: 0.4, recall: 0.6, fdr: 0.6 },
    runtime_ms: 32,
    n_links: 31,
  };
  await page.route("**/*", async (route) => {
    const req = route.request(),
      url = new URL(req.url()),
      p = url.pathname;
    if (req.isNavigationRequest() || /\.(tsx?|jsx?|css)|@|node_modules/.test(p))
      return route.continue();
    let data;
    if (p === "/datasets")
      data = ["S", "M", "Eng", "Rent", "L"].map((id) => ({
        id,
        name: id,
        modes: id === "Eng" ? ["auto"] : ["prepared", "auto"],
        is_benchmark_only: id === "L",
        n_requirements: 60,
        n_components: 4,
        n_pairs: 1770,
        n_ground_truth: 110,
      }));
    else if (p === "/health") data = { status: "ok", model_loaded: true };
    else if (p === "/impact/scenarios")
      data = [
        {
          id: "scenario-new-01",
          type: "add",
          target_requirement_id: "REQ-NEW-01",
          component: "Access",
          text: "Test requirement",
          expected_impact_count: 1,
          has_ground_truth: true,
        },
      ];
    else if (p === "/impact/run") {
      assert.equal(JSON.parse(req.postData()).guard_link_threshold, 0.42);
      data = {
        type: "add",
        candidate_method: "hybrid",
        runtime_ms: 32,
        has_ground_truth: true,
        methods: [
          {
            method: "hybrid",
            ida: 1,
            ssr: 50,
            precision: 0.5,
            candidates_count: 1,
            total_requirements: 2,
            tp: 1,
            fp: 0,
            fn: 0,
          },
        ],
        candidates: [
          {
            id: "R1",
            custom_id: "R1",
            component: "Access",
            text: "Candidate text",
            score: 0.8,
            status: "tp",
            reasons: [],
          },
        ],
      };
    } else if (
      ["/sweep", "/transfer", "/benchmark"].includes(p) &&
      req.method() === "POST"
    ) {
      kind = p.slice(1);
      polls = 0;
      data = { id: kind, status: "pending", progress: 0, type: kind };
    } else if (p.startsWith("/jobs/")) {
      polls++;
      let result;
      if (kind === "sweep")
        result = {
          dataset: "M",
          mode: "prepared",
          alphas: [0, 0.6],
          taus: [0.4, 0.45],
          heatmap: [
            [
              { alpha: 0, tau: 0.4, f1: 0.2 },
              { alpha: 0, tau: 0.45, f1: 0.3 },
            ],
            [
              { alpha: 0.6, tau: 0.4, f1: 0.47, fdr: 0.6 },
              { alpha: 0.6, tau: 0.45, f1: 0.4 },
            ],
          ],
          max_f1: 0.47,
        };
      if (kind === "transfer")
        result = {
          source: "M-auto",
          rows: ["bert", "hybrid"].map((method) => ({
            method,
            source_tau: 0.4,
            source_f1: 0.4,
            targets: {
              Eng: { mode: "auto", f1: 0.2 },
              Rent: { mode: "auto", f1: 0.35 },
            },
          })),
        };
      if (kind === "benchmark")
        result = {
          sizes: [20, 60],
          repeats: 5,
          table: [20, 60].map((n) => ({
            n,
            pairs: (n * (n - 1)) / 2,
            stats: Object.fromEntries(
              ["tfidf", "bert", "hybrid"].map((m) => [
                m,
                { mean_ms: 100, std_ms: 10, min_ms: 90, max_ms: 110 },
              ]),
            ),
          })),
        };
      data = {
        id: kind,
        type: kind,
        status: polls > 1 ? "completed" : "running",
        progress: polls > 1 ? 1 : 0.5,
        result: polls > 1 ? result : null,
      };
    } else if (p === "/runs") data = deleted ? [] : [run];
    else if (p === "/runs/run-123456") {
      if (req.method() === "DELETE") {
        deleted = true;
        data = { message: "deleted" };
      } else data = run;
    } else return route.continue();
    await route.fulfill({ json: data });
  });
  for (const [path, button, title] of [
    ["sweep", "Запустити параметричний пошук", "Сітка F1-міри"],
    [
      "transfer",
      "Запустити оцінювання перенесення",
      "Якість прямого перенесення",
    ],
    ["benchmark", "Запустити тест продуктивності", "Детальні заміри"],
  ]) {
    await page.goto(`${base}/${path}?dataset=M&mode=prepared`);
    await page.getByRole("button", { name: button, exact: true }).click();
    await page.getByText(title, { exact: true }).waitFor();
    assert(polls >= 2);
  }
  await page.goto(`${base}/impact?dataset=M&mode=prepared`);
  await page.locator("#impact-scenario").selectOption("scenario-new-01");
  await page.getByRole("button", { name: "Розрахувати вектор впливу" }).click();
  await page.getByText("Candidate text", { exact: false }).waitFor();
  await page.goto(`${base}/runs`);
  await page
    .getByRole("button", { name: "Переглянути запуск run-123456", exact: true })
    .click();
  await page.getByText("test-model", { exact: true }).waitFor();
  await page.keyboard.press("Escape");
  await page
    .getByRole("button", { name: "Видалити запуск run-123456", exact: true })
    .click();
  await page.getByRole("button", { name: "Підтвердити видалення" }).click();
  await page.getByText("Запусків не знайдено", { exact: true }).waitFor();
  await page.route("**/sweep", async (route) => {
    if (route.request().method() !== "POST") return route.fallback();
    await route.fulfill({
      json: {
        id: "failed-job",
        type: "sweep",
        status: "failed",
        progress: 0,
        error: "Контрольована помилка розрахунку",
      },
    });
  });
  await page.route("**/jobs/failed-job", (route) =>
    route.fulfill({
      json: {
        id: "failed-job",
        type: "sweep",
        status: "failed",
        progress: 0,
        error: "Контрольована помилка розрахунку",
      },
    }),
  );
  await page.goto(`${base}/sweep?dataset=M&mode=prepared`);
  await page
    .getByRole("button", { name: "Запустити параметричний пошук", exact: true })
    .click();
  await page
    .getByText("Контрольована помилка розрахунку", { exact: true })
    .first()
    .waitFor();
  assert.equal(
    await page
      .getByRole("button", {
        name: "Запустити параметричний пошук",
        exact: true,
      })
      .isEnabled(),
    true,
  );
  assert.deepEqual(errors, []);
  await browser.close();
  console.log(
    "PASS: five routes, job polling/results, impact payload/candidates, run detail/delete; no browser errors.",
  );
})().catch((e) => {
  console.error(e);
  process.exit(1);
});
