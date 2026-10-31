import { expect, test } from "@playwright/test";

test("тест продуктивності будує таблицю для N = 20…300", async ({ page }) => {
  await page.goto("/benchmark");
  const repeats = page.getByLabel("Кількість повторів");
  const button = page.getByRole("button", {
    name: "Запустити тест продуктивності",
  });
  await repeats.fill("1");
  await expect(button).toBeDisabled();
  await repeats.fill("2");
  await expect(button).toBeEnabled();
  await button.click();
  await expect(page.getByText("Детальні заміри")).toBeVisible({
    timeout: 170_000,
  });
  const rows = page.locator("table").last().locator("tbody tr");
  await expect(rows).toHaveCount(6);
  for (const [i, n] of [20, 60, 100, 150, 200, 300].entries()) {
    await expect(rows.nth(i).locator("th")).toHaveText(String(n));
    await expect(rows.nth(i).locator("td").nth(2)).toHaveText(
      /^\d+,\d{4} ± \d+,\d{4}$/,
    );
  }
});

test.describe("Журнал розрахунків", () => {
  test.beforeEach(async ({ request }) => {
    const res = await request.post("/lab/run", {
      data: {
        dataset: "S",
        mode: "prepared",
        methods: ["hybrid"],
        alpha: 0.6,
        tau: 0.45,
        tau_mode: "manual",
      },
    });
    expect(res.ok()).toBeTruthy();
  });

  test("фільтри, перегляд і видалення запуску", async ({ page }) => {
    await page.goto("/runs");
    await page.getByLabel("Набір вимог").selectOption("S");
    await page
      .getByLabel("Метод")
      .selectOption({ label: "Гібрид SBERT + AOC" });
    const rows = page.locator("tbody tr");
    await expect(rows.first()).toContainText("Гібрид SBERT + AOC");
    const before = await rows.count();

    await rows.first().getByRole("button", { name: "Переглянути" }).click();
    const details = page.getByRole("dialog");
    await expect(details.getByText("Деталі запуску")).toBeVisible();
    await expect(details.getByText("Задано вручну")).toBeVisible();
    await page.keyboard.press("Escape");

    await rows.first().getByRole("button", { name: "Видалити" }).click();
    await expect(page.getByText("Видалити розрахунок?")).toBeVisible();
    await page.getByRole("button", { name: "Скасувати" }).click();
    await expect(rows).toHaveCount(before);

    await rows.first().getByRole("button", { name: "Видалити" }).click();
    await page.getByRole("button", { name: "Підтвердити видалення" }).click();
    await expect(page.getByText("Запуск видалено")).toBeVisible();
    if (before > 1) await expect(rows).toHaveCount(before - 1);
    else await expect(page.getByText("Запусків не знайдено")).toBeVisible();
  });

  test("експорт журналу віддає CSV", async ({ page }) => {
    await page.goto("/runs");
    const [download] = await Promise.all([
      page.waitForEvent("download"),
      page.getByRole("link", { name: "Експорт усього журналу в CSV" }).click(),
    ]);
    expect(download.suggestedFilename()).toMatch(/\.csv$/);
  });
});
