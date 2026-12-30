# P003 contextual PDP business assistance
Candidate: 33e888e8049f4cdae6386c75ac2c6025c84be3bc. Pinned SRS: grip-store 924e743193d7d2b0eb4e9253d05fc4c4542243db, catalog/08-business-solutions-reconciliation.md §§3,7–9 and BusinessSolutions/03-grip-business-solutions-public-ui-ux-extension.md §2.

**UNTESTED on current candidate.** Source inspection only. No code defect was conclusively established. R35 carries a product-dependent assistance CTA, carries the selected product ID, variant ID, quantity and slug into Business Solutions, and has a verified prestart product context. R19 integration reports actual typed-Pack and authorization/context tests but does not provide current-candidate visual signoff. P003 does not specify a numeric minimum quantity threshold for the contextual assistance CTA. Do not invent one.

| Native design target | Resolution |
| --- | --- |
| 1101:192 — Request entry / Product context | 1440 × 840 |
| 1101:193 — Request entry / Product context | 390 × 900 |

## Independent QA handoff
- Confirm exact running candidate and use an authorized, isolated fake-data fixture with an active BusinessContext and a published purchasable product with a selectable non-default variant, preferably a multi-piece selling pack.
- On the real PDP, select the non-default SKU and a legitimate quantity greater than one. Capture product identity/name, displayed SKU/selection, selling-pack units and quantity. Follow the visible assistance CTA, rather than assembling a deep link. Verify the entry screen states that no request/quote exists yet and the contextual product and quantity correspond to the actual PDP selection. Verify the ordinary PDP does not present this as a second Catalog.
- Repeat the route through sign-in using an existing synthetic business member where available; verify context survives authentication and ordinary business selection. If the necessary fixture is unavailable, record FIXTURE_BLOCKED.
- Continue via the entry CTA only to the order-assistance intake; verify visible product-context continuity and quantity, then return using the UI. Confirm cart and pre-existing requests/quotes unchanged. Do not submit the intake, accept a quote, create an order or contact external services. Record return-to-PDP behavior as observed, separately from any requirement; the reconciliation does not explicitly require restored PDP controls.
- Compare initial matching entry-state screenshots at the native two sizes with the actual direct source exports from /figma. If exact same source fixture/content is unavailable, distinguish structural matching from pixel parity and list the mismatch. Metadata/node identity alone is not a visual pass.

No implementation edit or runtime evidence is included in this checkpoint.
