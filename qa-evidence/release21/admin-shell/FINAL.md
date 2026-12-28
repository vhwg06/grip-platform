# R21 shared Admin shell final independent QA

Frozen exact `b00340ddda739608a66653c353ac2513c97e1221`. Actual isolated browser-based UI/API, only ordinary synthetic logins and logout. No implementation, developer tests, DB/cache, launcher internals or Figma transfer. No production/outbound/commercial activity.

**56/56 scoped checks PASS; 0 confirmed defects.**

- 30 responsive menu checks across Orders, Catalog Products, Business Solutions, Promotions, and References at 320/390/600/720/801/1440. Each visible authorized staff navigation has exactly 12 named destinations; 12/12 browser accessibility link names. Actual full text Ranges within viewport and clipping ancestors, no clipped Business Sol... label. 30/30 document scroll widths equal viewport. Native general vs special Catalog and B2B headers/disclosures retained. Earlier checkpoint files contain exact key geometry and keyboard proof; Catalog 600 and 720 coordinates in SPECIAL-MENUS.md also confirmed by final actual test (26.6875–145.6875 and 32.03125–151.03125).
- 12 actual keyboard route checks, from Orders and Catalog at six widths each. Menu disclosure activated by keyboard Enter where applicable; sequential Tab traversal focuses the full named Business Solutions link, Enter actually routes to business request list with Yêu cầu doanh nghiệp visible.
- 1 ordinary local staff logout via actual focused Đăng xuất + Enter. Subsequent Catalog visit shows admin login, normal Catalog GET returns 401.
- 6 support own-role responsive checks at all six widths. Accurate QA support / Hỗ trợ identity, menu includes only authorized Khách hàng; no other named admin destinations; document widths equal viewports. 3 direct ordinary UI route checks Catalog, Business, Access: each displays explicit Không có quyền. 1 ordinary Catalog GET support response 403.
- 1 ordinary customer public account login PASS, no staff session. Both 390 and 1440 actual admin Catalog visits display admin login, ordinary Catalog GET returns 401 (2 checks). No session mixing.

Totals: 30 menu + 12 keyboard navigation + 14 ordinary role/session checks = 56. Safe synthetic QA-only aggregate evidence; same candidate R21, not inherited from R20. No duplicate Content type chooser scope (storefront QA owner). No exhaustive backend, visual/native pixel or accessibility sign-off. R20 prior Catalog exact acceptance not asserted as rerun in R21.
