# R13 approved isolated inactive-business localization — PASS

Frozen release `62817142841b09a52be9623484fde964145579b5`, tree `1a89cd9472d0e8376080d67a1ae7baf972cd98d7`. Hien explicitly approved this previously blocked local sandbox case on Dec 28 08:45 VN ("Cho phép test cả 3 ca sandbox"). Backend confirmed exact frozen runtime green. Separate evidence branch preserves earlier read-only QA branch unchanged. Canonical MEM-04 §§4/5/11 business status + localized member role, Membership SRS §10 states active/inactive. No application source / developer tests / DB / Redis / launcher internals, real business, outbound message, invitation or commerce transaction.

**9/9 PASS actual R13 UI/HTTP evidence**.

1. Clean isolated standard seed staff list showed zero businesses; the existing synthetic ordinary QA Customer opened actual account business form with label `Tên doanh nghiệp mới`, entered QA R13 Disposable Inactive Studio, clicked actual `Tạo doanh nghiệp`. Normal POST returned 201; staff list showed exactly the new unique synthetic ID, canonical `active`, one member.
2. Reloaded owner workspace; uniquely scoped new named business ARTICLE only, no prior business names, exact ordinary `Ngừng hoạt động doanh nghiệp` button. UI confirmation explicitly warned no new orders on this business. Explicit `Xác nhận` returned actual ordinary 204 deactivate response. Normal staff list shows the same ID with raw `inactive`. No pre-existing business changed.
3. Staff list exact name search at 1440 and 390 shows `Ngừng hoạt động`, 1 member. Staff detail at both widths shows `Ngừng hoạt động`, `QA Customer · Chủ sở hữu`, explicit read-only text. Actual document scroll width equals viewport at each width.
4. Normal staff detail API preserves canonical `inactive`, member role `owner` (localization only). Business status and role both observed. Member DTO has no separate status; no member-lifecycle status claim.
5. Ordinary signed-in owner opens actual internal staff membership route; presented separate internal staff login. Normal staff read list/detail endpoints return 401 in the ordinary account context. No role escalation or prohibited workflow.

First approved attempt merely opened form and stopped on label mismatch without mutation. Actual label discovered through live UI; corrected selector in a fresh isolated run, all nine assertions passed. Explicitly approved user scope honored.

Files `inactive-approved.py` and `inactive-result.json` preserve real UI/HTTP evidence. This closes the previously missing *inactive business localization fixture* only. Earlier existing members fixture `qa/release13-admin` 16 PASS remains separate. No separate member status DTO proof, whole-release acceptance, or Figma pixel-equivalence claim.