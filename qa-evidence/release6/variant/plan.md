# Variant: release6 black-box execution contract
Candidate: acf89a0fc854db565cd49e562d9ab06cfadf5f53. Oracle: vhwg06/grip-store@924e743 test/modules/catalog/variant/behavior.feature. This is a plan, not runtime evidence. The runner and canonical-spec mounts were missing on initial cloud attach; no PASS claimed. Each case needs its own fresh fixture, exact precondition and all assertions. Use only supported product UI / API and synthetic fixtures, no app source, database, caches, launcher inspection or exploitation.

|SC-GREEN-VARIANT-|Differential check|Required observable verdict|
|---|---|---|
|002|Create with Color but missing Size; independently add undeclared dimension with Color and Size present|Reject MISSING_DIMENSION_VALUE, then UNEXPECTED_DIMENSION_VALUE; verify no extra variant|
|003|Size allows active M,L; try XL, then deactivate L and submit L|Reject INVALID_DIMENSION_VALUE and ATTRIBUTE_OPTION_INACTIVE respectively|
|005|Existing text Color black handle; create distinct SKU with Color whitespace/case equivalent|Reject DUPLICATE_VARIANT_COMBINATION|
|006|Existing length Size 200 mm; submit 20 cm; separately reorder display and submit equivalent with a different client identity if supported|Same logical identity; reject DUPLICATE_VARIANT_COMBINATION, not a SKU collision|
|007|Length Size 300 mm, HandleLength 1200 mm as technical; read original, change technical, re-read; attempt nontechnical definition assignment|Correct readable technical value; selected dimensions unchanged; identity only selected dimension; INVALID_VARIANT_TECHNICAL_VALUE|
|008|Fresh catalog: assign raw padded uppercase ABC-001, then assign case equivalent to another variant elsewhere|Read lowercase abc-001 then reject with SKU_ALREADY_EXISTS|
|011|Fixed Pack without Pack axis, then a separate Pack-dimension model with permitted active Pack masters|Fixed pack inherited and excluded from identity; reject wrong kind/inactive where surfaced; use stable master identity before/after rename|
|012|Two variants, two product images; assign same source to both in different orders/primaries, then try image from another model|Independent order, at most one primary per variant, INVALID_VARIANT_MEDIA_ASSIGNMENT for other product|
|013|Active non-default variant with SKU, price, Pack, selections and history; record public options/resolution before; deactivate and recheck UI/API|Removed publicly and unresolvable; complete commercial data/history readable administratively; cannot reuse inactive SKU on another variant|

Record response status, representation and domain code separately. BLOCKED is not a product failure. Missing observation on any clause precludes PASS. No credential values or auth headers go in evidence.
