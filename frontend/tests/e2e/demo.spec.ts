import { test, expect } from '@playwright/test';

// ---------------------------------------------------------------------------
// Happy path: dashboard renders
// ---------------------------------------------------------------------------
test('dashboard renders project metrics and insight report', async ({ page }) => {
  await page.goto('/dashboard');
  await expect(page.getByText('Support Quality Calibration')).toBeVisible({ timeout: 15000 });
  await expect(page.getByText('Dataset inventory')).toBeVisible();
  await expect(page.getByText('Evaluation metrics')).toBeVisible();
  await expect(page.getByText('Insight summary')).toBeVisible();
});

// ---------------------------------------------------------------------------
// Annotation workbench: all three pre-fill modes
// ---------------------------------------------------------------------------
test('annotation workbench shows pre_fill mode with rationale field', async ({ page }) => {
  await page.goto('/annotate/demo-token');
  await expect(page.getByText('Task item')).toBeVisible({ timeout: 10000 });
  await expect(page.getByText(/Presentation mode: pre fill/i)).toBeVisible();
  await expect(page.getByText('Accept rationale (required for confirm)')).toBeVisible();
});

test('annotation workbench shows commit_first mode with initial score field', async ({ page }) => {
  await page.goto('/annotate/demo-token');
  await expect(page.getByText(/Presentation mode: commit first/i)).toBeVisible({ timeout: 10000 });
  await expect(page.getByText('Initial human score')).toBeVisible();
});

test('annotation workbench shows blind mode with hidden LLM score', async ({ page }) => {
  await page.goto('/annotate/demo-token');
  await expect(page.getByText(/Presentation mode: blind/i)).toBeVisible({ timeout: 10000 });
  await expect(page.getByText('Hidden until after review')).toBeVisible();
});

// ---------------------------------------------------------------------------
// Annotation submission
// ---------------------------------------------------------------------------
test('annotation workbench submits successfully', async ({ page }) => {
  await page.goto('/annotate/demo-token');
  await expect(page.getByRole('button', { name: 'Submit annotation' })).toBeVisible({ timeout: 10000 });
  await page.getByRole('button', { name: 'Submit annotation' }).click();
  await expect(page.getByText('Submission saved.')).toBeVisible({ timeout: 5000 });
});

// ---------------------------------------------------------------------------
// Full happy path: home → dashboard → annotation
// ---------------------------------------------------------------------------
test('full happy path: home to dashboard to annotation workbench', async ({ page }) => {
  await page.goto('/');
  await expect(page.getByText('Hybrid human + AI evaluation')).toBeVisible();

  await page.getByRole('link', { name: 'Open demo dashboard' }).click();
  await expect(page.getByText('Support Quality Calibration')).toBeVisible({ timeout: 15000 });

  await page.goto('/annotate/demo-token');
  await expect(page.getByText('Task item')).toBeVisible({ timeout: 10000 });
  await expect(page.getByText(/Presentation mode: pre fill/i)).toBeVisible();
  await expect(page.getByText(/Presentation mode: commit first/i)).toBeVisible();
  await expect(page.getByText(/Presentation mode: blind/i)).toBeVisible();

  // Fill in rationale for pre_fill criterion
  const rationaleBox = page.getByPlaceholder('').first();
  if (await rationaleBox.isVisible()) {
    await rationaleBox.fill('Evidence supports the suggested rating.');
  }

  await page.getByRole('button', { name: 'Submit annotation' }).click();
  await expect(page.getByText('Submission saved.')).toBeVisible({ timeout: 5000 });
});
