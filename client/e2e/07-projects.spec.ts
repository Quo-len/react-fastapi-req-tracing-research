import path from "node:path";
import { expect, test, type Page } from "@playwright/test";
import { acceptDialogs, atTau, dataDir, uk } from "./snapshot";

test.describe.configure({ mode: "serial" });

const name = `E2E проєкт ${Date.now()}`;
let page: Page;

test.beforeAll(async ({ browser }, testInfo) => {
  const { baseURL, locale, viewport } = testInfo.project.use;
  page = await browser.newPage({ baseURL, locale, viewport });
  acceptDialogs(page);
});
test.afterAll(async () => {
  await page.close();
});

const tab = (label: string) =>
  page.getByRole("radio", { name: label, exact: true });
const metric = (label: string) =>
  page.locator("div", { has: page.getByText(label, { exact: true }) }).last();

test("створення проєкту", async () => {
  await page.goto("/projects");
  const create = page.getByRole("button", { name: "Створити" });
  await expect(create).toBeDisabled();
  await page.getByLabel("Назва").fill(name);
  await page.getByLabel("Опис").fill("Автоматичний тест інтерфейсу");
  await create.click();
  await expect(page.getByText(`Проєкт «${name}» створено`)).toBeVisible();
  await page.getByRole("link", { name, exact: true }).click();
  await expect(page.getByRole("heading", { name })).toBeVisible();
});

test("завантаження тестового набору M з еталоном", async () => {
  await expect(page.getByText("Вимог ще немає")).toBeVisible();
  await page.getByLabel("Набір", { exact: true }).selectOption("dataset_m");
  await page.getByRole("button", { name: "Завантажити набір" }).click();
  await expect(page.getByText("Вимоги (60)")).toBeVisible({ timeout: 60_000 });
  await expect(page.getByText(/Еталон проєкту: \d+ зв’язків/)).toBeVisible();
  await expect(metric("Вимог")).toContainText("60");
  await expect(metric("Компонентів")).toContainText("4");
});

test("пошук, додавання, редагування та видалення вимоги", async () => {
  await page.getByLabel("Пошук вимог").fill("REQ-S-13");
  await expect(page.locator("tbody tr")).toHaveCount(1);
  await page.getByLabel("Пошук вимог").fill("");

  await page.getByLabel("Ідентифікатор").fill("REQ-E2E-01");
  await page.getByLabel("Компонент").first().fill("Автентифікація та доступ");
  await page
    .getByLabel("Текст вимоги")
    .fill(
      "Система повинна надсилати сповіщення адміністратору після блокування облікового запису.",
    );
  await page.getByRole("button", { name: "Додати", exact: true }).click();
  await expect(page.getByText("Вимоги (61)")).toBeVisible();
  const row = page.locator("tbody tr", { hasText: "REQ-E2E-01" });
  await expect(row).toContainText("після блокування облікового запису"); // condition field was extracted

  await page.getByLabel("Ідентифікатор").fill("REQ-E2E-01");
  await expect(page.getByText("Такий ID уже є")).toBeVisible();
  await page.getByLabel("Ідентифікатор").fill("");

  await page.getByRole("button", { name: "Редагувати REQ-E2E-01" }).click();
  const dialog = page.getByRole("dialog");
  await dialog
    .getByLabel("Текст вимоги")
    .fill(
      "Система повинна надсилати сповіщення аудитору після блокування облікового запису.",
    );
  await dialog.getByRole("button", { name: "Зберегти" }).click();
  await expect(dialog).toBeHidden();
  await expect(row).toContainText("аудитору");

  await page.getByRole("button", { name: "Видалити REQ-E2E-01" }).click();
  await expect(page.getByText("Вимоги (60)")).toBeVisible();
});

test("запуск гібрида дає метрики таблиці 4.4", async () => {
  await tab("Трасування").click();
  await expect(page.getByLabel("Вага семантики α (гібрид)")).toHaveValue(
    "0.60",
  );
  await expect(page.getByLabel("Поріг τ")).toHaveValue("0.45");
  await page.getByRole("button", { name: "Запустити метод" }).click();
  const row = page
    .locator("tbody tr")
    .filter({ hasText: "Гібрид SBERT + AOC" })
    .first();
  await expect(row).toBeVisible({ timeout: 150_000 });
  const r = atTau("M-prepared", "hybrid", 0.45);
  const cells = row.locator("td");
  await expect(cells.nth(4)).toHaveText(String(r.candidates));
  await expect(cells.nth(5)).toHaveText(uk(r.precision));
  await expect(cells.nth(6)).toHaveText(uk(r.recall));
  await expect(cells.nth(7)).toHaveText(uk(r.f1));
  await expect(row).toContainText("Актуальний");
});

test("перегляд кандидатів і прийняття зв’язку", async () => {
  await page
    .locator("tbody tr")
    .filter({ hasText: "Гібрид SBERT + AOC" })
    .first()
    .getByRole("button", { name: "Кандидати" })
    .click();
  await expect(
    page.getByText(/Кандидатні зв’язки · Гібрид SBERT \+ AOC · τ = 0,45/),
  ).toBeVisible();
  await expect(page.getByText("TP", { exact: true }).first()).toBeVisible();
  await page.getByRole("button", { name: "Прийняти" }).first().click();
  await expect(page.getByText("У проєкті").first()).toBeVisible();
});

test("порівняння всіх методів додає запуски в історію", async () => {
  const runs = page
    .locator("tbody tr")
    .filter({ hasText: /Актуальний|Застарілий/ });
  const before = await runs.count();
  await page.getByRole("button", { name: "Порівняти всі методи" }).click();
  await expect(runs).toHaveCount(before + 5, { timeout: 170_000 });
  for (const m of ["TF-IDF", "SBERT", "AOC", "RAE"])
    await expect(runs.filter({ hasText: m }).first()).toBeVisible();
});

test("зв’язки проєкту: список, матриця та видалення", async () => {
  await tab("Зв’язки проєкту").click();
  await tab("Список").click();
  const applied = page.locator("tbody tr").filter({ hasText: "Застосований" });
  await expect(applied).toHaveCount(1);
  await expect(
    page.locator("tbody tr").filter({ hasText: "Ручний" }).first(),
  ).toBeVisible();
  await applied.getByRole("button", { name: "Видалити зв’язок" }).click();
  await expect(applied).toHaveCount(0);

  await tab("Матриця").click();
  const cell = page.locator("td button[title^='REQ-S-01 ↔ REQ-S-20']");
  const titleBefore = await cell.getAttribute("title");
  await cell.click();
  await expect(cell).not.toHaveAttribute("title", titleBefore!);
  await cell.click(); // toggle back
  await expect(cell).toHaveAttribute("title", titleBefore!);

  await tab("Граф").click();
  await expect(page.locator(".react-flow__node").first()).toBeVisible();
});

test("моделювання додавання та модифікації вимоги", async () => {
  await tab("Вплив змін").click();
  const run = page.getByRole("button", { name: "Розрахувати вплив" });
  await page
    .getByLabel("Текст нової вимоги")
    .fill(
      "Система повинна вимагати підтвердження через 2FA перед експортом конфіденційного звіту матриці або зміною ролей проекту.",
    );
  await page.getByLabel("Компонент").fill("Автентифікація та доступ");
  await run.click();
  await expect(metric("Доступних вимог")).toContainText("60", {
    timeout: 150_000,
  });
  const candidates = Number(
    await metric("Кандидатів").locator("p").last().innerText(),
  );
  expect(candidates).toBeGreaterThan(0);
  await expect(metric("Скорочення пошуку SSR")).toContainText(
    `${uk((1 - candidates / 60) * 100, 1)}%`,
  );

  await page.getByRole("radio", { name: "Модифікація наявної" }).click();
  const target = page.getByLabel("Вимога, що змінюється");
  const value = await target
    .locator("option", { hasText: /^REQ-S-13 · / })
    .getAttribute("value");
  await target.selectOption(value!);
  await expect(page.getByLabel("Нова редакція вимоги")).toHaveValue(/RBAC/);
  await run.click();
  await expect(metric("Доступних вимог")).toContainText("59", {
    timeout: 150_000,
  });
});

test("видалення проєкту", async () => {
  await page.goto("/projects");
  const row = page.locator("tbody tr", { hasText: name });
  await row.getByRole("button", { name: "Видалити" }).click();
  await expect(page.getByText("Проєкт видалено")).toBeVisible();
  await expect(row).toHaveCount(0);
});

test("імпорт вимог з текстового файлу", async ({ page: fresh }) => {
  acceptDialogs(fresh);
  const importName = `E2E імпорт ${Date.now()}`;
  await fresh.goto("/projects");
  await fresh.getByLabel("Назва").fill(importName);
  await fresh.getByRole("button", { name: "Створити" }).click();
  await fresh.getByRole("link", { name: importName, exact: true }).click();
  const upload = fresh.getByRole("button", {
    name: "Завантажити",
    exact: true,
  });
  await expect(upload).toBeDisabled();
  await fresh
    .locator("input[type=file]")
    .setInputFiles(path.join(dataDir, "data/raw/requirements_rent.txt"));
  await upload.click();
  await expect(fresh.getByText("Вимоги (20)")).toBeVisible({ timeout: 60_000 });
  await expect(
    fresh.locator("tbody tr", { hasText: "REQ-R-01" }),
  ).toContainText("Філософія та базові принципи");
  await fresh.goto("/projects");
  await fresh
    .locator("tbody tr", { hasText: importName })
    .getByRole("button", { name: "Видалити" })
    .click();
  await expect(fresh.getByText("Проєкт видалено")).toBeVisible();
});
