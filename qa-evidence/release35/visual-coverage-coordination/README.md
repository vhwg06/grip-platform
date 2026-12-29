# Visual coverage coordination: append-only historical crosswalk

This is an evidence index, not a release verdict. No product runs or tests were performed for this checkpoint. The release35 directory names the coordination period; none of the 22 later observations is from R35. The original R28 ledger and first R33 overlay are unchanged.

* `historical-observations.csv`: 22 distinct R28 NO_MATCH rows absent from the earlier 18-row overlay. Fourteen correspond to R30 product `b05a659c5d6179e6210f996da248e26ef02deb3b`; eight to R34 product `b5e8a012f880bf8f340f4a1f1ee02d06ebb57a03`. Each maps to one pinned independent black-box report and one scoped actual-to-derived state comparison. See its limitations and candidate before reusing it. No direct-source or full-image parity is established.
* `source-index.csv`: all 517 distinct R28 frame IDs joined 1:1 to distinct Screen/State IDs of the owner's export manifest at `3dced1bfc7fa3dbd99e01985a6f1a4cc9b6d1d71`. Every matching target is exported SVG, with an individual path; every manifest width/height agrees with the ledger. This is committed source metadata, not 517 locally transferred assets or observed product views. Historical local reference categories are unchanged: DERIVED 356, D14 14, NOT_LOCAL 16, D131 131.
* `provenance.json`: immutable source, base, preceding overlay, QA candidate, report path and blob identities. No changes to application code, artwork, R28/R33 evidence, or production branches.

## Viewport guard

Account Overview nodes 843:2361 (No orders), 843:2362 (Loading), 843:2363 (Error) all say “Desktop 720” in the export name but both pinned manifest bounds and R28 ledger record **1440×1080**. Use 1440×1080 as the documented outer frame; do not rescale to 720 or infer a 720px content panel. Raw SVG root/viewBox and inner content geometry were not re-measured in this metadata-only checkpoint. Before issuing an exact visual verdict, independently confirm root/viewBox and measure content bounds using permitted existing assets; match the actual state for each node separately.

## Exclusions

- Saved 1001:9467 / 1001:9469: enabled controls/focus only, not a full enabled-body comparison. Account 838:1448: desktop crop mention is insufficient for a separate comparison. R35 invalid auth was not mapped to a source comparison here.
- Three failed metadata entries (806:818, 808:886, 818:1147) are overlay_other, outside this 517 Screen/State-only join. Their wider SRS or overlay acceptance is not established by omission.
- None of these records establishes current R35 acceptance, native pixel parity, or a cumulative SRS/Figma percentage. A shared node identity does not lift an earlier test to a later candidate.
