import { test, expect } from '@playwright/test';
import { mkdirSync } from 'node:fs';

test('3D sortie starts, responds to movement/fire, and pauses', async ({ page }) => {
  const errors = [];
  page.on('pageerror', (error) => errors.push(error.message));
  await page.goto('/');
  await expect(page.getByRole('heading', { name: /THE SEA IS YOUR SKY/i })).toBeVisible();
  await page.getByRole('button', { name: /START SORTIE/i }).click();
  await expect(page.locator('#viewport canvas')).toBeVisible();
  await expect(page.locator('#score')).toHaveText('000000');
  const before = await page.evaluate(() => window.__midwayDebug().x);
  await page.keyboard.down('d');
  await expect.poll(() => page.evaluate(() => window.__midwayDebug().x), { timeout: 15_000 }).toBeGreaterThan(before);
  await page.keyboard.up('d');
  const after = await page.evaluate(() => window.__midwayDebug().x);
  expect(after).toBeGreaterThan(before);
  await page.keyboard.down('Space');
  await expect.poll(() => page.evaluate(() => window.__midwayDebug().bullets)).toBeGreaterThan(0);
  await page.keyboard.up('Space');
  mkdirSync('artifacts', { recursive: true });
  await page.screenshot({ path: 'artifacts/sortie.png' });
  await page.getByRole('button', { name: 'Pause game' }).click();
  expect(await page.evaluate(() => window.__midwayDebug().paused)).toBe(true);
  expect(errors).toEqual([]);
});
