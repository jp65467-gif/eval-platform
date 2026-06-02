import { defineConfig } from '@playwright/test';

const disableWebServer = process.env.PLAYWRIGHT_DISABLE_WEBSERVER === '1';

export default defineConfig({
  testDir: './tests/e2e',
  use: {
    baseURL: 'http://127.0.0.1:3000',
    headless: true,
  },
  webServer: disableWebServer
    ? undefined
    : {
        command: 'npm run dev -- --hostname 127.0.0.1 --port 3000',
        cwd: '.',
        url: 'http://127.0.0.1:3000',
        reuseExistingServer: true,
      },
});
