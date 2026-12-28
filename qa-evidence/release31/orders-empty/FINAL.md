# R31 independent staff Orders empty/no-match scoped acceptance

Exact frozen `4bc1a2bd0732fd7095ddfecb7d70dcc7ec21d300`. Actual normal authenticated staff local browser and read-only order surface. Standard isolated synthetic fixture, 3 ordinary observed admin Orders GET responses 200 with zero rows. No order creation/write, source/dev tests/DB/Redis/launcher internals or external effects.

**21/21 scoped actual checks PASS (seven distinct checks × 390 / 720 / 1440).**

| Case | Actual result at all widths |
|---|---|
| Unfiltered initial queue-first | blank search, `Ưu tiên đơn đang xử lý`, 0 results, `Cửa hàng chưa có đơn hàng`, actual empty card with zero badge, first-order explanation and explicit distinction from failed search, no reset action |
| Ordinary synthetic query | retained fake email query; full query shown in subtitle, `Không tìm thấy đơn hàng`, advice clear filters or search by order name/email/phone, enabled `Xóa tìm kiếm và bộ lọc`, no empty-store card |
| Keyboard clear query | actual sequential Tab from named filter reaches reset, Enter clears query, returns real queue-first empty card |
| Restrictive active-only | `Chỉ đơn đang xử lý` selected, query empty, distinct filtered no-match explanation and enabled reset |
| Combined query/filter | both retained, same truthful no-match and enabled reset |
| Keyboard reset combined | Tab → Enter resets both to queue-first and blank query, returns empty card |
| All statuses | nonrestrictive `Tất cả trạng thái`, blank query, true empty store explanation (not no-match), no reset |

Actual document horizontal widths match 390/720/1440. Real screenshots inspected. Structural source references **existing derived native-size composite crops** 968:5922/5923 no results (720×620 / 390×700), 970:6906/6923 empty (720×620 / 390×700). All four state semantics, distinct headings, explanation/card and actionable no-match reset present. Source exact visual parity not claimed: actual retains broader authorized shared Admin navigation and filter controls in empty state, source narrower nav/empty filters omitted; 720 actual H1 y258 vs derived ~120, empty card y433 vs ~196; 390 search and filter share a row, focused email field visibly scrolls to tail while full query remains in subtitle (derived standalone search field full width). No direct original transfer. 1440 is supplemental actual responsive QA, no assigned source original at that width.

Important fixture <strong>qualification</strong>: standard dataset genuinely contains zero orders. This actual result verifies distinct UI behavior with a deliberate query or restrictive filter on a known-zero store, including clearing, not a populated-store no-match-vs-matching-order proof, operational queue ordering or populated permissions. No order created to establish the latter. No full SRS or Figma acceptance claim.