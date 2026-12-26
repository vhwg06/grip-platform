# Release5 independent functional API QA

Candidate `e2a9f57625d0dd3e3de080b2c1dfab11b8b5e057`. Evidence derives exclusively from the isolated running product's real HTTP interfaces observed in independent UI journeys, original canonical SRS, and synthetic fixture accounts.

## Result
60 passed, 0 failed, 3 blocked; 113 recorded HTTP calls in the final fresh regression. Not exhaustive SRS, Figma or security acceptance.

- Customer and support/operator normal session sign-in/own data views/logout; separate customers' own order histories.
- Browse/pagination, exact known finish-to-SKU resolution, positive and invalid quantity selection, public content.
- Actual HCM delivery/pickup fees and full assembly quote; one selected assembly unit out of three gives VND 9,800,000. Incompatible pickup assembly, missing consent, and excess assembly quantity rejected (422). HN pickup alternate collector quote accepted. A previous legacy assembly request was superseded by the new line-specific contract as confirmed via the actual checkout UI network.
- Two concurrent normal buyer submits with the same logical order, plus retry: one purchase, 201/200/200. Placement snapshot equals quoted amount and lines.
- Two legitimate synthetic customers shopping the last merchandise unit: one order and 201/409. Two shoppers applying the final coupon: one discounted order and 201/409; next quote declined. Failed recipient form fixed with same logical key: 422 then 201, one order.
- Editorial draft visibility, revision conflict across two editor saves (200/409), publish and later draft editing retaining previous public copy.
- Current signed-in sessions end on sign-out; 204 then 401.

## Outstanding
Last collection slot availability needs a known service-capacity fixture; outage behavior requires a supplied fault fixture; external real tender/invoice provider behavior is not tested. No claim of comprehensive authorization or security testing, complete admin readiness verification (independent admin QA owns those cases), visual fidelity, or every SRS lifecycle. This is a scoped functional QA report, not release sign-off. No implementation/DB/cache access, actual customer data, or real charges.

## Reproducibility
`suite.py` is independently authored and `api-results.json` contains exact case-level evidence and sanitized HTTP method/path/status traces. Run against a fresh locally isolated authorized fixture using the opaque coordinator launcher with a dedicated QA scratch directory and ports. Environment-provided synthetic identity credentials are required and never embedded or printed. Candidate SHA is supplied and verified by release coordination.
