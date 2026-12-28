# G29 current R21 capacity and exact replay

Frozen b00340ddda739608a66653c353ac2513c97e1221, actual isolated QA fixture hcm-pickup slot 2026-12-29, capacity1, no prior reservations. Two distinct guest synthetic browser contexts at 390 and 1440; MOC-NATURAL qty1 base3,190,000, pickup fee0; fake local COD only. UI payment explicitly states no online charge.

| Assertion | Direct observation |
|---|---|
| Separate valid quotes | 200 +200 exact same selected slot |
| Two actual UI confirmations overlapped | 201 +409, exactly one newly accepted local fake order ID, other no ID |
| Losing review | “Khung lịch đã đầy. Hãy chọn lại.” and no valid quote; no successful order |
| Actual recovery | Edit receiving details; consumed 12-29 absent, alternative 12-30 through 01-02; choose 12-30 and actual new valid quote200. Did not place second order. |
| Exact same logical request replay | Observed first accepted placement replayed once via same owning local browser context, unchanged actual body and observed idempotency header when present. 200, same order ID and total, accepted snapshot exactly equal. |
| Accepted terms | Qty1 selling unit, MOC-NATURAL, pickup 2026-12-29 HCM, total3,190,000, payment snapshot method cod/status cash_on_delivery; no payment attempt ID. |

PASS bounded service-slot contention, loser recovery quote, same logical replay. The overlapping requests above are different shoppers, not same logical request overlap. Independent same-logical overlapping placement remains not yet run. Last merchandise unit not certified by this evidence. No real transaction, shipping, payment, provider, outbound or private identifiers retained in evidence.
