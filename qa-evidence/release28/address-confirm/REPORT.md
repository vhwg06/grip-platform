# R28 independent Address confirmation
Frozen f8839b009fd94f0267ac92c71c1580db3a46c447. Canonical ACC-DEL-004/005 and existing direct source 838:1450 (720×560), 840:2147 (390×600), source pin 3dced1bfc7fa3dbd99e01985a6f1a4cc9b6d1d71. Black-box actual UI and observed network only, no implementation/dev tests/DB/cache/launcher. Two ordinary fake saved addresses (Văn phòng and separate 60-character synthetic long label), one intended internal synthetic DELETE only; no order/review/real action/outbound.

## Current 50/54 independent checks PASS; 4 related accessible-description FAIL
Native desktop 720 title Xóa thông tin giao hàng?, exact “Thông tin Văn phòng sẽ bị xóa khỏi các lần mua sau.” Native mobile 390 exact “Văn phòng sẽ không còn dùng cho lần mua sau.” Both “Đơn hàng đã tạo sẽ không thay đổi.” Matches direct source; 1440 desktop copy and 320 long-label mobile grammar natural; visible long title/content wraps without clipping. Historical consequence is a displayed promise, not actual order history proof.
Native geometry source and actual boxes:
|Viewport|Dialog x y w h|Cancel x y w h|Delete x y w h|
|---|---|---|---|
|720×560|48 44 624 472|320 378 140 44|480 378 144 44|
|390×600|24 100 342 400|48 390 294 48|48 446 294 48|
|1440×900|408 214 624 472|680 548 140 44|840 548 144 44|
|320×640|24 120 272 400|48 410 224 48|48 466 224 48|
No horizontal dialog overflow, dark backdrop rgb(36,33,29), red destructive rgb(166,61,50). Inline desktop, stacked mobile, native 720 and 390 geometry matches reference. Native actual screenshots have deliberate keyboard-focus styling, no pixel-equivalence claim.

All four dialogs native :modal and accessible name from title, initial Hủy focus inside, Tab reaches Xóa thông tin. Eight separate Escape and Hủy interactions at widths 720,390,1440,320 close with zero DELETE, exact original clicked trigger focus restored (DOM identity), both addresses retained. Then one intended short-label Văn phòng removal via normal explicit confirmation; actual DELETE /api/v1/me/addresses/<own synthetic redacted id> 204; fresh Account reload and normal observed own GET200 confirms only retained long-label fixture. No default replacement or existing order history verification.

**Accessibility residual confirmed, not four distinct defects:** At each width the actual dialog aria-describedby resolves to only one paragraph (the target and future-use consequence). Historical sentence “Đơn hàng đã tạo sẽ không thay đổi.” visibly present and present as separate paragraph in actual ARIA snapshot, but omitted from dialog's associated accessible description. Therefore the complete consequence is not associated with dialog description; no claim that the separate paragraph is inaccessible or a particular screen reader does/does not announce it. Recommend reference both existing consequence elements in aria-describedby, preserve existing responsive copy and geometry/focus. See raw safe geometry metadata and cases.

Actual native screenshot SHA256:
- confirm-720-native.png 0f1ce718c01760d064d405ee90de362ca9b4545588f4a1e87b220b774974d6e8
- confirm-390-native.png 37ebcf97557a6c7d77c89a552f524c434569e1029b4f0574779481609045fb64
- confirm-1440-native.png e639e185e0e4b2f9b7c5a6e6a48faef0de6524a4b385fb266c0918206bb87cb5
- confirm-320-native.png b2dfce54959ddbcad8dd522dfd410177e21a8bf793a29a851513c87d075cacb7
Local independent QA evidence /workspace/shared/grip-qa-results/account-r28-address/run4.log. Preliminary isolated setup attempts stopped before modal/deletion due harness ambiguous label selector, 60-character input limit, and post-login route timing; no denial/no repeat deletion. No originals/private IDs/credentials archived. No whole parity claim.
