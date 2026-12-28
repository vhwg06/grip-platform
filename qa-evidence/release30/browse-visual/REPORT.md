# R30 independent Browse read-only scoped QA

Frozen candidate `b05a659c5d6179e6210f996da248e26ef02deb3b`; actual isolated local Chromium via the standard opaque R30 launcher. No implementation source, developer tests, direct DB/cache, launcher internals, new Figma retrieval, source transfer or original bytes. No Add, Save, cart mutation, orders, reviews, production or outbound operations. Three seeded products, no fabricated data. Cart header stays "Giỏ hàng" without badge.

## Results
- **PASS_SCOPED GRID-RHYTHM**: nine actual 1/2/3-result width-by-count cases. Baseline three Mộc/Noma/Cella, Chất liệu > Gỗ two Mộc/Cella, Giá > Đến 2.500.000₫ one Noma. At 768 image slots 255.5×259.48, at 1024 243.61×247.41, at 1440 256×260, invariant across actual counts. All actual first slots same x/y and image/title dimensions within width. 768 puts third on second row; 1024 three columns; 1440 four-track layout with only genuine cards. No phantom cards or horizontal overflow. One Noma title y1081.48/1077.41/1090 before scroll, focused title y~547 after normal focus in 900 viewport; title reachable, unlike old expanding 1096×1113 one-item image. Raw grid.json includes duplicate first 768 base from initial attempt and three mislabeled nominal '-2' observations actually Vải dệt -> 3 results, not counted as 2; corrected '-2-wood' observations are the real two-result cases. Fidelity reference desktop 924:112 structural grid x296, title/slot consistency; SRS Catalog browse §19/22.
- **PASS_SCOPED inset mobile filter**: native modal x24/y96/w342 at 390×844 and 390×2220, collapsed observed h322, all three real facets open h664. At 844 all facets and View CTA fit, all real options visible, no forced scroll; 2220 same inset and h664. Native modal opening keyboard focus Close. Sofa gives live 0, clear 3, price 1, Gỗ 2; Escape and View close, retain actual filtered count, return focus Lọc sản phẩm; View 1 scrolls the actual Noma result into view at 844. Clear transient BODY after removed button is recorded, no actual underlying app focus.
- **PASS_SCOPED shorter screen actual scroll** (390×600 supplementary): all facets open modal y96 h488 with scroll height662 > client486. Real Tab through categories, material, price remains within dialog; automatic scroll moves View CTA y689→513, last price option then View keyboard reachable, Enter closes with actual one Noma and returns focus Lọc sản phẩm. Escape also returns opener. No invented controls.
- **PASS_SCOPED requires-options** both 390×844 and 1440×900: from real Mộc image link, two Tab presses reach Xem chi tiết, 2px solid focus; Enter to #/products/moc, actual two Finish choices Gỗ tự nhiên/Gỗ tối, selected MOC-NATURAL and 3.190.000₫, no cart mutation. Current UI copy Xem chi tiết vs reference Chọn tùy chọn; prior canonical SRS 04 §22A permits detail navigation alternative, not functional failure.

## Six known source-derived reference dispositions (not exact pixel parity)
- 924:112, 924:243: tested functional and structural class; exact image remains PARTIAL. Existing derived composite references (not direct originals) evidence original 42/6 fixture vs actual 3; distinct category/facets, authored images, card count, direct-add state and special selected pills. Mobile inset geometry now matches observed source x24/y96/w342; source dark “Áp dụng (1)” staged CTA vs actual truthful live “Xem N sản phẩm” remains a copy/interaction residual, not invented Apply nor an SRS defect without explicit staging mandate.
- 952:1803/1936: tested requires-options operational class, exact visual remains PARTIAL due actual generic detail copy, real different fixtures, and available source-derived-only geometry.
- 957:4463/4621: BLOCKED_FIXTURE direct-add focus state. All current three products have two choices and no direct Add in Browse; did not click Add, modify catalog/cart or recreate artificial source state.
- Overall: 4/6 scoped operational reference classes with fixture-dependent residuals, 2/6 blocked. No new confirmed functional blocker. Not 100% Figma, do not generalize beyond exact R30 scope.

## Evidence
34 raw observations across grid.json and mobile-and-pdp.json; includes explicit corrected material fixture and one duplicated baseline, not 34 independent passes. Screenshots locally generated, hashes only below; no originals or binary transfers. QA workdir storefront-r30-browse.
```
825d6e7ad00b7a62abb6e43d59a979052dd6b2974b1f8dc05c47109811fd9e39  grid-1024-1.png
69e31303132ebbfcb50d6b35280ca92692813c6f645a2a312489e3445687ab8f  grid-1024-2-wood.png
fc9fe3396eca9c107c4f9e8e4da109965d90280a63e1cbdd2982abc4bb0d7974  grid-1024-2.png
57825b1fe91a78e51129e19d3dcdcc15ea83b60d2b12a747fe7b27ca4cb9ac85  grid-1024-3.png
9483c289963934ecc8aedc2cd5a971cd6f34a3433f2b2bb1c1971eda4a25e321  grid-1440-1.png
2f4c5cfbccca461e009bf47dadd33dbcc2dcdc864a1cbd2970b345433d9160da  grid-1440-2-wood.png
521d9a37590d3f0cb9c2d42ff6a33a4ff1c75a7e47fa4feccd0858ca19e29f77  grid-1440-2.png
b20ba4425aacc86514d620ae3675cdd45c96844a60d6a0e50eab91327d28e11a  grid-1440-3.png
ec9077202d22418063a1727c37a74f698647c5d85bb9a077b50fb4d6936bba84  grid-768-1.png
7e93373bcc82d9c6f1e8b764057dc6f356244446008bfde5d592717593f37374  grid-768-2-wood.png
3c27ae19956af47f8340c739885bb7ae2c7acd417fb56137c72e1f6eec55126a  grid-768-2.png
fd3150f3e156678c793d9513c19d1eeddb2126e6e9a856ad65b129416c5881ae  grid-768-3.png
73b773c96d2a3e08d8ba54eb9731813da4a8b38dc06598c9bc4ccd19fb9041b2  mobile-2220-clear3.png
0c93b951ff05d5793b328647d7b7fc0e344af98373c5d6ce0e1ff9437a458ef4  mobile-2220-open.png
95239d8c8b706e0ee3d19b423c4662ff524a55ee7279dbe3b675f94f47395925  mobile-2220-wood2.png
ce005fd81008a3ebac25d41ab9ae85fd7146cfdf866641f4724952580c40ed91  mobile-600-scroll-after-tab.png
b4b62ea8b230d51d9b23fd28cf0f7faee11b1a090181c2d66f6bc125c397b950  mobile-600-scroll-initial.png
226e48680cb890f7e3f406b366799bc40e417ceaeed919cd9241b744b589c6fc  mobile-844-expanded-all.png
4103c3e1ea93fe04c157f05719de242da8241f2851fa453f1dbad09a1cc744db  mobile-844-open.png
a5e05744ee3c53204a98f24a3f3906dc68e914e182d32ed17ad9c6695366aaa5  mobile-844-price1.png
1b46a553eedddb26acc6cbf2676d52e85f9d632f35334f66626bbb9ff5527622  mobile-844-sofa0.png
45abb5782f1f7747219fcd84c7a4cb7bd79a1dd4b532f691542b76632f520c98  requires-options-1440.png
a260aabc8cc3affa82f310b97b80fe079c13bbdd06f1e7fce3ea6585c08cb32f  requires-options-390.png
```
