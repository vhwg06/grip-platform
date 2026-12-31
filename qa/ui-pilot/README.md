# Browser regression tests

GitHub Actions runs these Playwright specs through the repository's [verification workflow](../../.github/workflows/ci.yml) on every push and pull request. The browser job builds the checked-out frontend and runs it against PostgreSQL and Redis service containers with synthetic accounts and editorial data. Playwright discovers spec files recursively under `tests/`. The Node test runner separately discovers diagnostics tests.

Run `npm ci` and `npm run list` here to check Playwright discovery. To execute this suite with the same service configuration and fixtures as CI, use [the browser runner](../../scripts/ci-browser-suites.sh).

Cases record scoped UI and accessibility results. Public screenshot comparisons record their reference and fixture separately. Browser evidence stays on the runner. The [original pilot inventory](PILOT-CASES.md) records the historical pilot scope.
