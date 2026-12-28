# R33 guest Sign-in — independent black-box, default unsubmitted only

Exact frozen `c92b00ed38fce00a33f18613f05e64d621698e65`. Standard isolated local R33 runtime, Chromium 1440×760 and 390×760. No credential entry, auth requests submitted, invalid attempts, password recovery/registration, cart/order/review, production/outbound; no implementation/source/dev tests/direct DB/cache/launcher inspection. Only actual browser and already present reference images, no new transfer.

## Direct desktop 838:1442 — PARTIAL exact visual, PASS_SCOPED default controls

Native 1440×760 existing direct raster visibly shows source left panel x120/y152/w480/h360 and right outline x760/y120/w520/h520. Actual both panels appear same geometry. Source email approximately x800 y278 w440 h52, actual x801 y280 w438 h52; source password x800 y396 w440 h52, actual x801 y396 w438 h52; black CTA x800 y492 w440 h48 vs actual x801 y492 w438 h48. Text structure/palette practical match. Differences: source 64px quiet header with account text and no search/cart visual, actual 72px common header with search/Saved/account/cart; source back “← Tài khoản”, actual “← Quay lại” correctly links to Browse from ordinary guest Account entry. Minor font/spacing differences remain; not exact pixel. Preserve legitimate common navigation/context behavior rather than discard merely to fit static reference.

## Derived mobile 840:2057 — PARTIAL exact, actionable S3 responsive layout/back discrepancy

Existing derived crop 390×760 (not standalone direct original, no exact-pixel claim). Source header GRIP and clearly labeled Quay lại (x288 y10), bordered rounded card x24/y108/w342/h560, title x48/y142, email x48/y208/w294/h52, password x48/y316/w294/h52, helper “Thông tin đã lưu sẽ có sẵn sau khi đăng nhập.” around y441, CTA x48/y576/w294/h48.
Actual default guest Account at native same viewport shows common 64px header with search/cart/menu, no explicit visible back link, no surrounding bordered card, title x24/y96 (text top ~102), fields x24/y166 and y282 w342/h52, no helper, black CTA x24/y378/w342/h48, large unused bottom. This is reproducible real unsubmitted state, not fixture-content issue. Same absent explicit back on guest Saved gate. Normal browser back and logo return Browse; not an authentication/return-flow failure. Canonical Account UI/UX §5 allows recognizable account icon, §6 specifies password visibility, keyboard/autofill and contextual back behavior. Recommend reproduce source mobile card/insets/helper/CTA rhythm and explicit context-aware back affordance while preserving working intent, no fake recovery/signup or forced auth.

## PASS_SCOPED interaction observations both widths

- Ordinary desktop Account header and mobile menu Account entry display blank Email + Mật khẩu, correctly associated labels and autocomplete=email/current-password, placeholders, one primary submit; no unsupported signup/OTP/recovery actions. No form submission was performed.
- Actual keyboard sequence reaches email→password→Hiện password control→primary submit (focus only, stop). Visible solid 2px #805f24 focus. Keyboard Enter only on verified non-submit type=button toggles password input password→text and back, accessible names Hiện mật khẩu→Ẩn mật khẩu→Hiện mật khẩu, focus stays on control, both fields remain empty.
- Desktop explicit back → #/catalog; mobile browser back and logo → #/catalog. Ordinary guest Saved header/menu entry shows gate at #/account/saved without mutation; desktop visible back and mobile browser back → catalog. No successful contextual authentication tested or inferred from this interaction.
- No horizontal overflow at either native viewport (document widths 1440 and 390).
- Scope: 2 reference states operationally observed, both PARTIAL exact visual; 12 raw records, no auth lifecycle acceptance; no new confirmed functional blocker beyond mobile S3 visual/explicit-back UX residual.

Raw observations: actual-observations.json. QA-only screenshot hashes (actual locally generated, no originals or image bytes uploaded):
- desktop-default.png SHA256 c679971f610916de86cc6f08897d3c45bc84844bb890ee37e0c5373dd56890e0
- mobile-default.png SHA256 5a4faf97a7c08ceaddedb63342f2c532d4d33edc1c708d0b3b69802dede947df

Reference tiers: desktop direct raster 838:1442; mobile source-derived crop 840:2057. These observations do not certify whole Account, authentication, or Figma parity.
