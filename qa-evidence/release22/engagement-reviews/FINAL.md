# R22 independent review timestamp regression (ENG-MOD-002)

Frozen exact candidate 3426ea3a0c592a0b0bce924401239c155f278faa, tree bf7fcc39ccca52310ebcfda18f7f91295ee8f29b.

**PASS** for assigned R21 defect and current scoped regression. Canonical pinned SRS Engagement/02-grip-engagement-srs.md, ENG-MOD-002 Review context explicitly includes "submitted time" among moderator decision-relevant context, distinct from moderation audit action time (ENG-MOD-008). R21 actual absent; R22 direct current observation proves fixed.

Actual isolated native browser UI and passively observed normal browser-request HTTP responses only. No app source, dev tests, DB/Redis, launcher internals, Figma. Fresh fixture empty; exactly two minimum Hien-approved synthetic local fake COD orders and ordinary internal delivered state, one per known independent synthetic customer/product. No real order/payment/shipment/provider/refund/production/outbound/data/email. No further orders, no mass pagination; no private IDs or contact fields in evidence.

## Authoritative submission instant and display
| Fixture | API exact submitted_at UTC | Queue/detail displayed Việt Nam (+07) | Moderation audit separate |
| --- | --- | --- | --- |
| Mộc review, 4-star, approve then hide | 2026-12-28T04:59:05.848584Z | Ngày gửi: 11:59:05 28 thg 12, 2026 (giờ Việt Nam) | approve 04:59:09.092033Z → 11:59:09; hide 04:59:11.826019Z → 11:59:11 |
| Noma review, 3-star unrelated neutral QA content, reject | 2026-12-28T04:59:24.947022Z | Ngày gửi: 11:59:24 28 thg 12, 2026 (giờ Việt Nam) | reject 04:59:27.558765Z → 11:59:27 |

Normal actual STAFF GET queue and POST moderation response both retained original microsecond-precision UTC submitted_at unchanged across pending→published→hidden and pending→rejected; normal GET history returned distinct acted_at, actor redacted, state transition and valid reasons spam/off_topic. Actual queue and detail each show same original local time before and after every mutation, separate labels for audit. No rewrite of authored original title/body/rating. Public pending/hidden/rejected no review, no misleading 0/5; published public list renders expected date/verified purchase and aggregate 4.0/1. Ordinary observed public HTTP response fields include published_at, author_display, body, title, rating, verified_purchase and public product/review identifiers (redacted), not submitted_at, private contact fields, owner_id, order_id, or moderator/actor fields. Actual ordinary customer on staff route sees separate operator sign-in, no staff response delivered; anonymous public view contains no staff submission label. This verifies UI role separation, not adversarial API authorization testing.

Date boundaries for both hidden and rejected queues: actual date controls selecting from/to 2026-12-28 emitted ordinary GET submitted_after=2026-12-27T17:00:00.000Z and submitted_before=2026-12-28T17:00:00.000Z, exact Vietnam local calendar day, returned respective row and original displayed timestamp. Prior day 2026-12-27 emitted UTC 26th17:00→27th17:00, returned empty. This verifies actual day boundary conversion/selection and observed inclusion/exclusion for fixtures, not creation exactly at midnight boundary.

## Durable actual evidence
- approve-hide-timestamp-results.json checkpoint 824297b566399f277d00956314f75331a85185d8.
- reject-timestamp-results.json checkpoint 79ff9461c28bc51f9add5078e6bcb06e4b1747b7.
- Both evidence sets observed actual browser UI and normal network response metadata, safe redactions. No original/private IDs exported. Runner exited successfully; two synthetic local orders exactly, no extra fixture, no new confirmed defect within this scope.

G39 paging remains unverified beyond prior small fixtures; no broad Figma/SRS acceptance claim. Scope exact R22 timestamp presentation, authoritative source, moderation and local-day regression.
