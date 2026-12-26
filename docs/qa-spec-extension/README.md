# Independent QA specification extension — Catalog BDD and Checkout design reference requests

This is a spec-only addition to the existing QA bundle. It contains no implementation code, API bindings, developer tests, runtime credentials or implementation evidence. Use these canonical business specs to independently derive UI/HTTP behavior assertions. Do not execute upstream Gherkin with implementation bindings.

## Catalog source provenance

Original repository: https://github.com/vhwg06/grip-store
Original pinned commit: 924e743193d7d2b0eb4e9253d05fc4c4542243db (same as the accepted SRS snapshot).
Catalog SRS section 25 points to the greenfield acceptance behavior under test/modules/catalog. The seven precise behavior.feature files have been retrieved without normalization or modifications; Git blob SHA-1 and byte length verified, SHA-256 recorded.
- BDD-PROVENANCE.csv: exact original paths, pinned commit, hashes and scenario counts
- BDD-SCENARIOS.csv: 62 unique canonical SC-GREEN IDs, original scenario names and original line numbers
- test/modules/catalog/*/behavior.feature: original normative files only

## Checkout Figma pilot references

CHECKOUT-FIGMA-REFERENCES.csv lists all 54 exact original named Checkout screen/state nodes from the spec-only inventory with width, height and direct Figma URL. All 54 source raster exports are currently unavailable. This list is a request manifest, not a delivery of images, not proof of exact parity. Supply original full-frame exports for those exact nodes and matching states; do not substitute screenshots of the implementation, reconstruct missing designs or mark unavailable as matched. No additional Figma tool quota was used.

## QA boundary

Use the original SRS and these specifications plus actual running product browser UI and real HTTP API only. No repository implementation files, DB, code-reading or developer test execution. Independently report pass/fail/blocked for each ID with observed evidence and frozen candidate ID.
