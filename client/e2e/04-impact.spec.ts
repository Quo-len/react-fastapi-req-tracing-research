import { expect, test, type Page } from "@playwright/test";
import { methodLabel, rowByFirstCell, snapshot, uk } from "./snapshot";

const methods = ["tfidf", "bert", "aoc", "hybrid"];

async function calculate(page: Page) {
  await page.getByRole("button", { name: "Розрахувати вектор впливу" }).click();
  await expect(page.getByText("IR — повнота виявлення впливу")).toBeVisible({
    timeout: 150_000,
  });
}

async function expectScenario(page: Page, name: string, available: number) {
  const impact = snapshot.impact[name].methods;
  const hybrid = impact.hybrid_bert_aoc;
  const card = (label: string) =>
    page.locator("div", { has: page.getByText(label, { exact: true }) }).last();
  await expect(card("IR — повнота виявлення впливу")).toContainText(
    `${uk(hybrid.ida * 100, 1)}%`,
  );
  await expect(card("SSR — скорочення простору пошуку")).toContainText(
    `${uk(hybrid.search_reduction_percent, 1)}%`,
  );
  await expect(
    page.getByText(
      `${hybrid.predicted_count} із ${available} вимог для перегляду`,
    ),
  ).toBeVisible();
  for (const m of methods) {
    const x =
      impact[
        (
          {
            tfidf: "baseline_tfidf",
            bert: "baseline_bert",
            aoc: "struct_aoc",
            hybrid: "hybrid_bert_aoc",
          } as Record<string, string>
        )[m]
      ];
    const row = rowByFirstCell(page, methodLabel[m]);
    await expect(row.locator("td").nth(1)).toHaveText(String(x.tp));
    await expect(row.locator("td").nth(2)).toHaveText(String(x.fp));
    await expect(row.locator("td").nth(3)).toHaveText(String(x.fn));
    await expect(row.locator("td").nth(4)).toHaveText(`${uk(x.ida * 100, 1)}%`);
    await expect(row.locator("td").nth(5)).toHaveText(
      `${uk(x.search_reduction_percent, 1)}%`,
    );
    await expect(row.locator("td").nth(6)).toHaveText(
      String(x.predicted_count),
    );
  }
}

test.describe("Зміни вимог: сценарії впливу", () => {
  test.beforeEach(async ({ page }) => {
    await page.goto("/impact?dataset=M&mode=prepared");
    await expect(page.getByLabel("Сценарій")).toBeVisible();
  });

  test("додавання REQ-NEW-01 відтворює таблицю 4.10", async ({ page }) => {
    await expect(page.getByLabel("Сценарій")).toHaveValue("scenario-new-01");
    await calculate(page);
    await expectScenario(page, "M-prepared", 60);
    await expect(page.getByText("Еталонний зв’язок").first()).toBeVisible();
  });

  test("модифікація REQ-S-13 відтворює таблицю 4.10", async ({ page }) => {
    await page
      .getByLabel("Сценарій")
      .selectOption({ label: "REQ-S-13 · Модифікація" });
    await expect(page.getByText("Еталонних залежностей: 8.")).toBeVisible();
    await calculate(page);
    await expectScenario(page, "M-mod-REQ-S-13", 59);
  });

  test("додавання REQ-NEW-01 у режимі auto відтворює рядок M-auto таблиці 4.10", async ({
    page,
  }) => {
    await page.goto("/impact?dataset=M&mode=auto");
    await expect(page.getByLabel("Сценарій")).toHaveValue("scenario-new-01");
    await calculate(page);
    await expectScenario(page, "M-auto", 60);
    await expect(
      page.getByText("AOC вилучено автоматично.", { exact: false }),
    ).toBeVisible();
  });

  test("додавання NEW-ENG-01 на Eng-auto відтворює таблицю 4.10", async ({
    page,
  }) => {
    await page.goto("/impact?dataset=Eng&mode=auto");
    await expect(page.getByLabel("Сценарій")).toHaveValue(
      "scenario-eng-new-01",
    );
    await expect(
      page.getByText(
        "Еталонних залежностей: 3. Сценарій призначений для набору Eng.",
      ),
    ).toBeVisible();
    await calculate(page);
    await expectScenario(page, "Eng-auto", 50);
  });

  test("сценарії іншого набору недоступні", async ({ page }) => {
    await expect(
      page.getByRole("option", { name: "NEW-ENG-01 · Додавання" }),
    ).toBeDisabled();
    await page.goto("/impact?dataset=Eng&mode=auto");
    await expect(
      page.getByRole("option", { name: "REQ-NEW-01 · Додавання" }),
    ).toBeDisabled();
  });

  test("власна вимога без еталона: метрики якості не оцінюються", async ({
    page,
  }) => {
    await page.getByLabel("Сценарій").selectOption("custom");
    const button = page.getByRole("button", {
      name: "Розрахувати вектор впливу",
    });
    await expect(button).toBeDisabled();
    await page
      .getByLabel("Текст нової або зміненої вимоги")
      .fill(
        "Система повинна надсилати сповіщення адміністратору після блокування облікового запису.",
      );
    await page.getByLabel("Компонент").fill("Автентифікація та доступ");
    await page
      .getByRole("checkbox", { name: "Задати поля AOC вручну" })
      .check();
    await page.getByLabel("Дія", { exact: true }).fill("надсилати");
    await page
      .getByLabel("Об’єкт", { exact: true })
      .fill("сповіщення адміністратору");
    await page
      .getByLabel("Умова", { exact: true })
      .fill("після блокування облікового запису");
    await calculate(page);
    await expect(
      page.getByText("Для власної вимоги еталон не заданий"),
    ).toBeVisible();
    await expect(page.getByText("AOC введено вручну.")).toBeVisible();
  });

  test("модифікація власної вимоги вимагає вибору цілі", async ({ page }) => {
    await page.getByLabel("Сценарій").selectOption("custom");
    await page.getByRole("radio", { name: "Модифікація" }).click();
    const target = page.getByLabel("Вимога для модифікації");
    await expect(target).toBeVisible();
    await expect(
      page.getByRole("button", { name: "Розрахувати вектор впливу" }),
    ).toBeDisabled();
    await target.selectOption({ index: 1 });
    await expect(
      page.getByLabel("Текст нової або зміненої вимоги"),
    ).not.toHaveValue("");
    await calculate(page);
    await expect(page.getByText(/із 59 вимог для перегляду/)).toBeVisible();
  });
});
