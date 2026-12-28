# R25 independent Content visual/keyboard QA

Frozen 77299caf164ff9523256f8fd965e25ba40c47172. Standard local synthetic runtime, actual Chromium 320/390/720/1440. Independently visited real public and authorized Admin UI only; no content save or publication, order/review, developer implementation/test, DB/cache/launcher internals. Admin inventory remains 0 after all editor navigation.

## Functional / accessibility results

- Public actual "Phòng khách" filter gives 0 content, honest "Chưa có nội dung phù hợp", offers "Xóa bộ lọc". At all four widths, focused Enter on clear returns real /content with "Ý tưởng & cảm hứng". Known public synthetic absent slug /content/qa-r25-missing-content shows "Nội dung không khả dụng", actual "Trở lại Ý tưởng" focus+Enter returns /content at all four widths. No fabricated content.
- Admin authorized actual empty inventory with 0 rows, customer-need hint and actual create chooser link; all four widths.
- All 12/12 keyboard cases PASS: three choices × 320,390,720,1440. Actual Tab from loaded chooser reaches uniquely named link in 3/4/5 steps respectively, visible computed 2px solid outline; Enter opens correct article/guide/landing editor headings and distinct routes. No save attempted.
- All captured public filter/clear/missing, Admin empty, chooser page document scrollWidth equals viewport. No horizontal overflow measured. This is not proof of every accessibility criterion.

## Derived component comparisons, NOT original pixel parity

Compared **only** the five already materialized corroborated local composite-derived crops specified by coordinator. No new retrieval or transfer, no original raster/source image uploaded. Matched-size cardinal metrics are on actual component screenshot vs *derived crop* at equal dimensions, no resizing. For unequal dimensions qualitative only.

| Node | Derived size | Actual size / context | Assessment |
|---|---|---|---|
| 864:3853 | 720×520 | 720×520 actual card at 1440 | MAE3.710 RGB, exact RGB pixels71.209%; near structure and spacing. Actual button centered caption vs reference left aligned, lower helper copy differs. |
| 864:3861 | 390×600 | 342×600 actual card at 390 (24px gutters) | Same broad stacked shape/heading wrap/CTA, but narrower in-page card; source short helper and blank highlight; actual longer helper and highlight contains new-content message. CTA roughly +5px lower, text centered. No pixel comparison. |
| 864:4359 | 720×560 | 720×560 actual card at 1440 | MAE3.962 RGB, exact pixels73.883%; close panel/CTA positions, actual button 168px text "Chọn loại nội dung" vs reference 160px "Tạo nội dung"; typography/copy differ. |
| 876:7502 | 720×620 | 720×630 actual main at 720 | Three 110px stacked cards and clear semantics, but actual card container begins y60 vs source y92; breadcrumb/header and plain right Hủy link differ from source filled background/pill, cards start y166 vs y196. No equal-size metric. |
| 876:7526 | 390×760 | 390×741 actual main at 390 | Actual panel starts y60 vs source y112; header is single horizontal breadcrumb/cancel vs reference separate lower cancel pill; cards start y157 vs y208; text/footnote copy differs. No equal-size metric. |

Functional scoped PASS, **visual derived comparison partial** (specific measurable/copy/layout deltas above), not 100% Figma. No product-functional defect in measured scope or publication/real populated discovery claim. Reference images and actual screenshots remain local; evidence includes hashes and geometry/keyboard metadata only.
