# Shared route-shell accessibility remediation (developer regression)

Independent QA findings A11Y-01 (missing main landmark in 30/61 samples) and A11Y-02 (generic unchanged page title and BODY focus after PDP navigation) prompted a shared route change.

- One stable native `<main id="grip-main" tabindex="-1">` wraps lazy route content. All feature owners converted nested native main elements to neutral block wrappers while retaining classes.
- On meaningful pathname change, after Svelte's DOM update, focus moves to the stable main without extra scrolling. Query-only filter updates do not forcibly move focus. The keyboard skip link uses the same focus target without modifying the hash.
- A route-specific title is available immediately; active page H1 and editorial SEO title update it when content/auth/API states render.
- Desktop utility/search controls are retained despite missing pixels in the reduced Figma export; see [header reconciliation](header-visual-reconciliation.md). No pixel-perfect assertion.

## Verification performed on restored source

- Exact c3d3d72 baseline restored from private repository and verified by Git blob SHA/mode before repair.
- Scope: foundation branch 3ef34bf34735b34feb1a05e9ae1574bc0be126a2 and the current storefront/commerce child-wrapper integration.
- Svelte check: 0 errors, 0 warnings after storefront declaration-order correction.
- Router plus Content pure-domain test suites: 10 passed, 0 failed.
- Production Vite build: passed.
- Real local Chromium, built fixture-mode UI: `frontend/tests/shell-a11y.py` passed 18 sampled routes at each of 390px and 1440px, 36 samples, exact one native and accessible main, working keyboard skip link, product route focus and distinct page title, no page errors. Commerce separately passed its own 11 routes at both widths after wrapper repair (peer evidence).
- Actual live backend auth states and broader independent recheck remain assigned to the black-box QA team; fixture pass does not certify keyboard pathways, heading/title or visual parity on every Figma state.

Developer-local rerun: build the fixture-mode frontend, serve the resulting static output through a loopback web server, set GRIP_TEST_WEB to the server URL and GRIP_CHROMIUM to an installed Chromium executable, then execute the Python Playwright developer regression from the frontend. This developer test is not an independent-QA input.
