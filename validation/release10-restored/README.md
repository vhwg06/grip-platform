# R10 exact runtime restoration

Cloud VM reset required rebuilding the independently frozen R10 source commit 93c9d53cd81ba9113e43922ea4b4cefa4a54a074, tree 82feb93d1eec21ab432a307ce23f2dfabe876310. Only 292 runtime/spec tracked inputs were restored; all SHA1 Git blob digests, byte sizes, file modes matched pinned tree. No app edits, historic evidence untouched, no main/ref promotion. Separate spec-only canonical and Gherkin bundles verified. Public toolchain Rust1.101, PostgreSQL17.12, Redis8.0.2, portable Chromium. Locked Rust compile 23/23 unit pass; locked live-mode frontend production build passed.

Actual rebuilt artifact identity:
- API SHA256 ace39194a370ad0c01fd2d4de30048cc3efd43cef4f5adce146d8bba628c8de6
- Provision SHA256 b367cf9d97f5066413c798db56aba3d538f5d67e9031addc0b79cbabcfdb0d63
- Frontend aggregate SHA256 ea9057314c3181da0fa86dd8909dbba1c7fffabf8c355456a010ed6968e243cc (matches prior frozen R10 static artifact exactly; rebuilt Rust binaries differ, disclosed)

Actual restored static browser and HTTP smoke at 390/1440: fresh isolated real PG/Redis, named staff/customer, legitimate typed fixed Pack accepted quote4, actual Master rename + quantity6, prior historical quote4 remains visible, current B2B handoff and Cart show Pack6, no browser page error/overflow. QA-facing child gets synthetic role identities/UI/API/Chromium only, no DATABASE_URL, REDIS_URL, postgres password or admin bootstrap token. Optional split/capacity/members fixture helper re-based exact identity from earlier verified fixture branch; no new app change or independent QA acceptance claim. No credentials, runtime logs or Figma metadata included in this note.
