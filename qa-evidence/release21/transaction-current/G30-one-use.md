# G30 current R21 one-use coupon

Frozen b00340ddda739608a66653c353ac2513c97e1221. Isolated synthetic local fixture: actual staff created QAR21ONE 10% coupon, all products, use limit1; UI showed disabled 0/1, explicit activation then active 0/1.

- Two independent synthetic buyer contexts at 390/1440 valid cart/actual checkout quotes (200,200), each 319,000 VND discount (item 3,190,000, delivery80,000).
- Bounded concurrent ordinary UI local fake COD placement: exactly one201, 2,951,000 VND, one order identity; one409 and no order identity. Error “Mã ưu đãi không còn áp dụng. Vui lòng kiểm tra lại.” Losing review explicitly invalid quote.
- Independently fresh synthetic cart re-applies same coupon; actual promotions quote reason USAGE_LIMIT_REACHED, original merchandise total3,190,000, no discount.
- Fresh authorized staff UI confirms 1 / 1 redemption usage.

PASS current one-use coupon atomic redemption, visible stale quote and fresh reason/repricing. No real order, payment, delivery, provider, email or production action; only disposable local fake order; private IDs omitted.
