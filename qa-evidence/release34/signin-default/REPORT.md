# R34 guest Sign-in — independent black-box responsive regression

Exact frozen `b5e8a012f880bf8f340f4a1f1ee02d06ebb57a03`, actual isolated standard local R34 runtime Chromium. 320×760, 390×760, 1440×760, actual guest Account and direct Saved entries from Browse header/menu. No credentials, form submission, invalid auth, password reset/register, Save/cart/order/review, production or outbound; no app source/dev tests/DB/Redis/launcher internals, no fresh source retrieval/transfer.

## R33 mobile visual and explicit-back repair — PASS_SCOPED
Existing source-derived 840:2057 reference mobility (not standalone direct original). Current 390×760 actual outlined rounded card x24/y108/w342/h560, border1 radius12; title x48/y141; labels and fields x48, email y208/password y316, each w294/h52; helper exact source text “Thông tin đã lưu sẽ có sẵn sau khi đăng nhập.” x48/y436/h19; black primary x48/y576/w294/h48. These core geometry elements now match the existing derived reference and replace prior R33 no frame, x24 inputs, missing helper, CTA y378. At 320 same card x24/y108/w272/h560, fields x48/w224 and helper wraps 2 lines h38 without collision; CTA x48/y576/w224/h48. Document widths exact 320/390, no horizontal overflow. Both guest Account and Saved actual screenshot hashes identical per mobile width.

Visible “← Quay lại” now at x274/y67/w91/h38 at 390, x204/y67 at320, real href #/catalog and actual click returns Browse H1 Ghế băng for both gates. Source has quiet header and source back x288/y10 with no arrow; actual retains shared search/cart/menu header with separate button above card. This is a remaining source composition/copy difference, not the previously missing back affordance or a proven functional blocker. Do not claim exact Figma parity or remove live navigation to manufacture match.

## Desktop direct 838:1442 non-regression — PASS_SCOPED
At 1440×760 actual left x120/y152/w480/h360 and right x760/y120/w520/h520, title x801/y200, fields x801/y280 and y396 w438/h52, CTA x801/y492/w438/h48, unchanged from current R33. Actual 1440-account.png hash byte-identical to R33 desktop-default.png. Guest Saved same panel/field geometry. Source direct raster has quiet 64px header and “← Tài khoản” versus actual shared 72px header and contextual “← Quay lại”; minor spacing/copy remains and exact whole-frame still PARTIAL.

## Functional unsubmitted keyboard/back scope
All six width×gate combinations display empty correctly labelled Email/Mật khẩu, helpful placeholders and autocomplete=email/current-password, no unsupported signup/OTP/recovery. Actual back→email→password→Hiện mật khẩu→primary submit keyboard focus order, visible 2px #805f24. Enter invoked only on verified type=button password toggle, changes password→text with accessible “Ẩn mật khẩu”, Enter restores password; then Tab to submit focus only. Fields remain empty. Six actual back clicks return #/catalog H1 Ghế băng. No successful authentication/return after authentication tested or inferred. Account UI/UX SRS §5/6 allows canonical visible account icon and requires password control, keyboard/autofill, contextual back.

18 raw records (6 actual layout+6 keyboard+6 back), tested scoped behavior pass, mobile source-derived reference and desktop direct reference still PARTIAL exact due common header differences/tier; no new confirmed functional blocker. No 100% Figma/SRS claim.

Evidence: observations-a.json and observations-b.json, screenshot SHA256 only:
```
c679971f610916de86cc6f08897d3c45bc84844bb890ee37e0c5373dd56890e0  1440-account.png
1994b1ded5ed448395910704c443e21dbc0e989d12f9a06402e78aade3d4606c  1440-saved.png
ee958c950ba9a72881ac4cb84ed6495c07eb20ace1c28c152b0770860230f495  320-account.png
ee958c950ba9a72881ac4cb84ed6495c07eb20ace1c28c152b0770860230f495  320-saved.png
3de55213f215303ffbba1d8b0dbe19bbf023c3a0ec8f15605e618ee767edc119  390-saved.png
3de55213f215303ffbba1d8b0dbe19bbf023c3a0ec8f15605e618ee767edc119  mobile-390-account.png
3de55213f215303ffbba1d8b0dbe19bbf023c3a0ec8f15605e618ee767edc119  mobile-default.png
```
