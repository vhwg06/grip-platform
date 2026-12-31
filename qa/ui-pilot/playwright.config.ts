import {defineConfig} from '@playwright/test';

// Separate from the application's Node unit-test runner. No automatic retries,
// no raw session traces or screenshots: the cases explicitly emit sanitized
// public screenshots and bounded evidence in test-results/pilot.
export default defineConfig({
  testDir: './tests',
  outputDir: './test-results/runner-private',
  timeout: 45_000,
  expect: {timeout: 8_000},
  globalTimeout: 15 * 60_000,
  workers: 1,
  fullyParallel: false,
  retries: 0,
  forbidOnly: true,
  reporter: [['./pilot-reporter.ts']],
  use: {
    baseURL: 'http://127.0.0.1:4173',
    browserName: 'chromium',
    headless: true,
    // Chromium sandbox cannot launch on the ubuntu-24.04 runner
    // (SANDBOX_POLICY_DENIED@browser-launch); the pilot only loads the
    // isolated synthetic fixture on runner loopback.
    launchOptions: {chromiumSandbox: false},
    viewport: {width: 1440, height: 1080},
    deviceScaleFactor: 1,
    locale: 'vi-VN',
    timezoneId: 'Asia/Ho_Chi_Minh',
    colorScheme: 'light',
    reducedMotion: 'reduce',
    trace: 'off',
    video: 'off',
    screenshot: 'off',
    serviceWorkers: 'block',
  },
});
