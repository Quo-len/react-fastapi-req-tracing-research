import { expect, test, type Page } from "@playwright/test";
import {
  atTau,
  best,
  expectCells,
  methodLabel,
  rowByHeader,
  uk,
} from "./snapshot";

const methods = ["tfidf", "bert", "aoc", "rae", "hybrid", "hybrid_rae"];

async function run(page: Page) {
  await page.getByRole("button", { name: "Запустити трасування" }).click();
  await expect(page.getByText("Порівняння методів")).toBeVisible({
    timeout: 150_000,
  });
}

test.describe("Трасування: кандидатні зв’язки на M-prepared", () => {
  test.beforeEach(async ({ page }) => {
    await page.goto("/lab?dataset=M&mode=prepared");
    await expect(
      page.getByText("Потрібен запуск для поточних параметрів"),
    ).toBeVisible();
  });

  test("спільний поріг 0,45: метрики всіх методів збігаються з таблицею 4.4", async ({
    page,
  }) => {
    await page.getByLabel("Поріг τ").fill("0.45");
    await run(page);
    for (const m of methods) {
      const r = atTau("M-prepared", m, 0.45);
      await expectCells(rowByHeader(page, methodLabel[m]), [
        uk(0.45, 2),
        uk(r.precision),
        uk(r.recall),
        uk(r.f1),
        `${r.tp} / ${r.fp} / ${r.fn}`,
      ]);
    }
    const hybrid = atTau("M-prepared", "hybrid", 0.45);
    await expect(
      page.getByRole("radio", { name: `Зв’язки (${hybrid.candidates})` }),
    ).toBeVisible();

    await page.getByRole("radio", { name: "В еталоні (TP)" }).click();
    await expect(
      page.locator("tbody tr", { hasText: "TP · в еталоні" }),
    ).toHaveCount(hybrid.tp);
    await page.getByRole("radio", { name: "Поза еталоном (FP)" }).click();
    await expect(
      page.locator("tbody tr", { hasText: "FP · поза еталоном" }),
    ).toHaveCount(hybrid.fp);
  });

  test("вкладки матриці, графа та вікно пари", async ({ page }) => {
    await page.getByLabel("Поріг τ").fill("0.45");
    await run(page);
    await page.locator("tbody button", { hasText: "↔" }).first().click();
    const dialog = page.getByRole("dialog");
    await expect(dialog.getByText("Зміст вибраної пари")).toBeVisible();
    await expect(
      dialog.getByText("кандидат за поточним порогом"),
    ).toBeVisible();
    await page.keyboard.press("Escape");
    await expect(dialog).toBeHidden();

    await page.getByRole("radio", { name: "Матриця" }).click();
    await expect(page.locator("table.text-xs thead th")).toHaveCount(61); // ID + 60 requirements

    await page.getByRole("radio", { name: "Граф" }).click();
    await expect(page.getByLabel("Фокус графа")).toBeVisible();
    await page.getByLabel("Фокус графа").selectOption("all");
    await expect(page.locator(".react-flow__node").first()).toBeVisible();
  });

  test("калібрування порогу дає оптимуми таблиці 4.4", async ({ page }) => {
    await page.getByRole("radio", { name: "Калібрувати кожен метод" }).click();
    await expect(page.getByLabel("Поріг τ")).toBeDisabled();
    await run(page);
    for (const m of methods) {
      const r = best("M-prepared", m);
      await expectCells(rowByHeader(page, methodLabel[m]), [
        uk(r.tau, 2),
        uk(r.precision),
        uk(r.recall),
        uk(r.f1),
      ]);
    }
  });

  test("порівняння з auto показує F1 обох режимів (таблиці 4.4 і 4.5)", async ({
    page,
  }) => {
    await page.getByRole("radio", { name: "Калібрувати кожен метод" }).click();
    await run(page);
    await page.getByRole("button", { name: "Порівняти з auto" }).click();
    await expect(
      page.getByText("Prepared та auto · однакові налаштування запуску"),
    ).toBeVisible({ timeout: 150_000 });
    const table = page
      .getByRole("heading", {
        name: "Prepared та auto · однакові налаштування запуску",
      })
      .locator("xpath=following-sibling::table[1]");
    for (const m of methods) {
      await expectCells(rowByHeader(table, methodLabel[m]), [
        uk(best("M-prepared", m).f1),
        uk(best("M-auto", m).f1),
      ]);
    }
  });

  test("некоректні параметри блокують запуск", async ({ page }) => {
    const button = page.getByRole("button", { name: "Запустити трасування" });
    await page.getByLabel("Поріг τ").fill("1.5");
    await expect(
      page.getByText("Оберіть хоча б один метод і введіть числа від 0 до 1."),
    ).toBeVisible();
    await expect(button).toBeDisabled();
    await page.getByLabel("Поріг τ").fill("0.45");
    await expect(button).toBeEnabled();
    for (const m of methods)
      await page
        .getByRole("checkbox", { name: methodLabel[m], exact: true })
        .uncheck();
    await expect(button).toBeDisabled();
  });
});
