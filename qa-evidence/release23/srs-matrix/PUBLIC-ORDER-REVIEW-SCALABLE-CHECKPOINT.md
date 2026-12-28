# R23 public Order and Review scalable retrieval — actual sparse fixture checkpoint

Frozen candidate **8cacf505a0840d518a08ac4a6d7634137d8cd62c**, opaque R23 standard isolated runtime supplied by release coordinator. Actual independent Chromium browser ordinary synthetic customer sign-in and public guest PDP/Review navigation at 1440/390. Passive observed normal browser GET response aggregates only. No new order/review creation, fixture mutation, hidden endpoint guess, source/dev tests/DB/cache or launcher internals inspection, real data, Figma, external action, denied operation retry. Standard sparse fixture selected: backend confirmed a fresh split launch would itself provision new order, so it was deliberately not used.

## Original normative SRS

- `Order/02-grip-order-srs.md` lines 438–442 **ORD-PUB-LST-003** supports pagination/incremental retrieval; exact UI mechanics design decision. `Order/03-grip-order-public-ui-ux-research.md` 183–187 §6.4 specifies pagination or incremental loading and continuity/scalable retrieval, no specific UI control. This is required scalable retrieval, not merely a particular next button.
- `Engagement/02-grip-engagement-srs.md` lines 504–508 **ENG-PUB-REV-005** requires review list pagination/incremental loading; mechanics implementation/design decision.
- Admin Order ORD-ADM-LST-001–004 and Admin Review ENG-ADM-001–005 specify queue, supported filters/search, work priority and canonical links, not mandatory pagination. Don't invent an admin paging failure.
- Original spec pinned `vhwg06/grip-store@924e743193d7d2b0eb4e9253d05fc4c4542243db:test/docs/srs`.

## Actual R23 observations

| Ordinary actual path | 1440 | 390 |
|---|---|---|
| Own authenticated `#/orders` | Real `GET /api/v1/orders` twice, **no query**, HTTP200 array rows0. Actual heads “Đơn hàng của tôi”, “Bạn chưa có đơn hàng”, no More visible. | Same twice, HTTP200 array rows0, same honest empty state and no More. |
| Guest canonical Mộc PDP and actual visible review link to `#/engagement/reviews?product=moc` | Normal observed PDP GET then actual review GET `/api/v1/engagement/products/moc/reviews`, both no query, HTTP200 object keys average,count,next_offset,reviews; count0, average null, next_offset null, reviews0. Actual headings “Đánh giá sản phẩm”, “Ghế băng Mộc”; empty state, no More. | Same normal two HTTP200, same default continuation metadata and honest empty state. |

Own successful login, public link actual navigation and empty projection work at both widths. No test of unsupported query params or guessed API. No evidence of a positive >page boundary from an empty fixture; no claim actual filtered sort/continuation or broad auth proof.

## Supported contract clarification (developer statement, not actual runtime proof)

Backend confirms current Order history initial up to 10 UI rows, ordinary “Xem thêm đơn hàng” reveals 10 from **whole own-history array GET**; no server-supported order page/offset/limit contract. Observed actual unbounded-shape array and no query are consistent with stated contract. A progressively revealed client slice after retrieving the entire history is not demonstrable scalable **retrieval** per ORD-PUB-LST-003 + UX §6.4. Record **PARTIAL/BLOCKED above boundary in actual QA, supported-contract scalability gap identified**; route bounded actual retrieval design to R24 while preserving UI, not assert UI More missing from empty state or fabricate positive >10 run.

Backend documents Review GET default offset0/limit20, bounded supported query contract and response overall count/average/reviews/next_offset. Actual default observed response confirms continuation metadata, honest null terminal and empty aggregate. Positive populated page/continuation and explicit offset/limit response not exercised in sparse run, therefore **PARTIAL / populated continuation fixture blocked**. No confirmed review pagination defect. Do not change known correct contract because empty sample.

## Legitimate next QA boundary

For public own Order: current ordinary contract should state actual page size and bounded retrieval once repaired, use **already-existing** permitted own synthetic history crossing that boundary, prove stable recent-first and unique complete continuation, no duplicates or missing item, correct ending. For public Review: similarly existing approved published review fixture >20 (or actual supported normal requested page limit if a populated smaller existing fixture permits) and ordinary continuation, correct aggregate independent of page/only published and no repeated IDs. None exists in current standard or previously approved sparse fixtures per backend; do not mass-create orders/reviews, use old runtime state, initiate denied fixture or guess routes. Need later legitimate fixture supplied/authorized by owner and review as necessary, not a workaround.

No exact all-SRS/Figma or whole-program pass. This checkpoint is actual R23 sparse runtime evidence and explicit separate supported contract gap.
