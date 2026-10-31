import { expect, test } from "@playwright/test";
import {
  best,
  methodKey,
  methodLabel,
  rowByHeader,
  snapshot,
  uk,
} from "./snapshot";

test("параметричний пошук на M-prepared знаходить оптимум рисунка 4.2", async ({
  page,
}) => {
  await page.goto("/sweep?dataset=M&mode=prepared");
  await expect(page.getByText("Сітку ще не обчислено")).toBeVisible();
  await page
    .getByRole("button", { name: "Запустити параметричний пошук" })
    .click();
  await expect(page.getByText("Сітка F1-міри")).toBeVisible({
    timeout: 170_000,
  });

  const grid = snapshot.datasets["M-prepared"].grid;
  const top = grid.reduce((a, b) => (b.f1 > a.f1 ? b : a));
  const card = (label: string) =>
    page.locator("div", { has: page.getByText(label, { exact: true }) }).last();
  await expect(card("Оптимальний баланс α*")).toContainText(uk(top.alpha, 2));
  await expect(card("Оптимальний поріг τ*")).toContainText(uk(top.tau, 2));
  await expect(card("F1-міра*")).toContainText(uk(top.f1));
  const row = rowByHeader(page, uk(0.6, 2));
  for (const [i, tau] of snapshot.tau_grid.entries()) {
    const cell = grid.find((c) => c.alpha === 0.6 && c.tau === tau)!;
    await expect(row.locator("td").nth(i)).toHaveText(
      new RegExp(`^${uk(cell.f1)}`),
    );
  }
});

test("перенесення порогів M-auto → Eng-auto, Rent-auto збігається з таблицею 4.3", async ({
  page,
}) => {
  await page.goto("/transfer");
  await page
    .getByRole("button", { name: "Запустити оцінювання перенесення" })
    .click();
  await expect(page.getByText("Якість прямого перенесення")).toBeVisible({
    timeout: 170_000,
  });
  for (const m of ["tfidf", "bert", "aoc", "rae", "hybrid", "hybrid_rae"]) {
    const key = methodKey[m];
    const source = best("M-auto", m);
    const row = rowByHeader(page, methodLabel[m]);
    await expect(row.locator("td").nth(0)).toHaveText(uk(source.tau, 2));
    await expect(row.locator("td").nth(1)).toHaveText(uk(source.f1));
    await expect(row.locator("td").nth(2)).toHaveText(
      uk(snapshot.datasets["Eng-auto"].transfer!.methods[key].f1),
    );
    await expect(row.locator("td").nth(3)).toHaveText(
      uk(snapshot.datasets["Rent-auto"].transfer!.methods[key].f1),
    );
  }
  await expect(
    page.getByText(/Rent-auto: гібрид перевищує SBERT/),
  ).toBeVisible();
  await expect(
    page.getByText(/Eng-auto: гібрид поступається SBERT/),
  ).toBeVisible();
});
