import { expect, test } from "@playwright/test";

const pages: [string, string, RegExp][] = [
  ["Проєкти", "/projects", /Проєкти/],
  ["Набори", "/data", /Вимоги та їх структура/],
  ["Трасування", "/lab", /Кандидатні зв’язки/],
  ["Параметри", "/sweep", /Параметричний пошук/],
  ["Перенесення", "/transfer", /Перенесення параметрів/],
  ["Зміни вимог", "/impact", /Зміни вимог/],
  ["Швидкодія", "/benchmark", /Швидкодія розрахункового ядра/],
  ["Журнал", "/runs", /Журнал розрахунків/],
];

test("кореневий шлях відкриває стенд трасування", async ({ page }) => {
  await page.goto("/");
  await expect(page).toHaveURL(/\/lab/);
  await expect(
    page.getByRole("heading", { name: "Кандидатні зв’язки" }),
  ).toBeVisible();
});

test("кожен пункт лівого меню відкриває свою сторінку", async ({ page }) => {
  await page.goto("/lab");
  for (const [label, path, title] of pages) {
    await page.getByRole("link", { name: label, exact: true }).click();
    await expect(page).toHaveURL(new RegExp(path));
    await expect(page.getByText(title).first()).toBeVisible();
  }
});

test("невідомий шлях повертає на стенд", async ({ page }) => {
  await page.goto("/no-such-page");
  await expect(page).toHaveURL(/\/lab/);
});
