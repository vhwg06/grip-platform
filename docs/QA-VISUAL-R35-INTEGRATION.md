# R35 scoped integration

Base R34: b5e8a012f880bf8f340f4a1f1ee02d06ebb57a03 (tree adc7c4d331bb39f20ea02caf6b0008d7c7c56e29).
Owner: repair/context-chooser-desktop-r35, 357bdbd83b606568d9d4581e25ff6de2297b4e68 (tree 996d981dc4aaf22853b8df080ac8d7584cfd794b).
Only owner delta: account-visual.css and business-context-native-browser.py. Both Git SHA/mode verified locally against owner tree; 512 present tracked blobs checked against integrated tree inputs; no removal. Existing backend tree and 57 backend build inputs unchanged, binaries byte-identical to R34.

## Actual validation
- All 71 FE unit tests pass; Svelte check 0 errors/0 warnings; VITE_API_MODE=live production build succeeds.
- Actual developer Chromium on fresh local synthetic PG/Redis/API and frontend, two ordinary active own businesses. At 720/390/320/1440 the chooser presents two real active entries, native keyboard selection and explicit Continue, exact selected context and switching; existing list remains unchanged, no post-login write request or page errors. 720 native panel 720×620, insets 40, choice width640, CTA140×48; 390/320 preserve 24px mobile insets and full-width action; 1440 uses same desktop geometry centered.
- Fixture is two active owners, not the reference third inactive entry/Member role. This is scoped geometry and behavior, not pixel-perfect or all-state acceptance.
- No role/invitation/removal/deactivation, commerce/order/review/quote/accept or outbound operation; no main/CI changes, no original visual asset transfer. The user-owned design source stays separately pinned at main 3dced1bfc7fa3dbd99e01985a6f1a4cc9b6d1d71.
- Spec-only manifest copies verified, backend identical. Runtime standalone smoke required before handoff; opaque launcher is pinned to exact integration commit.

Artifact SHA256:
- grip-api 7c522b420b891b11bfc37d973788842ae76f1540ebb3c9bb56b0ec0055ec4970
- grip-provision 9066bc15525b5af43ed907949adf6cd7d71ba394951f735c41e5e26ddfa17ade
- Production web sorted filename/content manifest d89e8791cd7dec56cfe41ec1197a4e172c90439e654c3f877484d6168066e5ba
