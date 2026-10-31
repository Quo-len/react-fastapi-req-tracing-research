import { expect, test } from "@playwright/test";

test.describe("Набори: вимоги та структурні поля", () => {
  test.beforeEach(async ({ page }) => {
    await page.goto("/data?dataset=M&mode=prepared");
    await expect(page.getByText("M · 60 вимог · 4 компонентів")).toBeVisible();
  });

  test("пошук і фільтр компонента звужують список", async ({ page }) => {
    await expect(page.getByText("Список вимог (60)")).toBeVisible();
    await page.getByLabel("Пошук вимог").fill("REQ-S-13");
    await expect(page.getByText("Список вимог (1)")).toBeVisible();
    await page.getByLabel("Пошук вимог").fill("неіснуючий текст");
    await expect(page.getByText("Вимог не знайдено")).toBeVisible();
    await page.getByLabel("Пошук вимог").fill("");
    await page.getByLabel("Компонент").selectOption("Автентифікація та доступ");
    await expect(page.getByText("Список вимог (20)")).toBeVisible();
  });

  test("вибір вимоги показує поля AOC і RAE", async ({ page }) => {
    await page.getByRole("button", { name: /REQ-S-13/ }).click();
    await expect(
      page.getByRole("button", { name: /REQ-S-13/ }),
    ).toHaveAttribute("aria-pressed", "true");
    await expect(page.getByText(/рольову модель доступу/).last()).toBeVisible();
  });

  test("порівняння prepared та auto відкривається і ховається", async ({
    page,
  }) => {
    await page
      .getByRole("button", { name: "Порівняти prepared та auto" })
      .click();
    await expect(
      page.getByRole("heading", { name: "Ті самі вихідні дані · auto" }),
    ).toBeVisible();
    await page.getByRole("button", { name: "Сховати порівняння" }).click();
    await expect(
      page.getByRole("heading", { name: "Ті самі вихідні дані · auto" }),
    ).toBeHidden();
  });

  test("перемикач режиму auto змінює адресу й дані", async ({ page }) => {
    await page.goto("/data?dataset=M&mode=auto");
    await expect(page.getByText("Вихідний текст і поля · auto")).toBeVisible();
  });

  test("посилання моделювання зміни відкриває сценарій модифікації", async ({
    page,
  }) => {
    await page.getByRole("button", { name: /REQ-S-13/ }).click();
    await page
      .getByRole("link", { name: "Змоделювати зміну цієї вимоги" })
      .click();
    await expect(page).toHaveURL(/\/impact\?.*target=REQ-S-13/);
    await expect(page.getByLabel("Сценарій")).toHaveValue("custom");
    await expect(
      page.getByRole("radio", { name: "Модифікація" }),
    ).toHaveAttribute("aria-checked", "true");
    await expect(
      page.getByLabel("Текст нової або зміненої вимоги"),
    ).toHaveValue(/рольову модель доступу/);
  });
});
