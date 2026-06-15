import { mkdir } from "node:fs/promises";
import { createRequire } from "node:module";
import path from "node:path";
import { fileURLToPath } from "node:url";

const require = createRequire(import.meta.url);
const { chromium } = require(
  "C:/Users/user/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/node_modules/.pnpm/playwright@1.60.0/node_modules/playwright",
);

const projectRoot = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "..");
const baseUrl = process.argv[2] ?? "http://127.0.0.1:8000";
const mode = process.argv[3] ?? "desktop";
const artifactDir = path.join(projectRoot, "artifacts");
await mkdir(artifactDir, { recursive: true });

const isMobile = mode === "mobile";
const browser = await chromium.launch({
  headless: true,
  executablePath: "C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe",
});
const page = await browser.newPage({
  viewport: isMobile ? { width: 390, height: 844 } : { width: 1440, height: 1000 },
  deviceScaleFactor: 1,
  isMobile,
});
const browserErrors = [];

page.on("console", (message) => {
  if (message.type() === "error") browserErrors.push(`console: ${message.text()}`);
});
page.on("pageerror", (error) => browserErrors.push(`page: ${error.message}`));

try {
  await page.goto(baseUrl, { waitUntil: "networkidle" });
  await page.waitForSelector("#home-view.active");
  await page.screenshot({
    path: path.join(artifactDir, `v6-${mode}-welcome.png`),
    fullPage: true,
  });

  await page.click("#personal-start");
  await page.waitForSelector("#assessment-view.active");

  const anonymousWeights = [50, 60, 40, 80, 20, 100, 0, 50];
  const finalWeights = [40, 60, 80, 50, 20, 80, 60, 40];

  for (let index = 0; index < 8; index += 1) {
    if (!(await page.locator("#reveal-button").isDisabled())) {
      throw new Error("Reveal must stay disabled until a conclusion weight is chosen.");
    }
    if (await page.locator("#stage-two").isVisible()) {
      throw new Error("The second stage must not be visible before reveal.");
    }

    await page.click(`#anonymous-options button[data-weight="${anonymousWeights[index]}"]`);
    await page.click("#reveal-button");
    await page.waitForSelector("#stage-two:not([hidden])");

    const reveal = await page.evaluate(() => ({
      stageOneHidden: document.querySelector("#stage-one")?.hidden,
      evidenceCount: document.querySelectorAll("[id^='source-evidence-']").length,
      limitationCount: document.querySelectorAll("[id^='source-limitation-']").length,
      reasoningCount: document.querySelectorAll("[id*='reasoning']").length,
      mapping: [
        document.querySelector("#human-final-conclusion")?.textContent?.trim(),
        document.querySelector("#ai-final-conclusion")?.textContent?.trim(),
      ],
      baseline: document.querySelector("#baseline-mark")?.style.left,
    }));
    if (
      !reveal.stageOneHidden
      || reveal.evidenceCount !== 2
      || reveal.limitationCount !== 2
      || reveal.reasoningCount !== 0
      || reveal.mapping.some((value) => !value)
      || !reveal.baseline
    ) {
      throw new Error(`Second-stage layout is incomplete: ${JSON.stringify(reveal)}`);
    }

    if (index === 0) {
      await page.screenshot({
        path: path.join(artifactDir, `v6-${mode}-reveal.png`),
        fullPage: true,
      });
    }

    await page.click(`#final-options button[data-weight="${finalWeights[index]}"]`);
    await page.click("#next-button");
    if (index < 7) {
      const expected = String(index + 2).padStart(2, "0");
      await page.waitForFunction(
        (value) =>
          document.querySelector("#question-number")?.textContent === value
          && !document.querySelector("#stage-one")?.hidden,
        expected,
      );
    }
  }

  await page.waitForSelector("#acceptance-view.active");
  await page.click("#use-options button[data-value='4']");
  await page.click("#recommend-options button[data-value='5']");
  await page.click("#complete-button");
  await page.waitForSelector("#result-view.active", { timeout: 20000 });
  await page.waitForTimeout(500);

  const result = await page.evaluate(() => ({
    title: document.title,
    profile: document.querySelector("#profile-name")?.textContent?.trim(),
    calibration: document.querySelector("#calibration-score")?.textContent?.trim(),
    details: document.querySelectorAll("#detail-list details").length,
    signals: document.querySelectorAll("#bias-bars .bar-row").length,
    horizontalOverflow:
      document.documentElement.scrollWidth > document.documentElement.clientWidth + 2,
  }));
  if (
    !result.profile
    || !result.calibration
    || result.details !== 8
    || result.signals !== 5
    || result.horizontalOverflow
  ) {
    throw new Error(`Result view is incomplete: ${JSON.stringify(result)}`);
  }
  if (browserErrors.length) throw new Error(browserErrors.join("\n"));

  await page.screenshot({
    path: path.join(artifactDir, `v6-${mode}-result.png`),
    fullPage: true,
  });
  console.log(JSON.stringify({ mode, ...result }));
} finally {
  await browser.close();
}
