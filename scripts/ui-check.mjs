import { mkdir, readFile } from "node:fs/promises";
import path from "node:path";
import { fileURLToPath } from "node:url";
import { chromium } from "playwright";

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "..");
const output = path.resolve(root, "../.inspection/ui");
const base = process.env.TCO_BASE_URL || "http://127.0.0.1:7100";
const browserCheckMarker = `Проверка формы ${Date.now()}`;
await mkdir(output, { recursive: true });

let browser;
try {
    browser = await chromium.launch({ channel: "msedge", headless: true });
} catch {
    browser = await chromium.launch({ headless: true });
}

const page = await browser.newPage({ viewport: { width: 1440, height: 1000 } });
const consoleErrors = [];
const failedResponses = [];
page.on("console", (message) => {
    if (message.type() === "error") consoleErrors.push(message.text());
});
page.on("pageerror", (error) => consoleErrors.push(error.message));
page.on("response", (response) => {
    if (response.status() >= 400) failedResponses.push(`${response.status()} ${response.url()}`);
});

const screenshot = async (name) => {
    await page.screenshot({ path: path.join(output, `${name}.png`), fullPage: true, animations: "disabled" });
};

try {
    await page.goto(`${base}/login/`, { waitUntil: "networkidle" });
    await page.getByLabel("Имя пользователя").fill("demo");
    await page.getByLabel("Пароль").fill("demo12345");
    await page.getByRole("button", { name: "Войти" }).click();
    await page.waitForURL(`${base}/`);
    await page.getByRole("heading", { name: "Обзор автопарка" }).waitFor();
    await screenshot("01-dashboard");

    await page.getByRole("link", { name: "Автомобили", exact: true }).click();
    await page.waitForURL(`${base}/vehicles/`);
    await page.getByRole("heading", { name: "Автомобили", exact: true }).waitFor();
    await screenshot("02-vehicles");

    await page.getByRole("link", { name: "Расходы", exact: true }).click();
    await page.waitForURL(`${base}/expenses/`);
    await page.getByRole("link", { name: "Добавить расход", exact: true }).click();
    await page.waitForURL(`${base}/expenses/add/`);
    await page.locator("select[name=vehicle]").selectOption({ index: 1 });
    await page.locator("input[name=date]").fill(new Date().toISOString().slice(0, 10));
    await page.locator("select[name=category]").selectOption("repair");
    await page.locator("input[name=amount]").fill("1234.50");
    await page.locator("textarea[name=description]").fill(browserCheckMarker);
    await page.getByRole("button", { name: "Сохранить" }).click();
    await page.waitForURL(`${base}/expenses/`);
    await page.getByText(browserCheckMarker, { exact: true }).waitFor();
    await screenshot("03-expenses");

    await page.getByRole("link", { name: "Сравнение", exact: true }).click();
    await page.waitForURL(`${base}/compare/`);
    await page.getByRole("heading", { name: "Сравнение автомобилей" }).waitFor();
    await screenshot("04-compare");

    await page.getByRole("link", { name: "Отчёты", exact: true }).click();
    await page.waitForURL(`${base}/reports/`);
    await page.evaluate(() => {
        window.print = () => document.body.setAttribute("data-print-called", "yes");
    });
    await page.getByRole("button", { name: "Печать" }).click();
    if (await page.locator("body").getAttribute("data-print-called") !== "yes") {
        throw new Error("Кнопка печати не вызвала обработчик");
    }
    const downloadPromise = page.waitForEvent("download");
    await page.getByRole("link", { name: "Скачать CSV" }).click();
    const download = await downloadPromise;
    const downloadPath = path.join(output, "report.csv");
    await download.saveAs(downloadPath);
    const csv = await readFile(downloadPath, "utf-8");
    if (!csv.includes("А123ВС29")) throw new Error("CSV не содержит демонстрационный автомобиль");
    await screenshot("05-report");

    await page.setViewportSize({ width: 375, height: 812 });
    await page.goto(`${base}/`, { waitUntil: "networkidle" });
    const dimensions = await page.evaluate(() => ({
        viewport: window.innerWidth,
        document: document.documentElement.scrollWidth,
    }));
    if (dimensions.document > dimensions.viewport) {
        throw new Error(`Горизонтальная прокрутка: ${dimensions.document} > ${dimensions.viewport}`);
    }
    await page.getByRole("button", { name: "Меню", exact: true }).click();
    if (await page.getByRole("button", { name: "Меню", exact: true }).getAttribute("aria-expanded") !== "true") {
        throw new Error("Мобильное меню не открылось");
    }
    await page.getByRole("button", { name: "Закрыть меню" }).click();
    if (await page.getByRole("button", { name: "Меню", exact: true }).getAttribute("aria-expanded") !== "false") {
        throw new Error("Мобильное меню не закрылось");
    }
    await screenshot("06-mobile");

    const health = await page.request.get(`${base}/health/`);
    if (!health.ok() || (await health.json()).status !== "ok") {
        throw new Error("Health-check не прошёл");
    }

    console.log(JSON.stringify({
        status: "ok",
        consoleErrors,
        failedResponses,
        mobile: dimensions,
        screenshots: output,
    }, null, 2));
    if (consoleErrors.length || failedResponses.length) process.exitCode = 1;
} finally {
    await browser.close();
}
