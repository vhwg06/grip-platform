# GRIP Catalog & Product — Sổ tay mô hình hàng hóa và thiết kế dữ liệu

**Đối tượng đọc:** Product Owner, Catalog Operator, UX/UI Designer, BA, frontend/backend developer.  
**Phạm vi:** quản trị danh mục, master data, ProductModel, cấu hình Variant/SKU, quy cách bán, hình ảnh, giá, xuất bản và các read model dùng cho storefront.  
**Mốc đối chiếu implementation:** [`3cba7143`](https://github.com/vhwg06/grip-platform/tree/3cba71430e874d2517932a168663d1d78188f53a), nhánh main tại thời điểm biên soạn.

Đây là tài liệu diễn giải nghiệp vụ và data contract của **platform hiện có**, không phải đề xuất thay thế schema. Chỗ nào là quy ước thiết kế/đề xuất mở rộng sẽ được ghi rõ. Đọc [SRS Catalog](srs/catalog/srs_001_product.md) khi cần yêu cầu normative, [Semantic invariants](srs/catalog/01-semantic-invariants.md) khi thiết kế storefront. Tài liệu này không xác nhận runtime production hoặc acceptance/pixel parity.

**Đọc nhanh theo nhu cầu:**
- Thiết kế danh mục và cấu hình hàng: §1–5 (ngữ nghĩa, schema, properties, ví dụ).
- Làm màn quản trị hàng hóa: §6, §8 (workflow, readiness, API).
- Thiết kế Catalog/PLP/PDP/Cart: §7, §9 (mapping field và state).
- Lên roadmap bổ sung platform: §10 (gaps cần quyết định).

## 1. Mental model: "một sản phẩm" thực ra là gì?

| Khái niệm | Ý nghĩa trong GRIP | Ví dụ | Không phải |
|---|---|---|---|
| Category | Phân loại hàng hóa, có cây cha-con | Nội thất → Ghế → Ghế ăn | Product schema, bộ thuộc tính bắt buộc |
| Attribute Definition | Từ điển định nghĩa **một thuộc tính** có kiểu giá trị | Chiều cao mặt ghế; Hoàn thiện | Giá trị cụ thể của hàng hóa |
| Attribute Option | Giá trị có ID/code ổn định, thuộc đúng một definition kiểu Enum | Nhỏ, Lớn | Chuỗi nhập tùy ý hoặc SKU |
| Master Data | Bản ghi dùng chung Material, Finish, Pack | Gỗ cao su; Nâu óc chó; Bộ 2 chiếc | Thuộc tính tự do, tồn kho hoặc giá |
| ProductModel | Một sản phẩm khách nhận diện, tìm kiếm, mở PDP | Ghế ăn LAM | Một SKU riêng cho mỗi màu |
| Fixed Attribute | Đặc tính chung của toàn bộ Model | Vật liệu khung = gỗ cao su | Lựa chọn mua |
| Variant Dimension | Trục cấu hình khách chọn, tham gia định danh Variant | Hoàn thiện; chiều cao; quy cách | Số lượng mua hoặc thông số chỉ đọc |
| Variant Technical Value | Đặc tính chỉ gắn một Variant, không tạo danh tính | Độ sâu mặt ghế | Trục sinh tổ hợp |
| Variant | Cấu hình bán được thực tế thuộc một Model | LAM, nâu, cao 46 cm, bộ 2 | ProductModel hoặc số chiếc lẻ |
| SKU | Mã thương mại toàn hệ thống, của đúng một Variant | `LAM-WN-460-P2` | Slug hoặc nhãn hiển thị |
| Default Variant | Variant được chọn rõ ràng làm cấu hình bắt đầu | LAM, sáng, 42 cm, 1 chiếc | Variant đầu tiên/rẻ nhất do UI đoán |
| Inventory | Số lượng đơn vị bán hiện có của từng Variant | Còn 8 bộ 2 chiếc | Số chiếc trong 1 bộ |
| Public projection | Dữ liệu đọc đã lọc theo khả năng bán, cho Catalog/PDP | Một thẻ LAM, các lựa chọn hợp lệ | Toàn bộ DB hoặc admin DTO |

**Quy tắc quan trọng:** Catalog hiển thị Model; PDP chọn cấu hình; Cart và Checkout mua **Variant xác định** với số lượng đơn vị bán. Không làm một sản phẩm mỗi biến thể, không suy ra SKU từ tên/ảnh, không đồng nhất Pack với purchase quantity.

### Quan hệ nghiệp vụ và storage

```mermaid
erDiagram
    catalog_refs ||--o{ catalog_refs : "category hierarchy / enum option"
    catalog_refs ||--o{ catalog_ref_categories : categorizes
    products ||--o| catalog_ref_categories : classification
    products ||--o{ catalog_fixed_values : fixed
    catalog_refs ||--o{ catalog_fixed_values : definition
    products ||--o| catalog_model_schema : typed_schema
    catalog_model_schema ||--o{ catalog_model_dimensions : dimensions
    catalog_refs ||--o{ catalog_model_dimensions : definition
    catalog_model_dimensions ||--|{ catalog_dimension_options : choices
    products ||--o{ sellable_variants : owns
    sellable_variants ||--o| catalog_variant_tuples : typed_identity
    catalog_variant_tuples ||--o{ catalog_tuple_values : selected
    catalog_dimension_options ||--o{ catalog_tuple_values : option
    sellable_variants ||--o| inventory : quantity
    catalog_model_schema ||--o{ catalog_technical_definitions : permits
    catalog_technical_definitions ||--o{ catalog_technical_values : values
    catalog_variant_tuples ||--o{ catalog_technical_values : technical
    products ||--o{ catalog_product_media : gallery
    catalog_product_media ||--o{ catalog_variant_media : assigned
    sellable_variants ||--o{ catalog_variant_media : uses
    products ||--o| catalog_product_measurements : measures
    catalog_variant_tuples ||--o| catalog_variant_pack_refs : assigned_pack
```

Sơ đồ lược giản, không biểu diễn mọi FK phụ; Default là FK từ `products(id,default_variant_id)` đến `sellable_variants(product_id,variant_id)`. Master reference trong option/fixed/technical/pack trỏ `catalog_refs.id`. Dữ liệu cũ (legacy) có thể không có `catalog_model_schema` hoặc tuple. Không invent một typed schema từ dữ liệu legacy.

## 2. Từ điển ProductModel và Variant

### 2.1 ProductModel — bảng `products`

| Field (DB / staff) | Kiểu | Meaning / quy tắc | Thiết kế hiển thị |
|---|---|---|---|
| `id` | text PK | Định danh nội bộ ổn định; khác slug | Key cho API/relations, không là tiêu đề |
| `slug` | text unique | Đường dẫn public; normalize tiếng Việt, sinh từ tên nếu thiếu; sửa chỉ khi draft, giữ cả khi archived | URL PDP; kiểm tra trùng, không tự đổi khi sửa tên |
| `name` | text | Tên thương mại; tối đa 160 ký tự; draft có thể trống với slug hợp lệ nhưng publish bắt buộc | Card/title PDP/ô tìm sản phẩm |
| `category` | text, link `catalog_ref_categories.category_id` | Nhãn category đồng bộ với master reference. Staff ghi tên category thật; không tự tạo tên tùy ý | Picker danh mục; public filter theo nhãn; ID ổn định cho admin |
| `description` | text | Mô tả chung của cả Model, tối đa 5000 ký tự | Tóm tắt Card/PDP, nội dung searchable |
| `warranty_summary` | text or null | Nội dung bảo hành tự biên soạn, tối đa 2000 ký tự; không phải thông tin claim | Accordion bảo hành nếu có; null là chưa cung cấp |
| `price_vnd` | bigint ≥ 0 | Cột legacy/compat; public giá gốc của **default Variant**. Đơn vị VND nguyên | Không dùng làm nguồn giá thay cho Variant |
| `image` | text or null | Đường dẫn nội bộ, compatibility/primary image; gallery chuẩn dùng bảng media | Ảnh thẻ và fallback |
| `default_variant_id` | text or null | Variant cùng Model, phải sale-ready khi đã chọn | Cấu hình và giá khởi điểm khi vào PDP |
| `status` | enum text | `draft` / `published` / `archived` (SRS Draft/Active/Discontinued) | Bản nháp / Đang bán / Ngừng kinh doanh |
| `merchandising` | text or null | Một tín hiệu biên tập `new`, `hot`, `bestseller` | Nhãn Mới/Hot/Bán chạy, độc lập khuyến mãi |
| `revision` | bigint > 0 | Version optimistic của Model | Ẩn với khách; staff phát hiện stale và tải lại |
| `measurements.overallLength` | object or null | Chiều dài tổng thể **cấp Model**, lưu riêng dạng length chuẩn | Thông số kích thước, không phải option |

Staff projection còn cho `stock` (tổng qty của active variants) và `variants[]` active; đây là dữ liệu đọc tổng hợp, **không phải field sở hữu của ProductModel**. Với typed model phải đọc danh sách đầy đủ, kể cả inactive, từ endpoint typed variants. Bảng `products` không còn cột `stock` hay `variants` sau migration 0003.

### 2.2 Variant — `sellable_variants`, tuple và inventory

| Field | Meaning / nguồn chuẩn | UI / guard |
|---|---|---|
| `product_id`, `variant_id` | PK ghép; ID Variant thuộc một Model; public DTO viết `id` | Giữ cặp ID khi chuyển Cart, Save, Quote |
| `sku` | Mã thương mại unique toàn platform, cả SKU inactive; chuẩn hóa trim/lower khi typed create | Hiện SKU của cấu hình đang chọn; không edit để tái sử dụng |
| `label` | Nhãn cấu hình (thao tác generate ghép label theo thứ tự dimension, hoặc custom label lúc create) | Tên dễ đọc; không phải key để resolve. Pack projection có thể cập nhật nhãn hiện tại |
| `price_vnd` | Giá base chính xác của **một đơn vị bán Variant**; số nguyên VND 0–1.000.000.000.000 khi viết staff | >0 để sale-ready; không lấy giá Model nếu đang chọn Variant khác |
| `active` | Boolean vòng đời Variant | Inactive không xuất hiện ở public; vẫn giữ identity |
| `stock` / `inventory.qty` | Số đơn vị bán còn; số nguyên 0–1.000.000 khi staff edit | Stock 0 ≠ inactive; không đưa raw stock ra public |
| `finish`, `size_label`, `pack` | Cột display legacy; typed Variant có nguồn semantic ở tuple/catalog_current_variants; DTO dùng `size` | Chỉ hiển thị, không sửa tay identity hoặc suy ID từ label |
| `canonical` | Khóa tổ hợp chuẩn do server tính, unique trong Model | Chỉ admin kỹ thuật/diagnostic; không dùng làm text cho khách |
| `selection` / `typed_selection` | Map definition UUID → giá trị nguồn đúng kiểu. Tuple dùng option key ổn định | Màn chọn lọc theo ordered dimensions, không tự build SKU |
| `technical` | Các giá trị theo Variant đã khai báo scope technical | Thông số thay đổi khi chọn Variant, không là selector |
| `pack_details` | Structured Pack projection: `reference_id,name,selling_unit,base_unit,quantity`; có thể null | Tách quy cách và số lượng mua; chỉ diễn giải chiếc/bộ khi có dữ liệu |
| `assembly_eligible` | Dữ liệu đủ điều kiện dịch vụ lắp ráp trong commerce (migration 0203) | Không cho rằng mọi SKU có lắp đặt; không tự tạo dimension |
| `sale_ready` | Derived staff typed projection: active + giá >0 + đầy đủ tuple | Badge "Sẵn sàng bán", độc lập stock & published |

Catalog không sở hữu warehouse, vị trí kệ, lô nhập, giá vốn, nhà cung cấp, barcode/GTIN, tồn theo kho, po, reservations hoặc chính sách hoàn trả. Inventory trong implementation hiện có là một bảng lượng đơn giản gắn cặp Model/Variant. Không vẽ các UI này như tính năng đã có.

## 3. Master data và ý nghĩa thuộc tính (Property dictionary)

Schema thực tế: một bảng `catalog_refs` dùng `kind` phân biệt 6 loại, không phải 6 bảng độc lập.

### 3.1 Các field dùng chung và ràng buộc

| Field | Kiểu / ý nghĩa |
|---|---|
| `id` | UUID, định danh được server cấp. Mọi liên kết dùng ID ổn định này |
| `kind` | `category`, `definition`, `option`, `material`, `finish`, `pack`; không đổi kind |
| `code` | Semantic key, unique không phân biệt hoa thường trong kind + parent; khi đã dùng thì khóa |
| `name` | Nhãn hiển thị 1–120 ký tự, có thể sửa; unique không phân biệt hoa thường trong kind category/material/finish/pack |
| `description` | Giải nghĩa và hướng dẫn sử dụng (0–1500 ký tự) |
| `position` | Thứ tự hiển thị, không ảnh hưởng danh tính SKU |
| `active` | Có được gán mới không; deactivation không xóa các liên kết đã có |
| `ever_used` | Đã từng được sử dụng; khóa semantic metadata. Không cho user chỉnh |
| `revision` | Version của bản ghi master; cập nhật phải gửi revision đúng |
| `parent_id` | Category cha hoặc Definition enum của Option; các kind khác null |
| `value_kind` | Chỉ cho Definition: text/number/boolean/enum/master_reference |
| `unit`, `unit_family` | Chỉ cho Number; mm/cm, family length (DB generated) |
| `target_kind` | Chỉ cho MasterReference: material/finish/pack |
| `swatch` | Chỉ Finish/Option; đường dẫn media nội bộ, không phải màu CSS/ảnh variant |
| `selling_unit`, `quantity`, `base_unit` | Chỉ Pack: đơn vị bán, số nguyên dương đơn vị cơ sở trong 1 đơn vị bán, tên đơn vị cơ sở |

- Category cha phải là category; không chu trình; không gán category inactive cho Model mới. Đổi tên category đồng bộ label sản phẩm; inactive chặn xuất bản Draft nhưng không tự gỡ Model đã published.
- Option thuộc đúng definition enum; một code độc lập với label; không dùng option của definition khác. Code/parent không đổi sau khi dùng.
- Definition cho phép sửa tên, description, position; code/value_kind/unit/target_kind khóa sau first use. Không đổi enum thành kiểu khác nếu còn option.
- Material là **vật liệu cấu tạo**, Finish là **bề mặt/hoàn thiện**. Ví dụ finish "Nâu óc chó" không chứng minh vật liệu là gỗ óc chó. Pack là metadata đơn vị bán, không phải kích thước kiện vận chuyển.
- Retire bằng active=false, không hard delete. References inactive hiện hữu vẫn đọc được; không gán mới/sinh tổ hợp mới từ inactive. Nếu cần bỏ một SKU khỏi bán, dùng Variant inactive, không chỉ retire master.
- Pack master cho phép đổi display và metadata quy cách kể cả khi đã dùng theo implementation. Đây là thay đổi thương mại: tác động current projection của mọi Variant tham chiếu, bump revision Model/schema liên quan; không sửa lịch sử. Khuyến nghị tạo Pack mới khi thay bản chất hàng hóa để tránh vô tình đổi đơn vị khách đã chọn.

### 3.2 Value Kind — chọn loại dữ liệu trước khi thiết kế form

| Kind | Input giá trị API | Ý nghĩa | UI editor | Chuẩn hóa / readback cần biết |
|---|---|---|---|---|
| text | `"Chống trầy"` | Văn bản linh hoạt | Text field | Collapse whitespace; identity dimension lower-case; không thay enum bằng text để tạo catalog rời rạc |
| number | `{"amount":42,"unit":"cm"}` | Độ dài thực, **không phải numeric generic** | Numeric input + mm/cm | ≥0, tối đa 6 chữ số thập phân đầu vào, checked integer scale 1 mm = 1.000.000; 42 cm = 420 mm |
| boolean | `true` / `false` | Một đặc tính đúng/sai | Radio/checkbox với trạng thái rõ | JSON bool, không dùng chuỗi "Có"/"false"; thiếu dữ liệu khác false |
| enum | UUID của Option | Lựa chọn hữu hạn do Definition quản lý | Select/radio/swatch nếu có dữ liệu | Option đúng parent; key canonical dùng code, không label |
| master_reference | UUID của Material/Finish/Pack | Tham chiếu master dùng lại toàn hệ thống | Picker lọc đúng target_kind | ID thật; không dùng name, không stringify ID thành label |

**Sự khác biệt read/write:** Dimension source giữ payload trên và trả `key,label,value,active`; Fixed Number ghi amount/unit nhưng đọc `{"mm":420}`; Technical Number ghi amount/unit nhưng đọc `{"millimetres_scaled":420000000,"scale":1000000}`. Fixed/Technical Enum ghi UUID, đọc code và `reference_name` (staff Fixed thêm `reference_id`); Master ghi UUID và ưu tiên hiển thị `reference_name`. Không lấy nguyên readback của Number/Enum làm write payload. `measurements.overallLength` dùng contract khác: `{"value":42,"unit":"cm"}` lúc ghi, đọc `{"value":420,"unit":"mm"}`; gửi null rõ ràng để clear. Không dùng kg, g, m², độ C, watt, tiền trong Number v1. Legacy resolve có normalizer chuỗi độ dài mm/cm/m riêng, không đồng nghĩa typed support m.

### 3.3 Quyết định property thuộc scope nào?

Một Attribute Definition chỉ được dùng **một trong ba scope trên một Model**. Cùng definition có thể có scope khác trên một Model khác. DB/API trả `ATTRIBUTE_SCOPE_CONFLICT` nếu gán trùng.

| Câu hỏi | Nếu có | Nếu không |
|---|---|---|
| Khách có phải chọn giá trị này trước khi đặt hàng và giá trị khác tạo một hàng hóa/SKU khác? | Variant Dimension | Xét tiếp |
| Giá trị có khác nhau giữa các Variant nhưng không phải lựa chọn độc lập? | Technical Value | Xét tiếp |
| Giá trị chung, đúng với mọi Variant? | Fixed Attribute (hoặc native Model field nếu đã có) | Không gán bừa; xem lại độ đầy đủ dữ liệu |
| Là tên, mô tả, bảo hành hoặc chiều dài tổng thể chung? | Native Model Property | Dùng definition khi phù hợp, không duplicate field |
| Là giá, trạng thái bán, ảnh Variant, tồn kho hoặc số lượng mua? | Field/command chuyên biệt, **ngoài attribute scopes** | — |

Ví dụ thuộc tính gợi ý cho ngành nội thất (không phải các bản ghi đã tồn tại):

| Property | Kind / target | Scope phù hợp | Vì sao / ví dụ |
|---|---|---|---|
| Vật liệu khung | master_reference → material | Fixed | Gỗ cao su, đúng với mọi SKU |
| Hoàn thiện bề mặt | master_reference → finish | Dimension role finish nếu cho chọn; Fixed nếu chỉ một loại | Sáng / Nâu |
| Màu vải | enum | Dimension finish hoặc other | Chỉ khi màu là lựa chọn có SKU riêng |
| Chiều cao mặt ghế | number length | Dimension size nếu cho chọn | 42 cm / 46 cm |
| Độ sâu mặt ghế | number length | Technical khi theo cấu hình, Fixed nếu thực sự chung | 38 cm, 40 cm |
| Có tựa lưng | boolean | Fixed hoặc Technical | true/false |
| Kiểu dáng | enum | Fixed nếu là bản chất model | Hiện đại / cổ điển |
| Hướng dẫn bảo quản | text | Fixed hoặc information content | Không sinh SKU từ câu mô tả |
| Quy cách bán | master_reference → pack | Dimension pack nếu khách chọn bộ khác nhau; Fixed Pack nếu chung | 1 chiếc, Bộ 2 chiếc |
| Khối lượng tối đa | Chưa hỗ trợ g/kg typed | Cần mở rộng schema | Không bỏ đơn vị vào Number length |
| Chiều dài tổng thể | Native measurements.overallLength | Model | Null nếu chưa biết/không có giá trị chung; nếu kích thước thay đổi theo tùy chọn, mô hình hóa đúng dimension/technical thay vì quảng cáo số chung sai |

**Không tồn tại** Product Type, Family, Attribute Set, category-owned schema, multi-level ProductModel theo SRS. Category là taxonomic navigation; mỗi Model khai báo riêng danh sách Fixed/Dimensions/Technical. Có thể định nghĩa profile nhập liệu theo nhóm sản phẩm trong tài liệu nghiệp vụ nội bộ, nhưng không nói nó đã tự áp schema trong platform.

## 4. Typed schema, định danh và hợp lệ

### 4.1 Storage contracts

| Bảng | Key / các field chính | Vai trò |
|---|---|---|
| `catalog_ref_categories` | product_id PK, category_id | Một category link cho Model |
| `catalog_fixed_values` | (product_id,definition_id), value JSONB, reference_id? | Values chung |
| `catalog_model_schema` | product_id PK, revision | Opt-in kiểu typed; revision riêng |
| `catalog_model_dimensions` | (product_id,definition_id), role, position | Trục lựa chọn có thứ tự |
| `catalog_dimension_options` | (product_id,definition_id,option_key), source_value, label, reference_id?, position | Allowed values của trục trong Model |
| `catalog_variant_tuples` | (product_id,variant_id), canonical unique theo product | Định danh chuẩn hóa |
| `catalog_tuple_values` | (product_id,variant_id,definition_id), option_key | Một giá trị mỗi trục |
| `catalog_technical_definitions` | (product_id,definition_id), position | Definition được cho phép ở Variant technical |
| `catalog_technical_values` | (product_id,variant_id,definition_id), value JSONB, reference_id? | Value cụ thể không tham gia SKU |
| `catalog_variant_pack_refs` | (product_id,variant_id), pack_id | Pack assignment riêng cho typed Variant không có Pack dimension |
| `catalog_product_measurements` | product_id PK, overall_length_scaled | Optional native Model length |
| `inventory` | (product_id,variant_id), qty | Lượng bán của SKU, không nằm trong tuple |

Role hợp lệ: `finish`, `size`, `pack`, `other`. Mỗi finish/size/pack tối đa một; other có thể nhiều. Role pack bắt buộc definition master_reference → pack. Mọi dimension đều có ít nhất 1 giá trị, tối đa 12 dimension per Model, tối đa 1000 value mỗi dimension; việc sinh tổ hợp còn bị chặn bởi giới hạn ở dưới.

Canonical key tính từ cặp definition code + normalized option key, sort theo code, escape ký tự khóa; thứ tự UI, nhãn, currency/giá, stock, technical, ảnh không tham gia. Number dùng scaled mm, text lower-case + collapse spaces, enum dùng option code, master reference dùng UUID. Chỉ server có quyền tính, không tin canonical client gửi.

Không có typed schema ban đầu nếu đã có legacy Variant hoặc Model đã publish. Model draft chưa có variants có thể sửa cấu trúc typed trước khi tạo Variant; đã có Variant **hoặc** Model không còn draft thì không thêm/bớt/đổi definition hay role. Có thể reorder nhóm/option và thêm allowed value hợp lệ; không remove value đã dùng. Variant đã tạo giữ tổ hợp bất biến: thay option thực sự thì tạo Variant thay thế, không sửa SKU cũ.

### 4.2 Generation có kiểm soát

- Cartesian count = tích số allowed values, không đồng nghĩa số SKU đã/sẽ bán. Model typed 0 dimension có đúng 1 tổ hợp rỗng.
- Preview không lưu dữ liệu, phân loại `new/existing/excluded`; option/Pack inactive không sinh mới, tổ hợp cũ vẫn nhận diện.
- >100 combinations: warning; >1000: chặn preview/generate; tối đa 500 Variant đã tạo (kể cả inactive) trên một typed Model. Generic legacy input có giới hạn riêng 64 variants.
- Generate chỉ tạo dòng đã chọn; trả per-item `created/existing/failed`. Lặp lại lựa chọn đã tồn tại không tạo duplicate; stale request chỉ replay khi mọi tổ hợp đã tồn tại. Manual create đòi selection đủ, SKU riêng; duplicate combination bị reject.
- Variant mới inactive, giá 0, stock 0. Sau đó cấu hình giá, status và stock bằng command phù hợp; chọn default sale-ready.
- Kích thước và các option tương thích phải xét từ những Variant đã tồn tại và public-ready, không tự mở mọi Cartesian combination cho shopper.

### 4.3 Pack — đơn vị bán, không phải purchase quantity

| Cách biểu diễn | Khi dùng | Ảnh hưởng identity |
|---|---|---|
| Pack là Dimension | Khách chọn 1 chiếc hoặc Bộ 2/Bộ 4 như một phần cấu hình | Có: Pack reference nằm trong tuple. Không bulk-reassign sang Pack khác |
| Pack là Fixed Attribute | Tất cả Variant mặc định chung một quy cách | Không: đọc current Pack thừa kế khi không có pack role; chỉ nên khai báo một fixed Pack |
| Pack metadata riêng trên Variant | Variant typed không có Pack dimension; staff gán Pack được phép | Không: `catalog_variant_pack_refs`; override fixed Pack nếu có |
| Legacy label | Dữ liệu cũ chỉ có chuỗi pack | Không suy ra số chiếc, ID hoặc Pack Details nếu chưa có structured data |

Current projection precedence: assigned Pack → Pack dimension → Fixed Pack (chỉ typed, không có Pack dimension) → legacy label. Guard không cho assign Pack riêng nếu có Pack dimension. Nếu nhiều fixed Pack definitions, view chọn theo position/ID: nghiệp vụ nên tránh mơ hồ, không dựa vào thứ tự để giả lập multiple Pack. Sự thay đổi reference hiện tại phải phản ánh ở báo giá/cart mới và được refresh/review nếu đã có snapshot cũ; đơn hàng/quotation lịch sử chỉ đọc snapshot đã lưu, không sửa ngược.

Ví dụ: Pack `name="Bộ 2 chiếc", selling_unit="Bộ", quantity=2, base_unit="chiếc"`; Variant price_vnd=1.590.000; inventory.qty=8. Khách mua quantity=3 → 3 bộ, 6 chiếc vật lý, giá gốc hàng 4.770.000₫ (trước điều chỉnh commerce). Khi ghi nhận đơn theo lượng mua 3, lượng tồn giảm theo 3 đơn vị bán (3 bộ), không phải 6 bộ. Nếu Pack fixed có quantity=1, vẫn là metadata riêng; nếu null, không giả định số chiếc.

## 5. Case study: tạo Catalog hàng nội thất từ thiết kế đến dữ liệu

Dữ liệu minh họa tự đặt, không phải SKU hoặc dữ liệu production đã có.

### 5.1 Bản thiết kế và vocabulary

Model: **Ghế ăn LAM**, slug `ghe-an-lam`, Category `Ghế ăn` (cha `Ghế`). Mô tả: Ghế ăn khung gỗ cao su; có hai kiểu hoàn thiện và hai chiều cao chỗ ngồi.

| Object | Code ví dụ | Value / reference |
|---|---|---|
| category | ghe-an | Ghế ăn, parent là Ghế đã tồn tại |
| material | rubberwood | Gỗ cao su |
| finish | oak-light, walnut-brown | Sáng, Nâu óc chó |
| pack | single, set-2 | Chiếc (1 chiếc/chiếc), Bộ 2 chiếc (2 chiếc/bộ) |
| definition | frame-material | master_reference/material |
| definition | surface-finish | master_reference/finish |
| definition | seat-height | number, mm, unit_family length |
| definition | selling-pack | master_reference/pack |
| definition | seat-depth | number, mm |
| definition | backrest | boolean |

Model fixed: frame-material = rubberwood UUID; backrest = true. Model dimension order: surface-finish → seat-height → selling-pack. Technical def seat-depth, value theo SKU. Không đặt chung overallLength nếu chưa có kích thước tổng thể dùng chung; không đặt Warranty nếu chưa có chính sách xác nhận.

### 5.2 Chỉ tạo SKU bán thực tế

2 finish × 2 heights × 2 packs = 8 tổ hợp có thể có. Do kinh doanh chỉ có 4 cấu hình, chọn 4 khi generate hoặc manual create với SKU riêng.

| SKU minh họa | Finish | Chiều cao ghế | Pack | Giá base/đơn vị bán | Tồn | Active |
|---|---|---|---|---:|---:|---|
| LAM-LT-420-P1 | Sáng | 420 mm | Chiếc | 850.000₫ | 20 chiếc | Có, default |
| LAM-LT-420-P2 | Sáng | 420 mm | Bộ 2 | 1.590.000₫ | 8 bộ | Có |
| LAM-WN-460-P1 | Nâu | 460 mm | Chiếc | 920.000₫ | 0 chiếc | Có |
| LAM-WN-460-P2 | Nâu | 460 mm | Bộ 2 | 1.690.000₫ | 5 bộ | Có |

Các tổ hợp còn lại không tạo, không show như "sắp có" tùy tiện. Default 850.000₫ rõ ràng, 4 variants ready (kể cả SKU hết hàng; checkout eligibility kiểm tra riêng). Sáng→420 mm; Nâu→460 mm; chọn chiều cao hợp lệ và Pack trước add to cart. Ảnh Model là ảnh tổng quan; chỉ gán ảnh gallery riêng đúng cho những Variant có ảnh confirmed, mỗi gallery có primary. Ghế nâu hết hàng riêng P1, P2 vẫn có thể mua, không đổi ngầm Pack hoặc SKU.

### 5.3 Payload minh họa (API staff, không chạy vào production)

Các UUID và revision ví dụ sau chỉ để đọc hiểu contract; phải tạo reference thật bằng API, thay ID và đọc revision hiện tại ở môi trường dev. Tất cả route bên dưới tương đối so với `/api/v1`.

Tạo reference Finish (master data) và Definition:

```json
{"kind":"finish","code":"oak-light","name":"Sáng","description":"Nhãn hoàn thiện, không hàm ý loại gỗ cấu tạo","position":0,"active":true}
```

```json
{"kind":"definition","code":"seat-height","name":"Chiều cao mặt ghế","value_kind":"number","unit":"mm","unit_family":"length","active":true}
```

POST `/admin/products` tạo Draft chưa có Variant. Category phải tồn tại active. Với typed mới, không gửi legacy variants.

```json
{"id":"lam-demo","slug":"ghe-an-lam","name":"Ghế ăn LAM","category":"Ghế ăn","description":"Ghế ăn khung gỗ cao su.","price_vnd":0,"stock":0,"status":"draft","variants":[]}
```

PUT `/admin/products/lam-demo/dimensions` (lần đầu revision=0 khi draft chưa có variants; sau đó lấy revision từ GET dimensions). UUID prefix 10000000 là các Definition, 20000000 là Finish master, 30000000 là Pack master; tất cả chỉ là ID minh họa.

```json
{
  "revision": 0,
  "dimensions": [
    {"definition_id":"10000000-0000-4000-8000-000000000001","role":"finish","values":["20000000-0000-4000-8000-000000000001","20000000-0000-4000-8000-000000000002"]},
    {"definition_id":"10000000-0000-4000-8000-000000000002","role":"size","values":[{"amount":42,"unit":"cm"},{"amount":460,"unit":"mm"}]},
    {"definition_id":"10000000-0000-4000-8000-000000000003","role":"pack","values":["30000000-0000-4000-8000-000000000001","30000000-0000-4000-8000-000000000002"]}
  ]
}
```

POST `/admin/products/lam-demo/combinations/preview` (không cần body; lấy revision + rows). POST `/admin/products/lam-demo/variants/create` để đặt SKU chính xác thay vì để server generate mã.

```json
{
  "revision": 1,
  "sku": "LAM-LT-420-P1",
  "selection": {
    "10000000-0000-4000-8000-000000000001": "20000000-0000-4000-8000-000000000001",
    "10000000-0000-4000-8000-000000000002": {"amount":420,"unit":"mm"},
    "10000000-0000-4000-8000-000000000003": "30000000-0000-4000-8000-000000000001"
  }
}
```

Thay UUID và `revision` đúng sau từng lần tạo/gán. Sau khi server trả `variant_id`, PUT `/admin/products/lam-demo/typed-variants/{vid}` với revision schema hiện tại:

```json
{"revision":2,"price_vnd":850000,"active":true,"stock":20}
```

Lần tiếp theo set Default bằng `{"revision":3,"default_variant_id":"<variant_id thật>"}`. Nếu chỉ chỉnh giá, **không gửi stock cũ**. Khi thay default/retire default cũ, gửi replacement sale-ready trong command liên quan, kiểm soát transaction. Đọc lại sau write, thiết lập fixed values/technical/gallery/optional measurements, đọc readiness; nếu đủ 8/8 điều kiện mới thực hiện lifecycle Publish.

Public resolve POST `/catalog/products/ghe-an-lam/resolve` với object dimensions cùng kiểu selection như trên (UUID definition → value). Nếu kết quả `variant:null`, chưa có cấu hình bán phù hợp, không tự chọn SKU gần nhất. Kiểm tra `POST /cart/eligibility` với `{"product_id":"lam-demo","variant_id":"<id từ resolve>","requested_qty":2}`; đây là advisory, Checkout vẫn kiểm tra thực tế.

## 6. Quy trình vận hành Admin và trạng thái dữ liệu

### 6.1 Workflow từ danh mục đến hàng bán

| Bước | Task | Điều kiện để chuyển bước |
|---|---|---|
| 1 | Chuẩn hóa category, definition, options, material/finish/pack | Code ổn định, type đúng, không trùng, active |
| 2 | Tạo Draft Model | Category thật; tên, slug, description xác định; không phát hành ngầm |
| 3 | Biên tập Fixed values, measurements, warranty | Giá trị chung đúng, không trùng scope |
| 4 | Khai báo typed dimension group và allowed values, technical defs | Xem lại vai trò và cấu hình trước khi có SKU; chọn thứ tự UI |
| 5 | Preview combinations, generate subset hoặc manual SKU | Dòng mới hợp lệ; đọc kết quả độc lập |
| 6 | Cập nhật từng SKU: giá, active, stock, technical, Pack nếu phù hợp | Đúng một SKU mỗi tuple; tránh ghi đè fields ngoài intent |
| 7 | Gallery, primary, Variant assignments | Hình ảnh thuộc Model; alt thật; Variant own primary hoặc fallback |
| 8 | Chọn Default Variant rõ ràng | Active, price >0, exact valid selection; không chọn mặc định từ SKU đầu |
| 9 | Private Storefront Preview + readiness | Xem cấu hình mặc định/khác/không sẵn sàng; sửa blockers |
| 10 | Xác nhận Publish | Readiness server fresh trong transaction |
| 11 | Duy trì model/SKU | Sửa metadata an toàn, thêm giá trị/SKU nếu hợp lệ; archive cuối vòng đời |

### 6.2 Lifecycle và readiness khác nhau

```mermaid
stateDiagram-v2
    [*] --> draft
    draft --> published : Publish + fresh readiness
    published --> archived : Discontinue
    archived --> [*]
```

Draft lưu để làm việc; published có thể sửa nội dung/thương mại trong guard; archived chỉ đọc, không republish, giữ slug và lịch sử. Generic DELETE bị reject. Implementation dùng versioned PUT status transition cho lifecycle, không có xóa vật lý hoặc unpublish. Draft preview là staff-only và không làm sản phẩm xuất hiện public.

Variant active/inactive là vòng đời riêng; sale-ready được tính, không checkbox riêng. Không disable/devalue Default khi chưa chuyển sang replacement sale-ready; không làm published mất SKU sale-ready cuối cùng. Sale-ready **không phụ thuộc stock >0**. Retire reference không phá identity/đọc lại lựa chọn cũ; public ready view không lọc trực tiếp theo active của master record.

Readiness API trả `ready,passed_count,total_count=8,blockers[],warnings[]`. Mỗi issue có `code,scope,target_id,section,field,message`. Checklist 8 điều kiện:

| Code nếu thiếu | Điều kiện | Nơi sửa |
|---|---|---|
| MISSING_NAME | Tên không trống | Overview |
| INVALID_CATEGORY | Có category active đúng loại | Overview |
| INVALID_FIXED_ATTRIBUTE | Giá trị fixed tham chiếu hợp lệ | Fixed values |
| ATTRIBUTE_SCOPE_CONFLICT | Mỗi definition dùng một scope | Fixed / Dimension / Technical |
| INVALID_VARIANT_DIMENSION | Các nhóm có option | Variants |
| MISSING_PRIMARY_MEDIA | Primary Model image hiện diện (readiness hiện kiểm tra products.image, gallery write đồng bộ cột này) | Media |
| NO_SALE_READY_VARIANT | Ít nhất một Variant active + price >0 + tuple hợp lệ nếu typed | Variants |
| DEFAULT_VARIANT_REQUIRED hoặc DEFAULT_VARIANT_NOT_SALE_READY | Có Default rõ ràng và sale-ready | Default selector |

Warning VARIANT_COMBINATION_WARNING nếu >100 không làm publish fail. Không tự chấm completeness dựa trên số ảnh hay số mô tả. Publish lỗi 422 PRODUCT_NOT_PUBLISHABLE với issues/readiness, transaction không chuyển status. Stale command 409 theo domain; tải lại đúng scope và revision, đừng tự retry bằng version mới khi người dùng chưa xem thay đổi.

### 6.3 Version scope và các thao tác bulk

Có **ba revision domain chính**: ProductModel (`products.revision`), typed schema (`catalog_model_schema.revision`), media (`catalog_media_versions.revision`); ngoài ra mỗi reference có own revision. Không giả định các số bằng nhau. Lấy version qua endpoint sở hữu trước khi ghi. Một số write bump nhiều scope (Pack, fixed, measurements, selling); đọc lại scope liên quan sau save. Fixed-values legacy contract chấp nhận revision optional, nhưng UI nên gửi đúng revision để chống stale. Media bulk nhận one revision + per-row assignments; trả row-level results, không coi toàn bộ success chỉ vì HTTP 200. Bulk giá/status/Pack của frontend là các command per-Variant, không có nghĩa một lần commit toàn bộ batch. Không chạy lại hàng đã thành công khi một hàng khác fail.

## 7. Media, public projections và mapping sang UI

### 7.1 Gallery và nội dung

| Storage | Ý nghĩa | Quy tắc hiển thị |
|---|---|---|
| `catalog_product_media`: product_id, media_id, path, alt, position, primary_image | Gallery Model có thứ tự | Tối đa 1 primary; published cần 1; local asset path; UI nên hỗ trợ alt |
| `catalog_product_image_owner` | Giữ owner của identity ảnh ngay cả khi xóa gallery entry | Media ID global unique; cùng asset path có thể được dùng bởi ID khác, không chuyển owner |
| `catalog_variant_media`: product_id, variant_id, media_id, position, primary_image | Gán ảnh với thứ tự và primary riêng SKU | Chỉ ảnh cùng Model; được share giữa các Variant cùng Model. Nếu Variant không có đúng own primary, fallback Model gallery |
| `catalog_product_information`: section_key,title,summary,body,position | Sections nội dung PDP sắp xếp | Collapsible sections, không encode SKU/stock vào prose |
| `catalog_material_facets`: product_id,label | Facet hiển thị dùng search/material filter | Tách master reference; không giả định fixed material tự sinh facet |
| `catalog_recommendations`: product_id,related_id,reason,position | Related models biên tập | Chỉ related Model public-ready, không self-link; lý do thật |

Gallery PUT sử dụng array order, id/path/alt/primary_image; Variant PUT array images media_id/primary_image. Mỗi gallery/assignment tối đa 64 phần tử. Nguồn ảnh là local relative path, không tự dựng URL/ảnh. ProductModel primary card không tự thay theo một SKU ngẫu nhiên. Nếu không có Variant gallery primary, bỏ gallery riêng khỏi public và dùng gallery chung. Information, material facets và recommendations hiện có DB/read APIs (có seed); catalog router đã kiểm tra không thấy staff write routes chuyên biệt cho ba bảng này. Cần mở rộng authoring nếu business muốn tự quản trị đầy đủ, không giả định editor đã có.

### 7.2 Mapping màn hình

| Surface | Dữ liệu ưu tiên | Quy tắc interaction |
|---|---|---|
| Admin References | ref kind, code, name, active, type, target/units, ever_used, revision | Form theo loại; chỉ edit field hợp lệ; giải thích retired/used |
| Admin Product list | id, name, image, category, status, default price, readiness | Một row/Model; filter status/search; status và publish readiness riêng |
| Admin Product editor | Model fields, fixed, measurements, warranty, gallery, typed schema, variants, default, readiness | Chia section theo scope, không trộn setting SKU vào Overview. Trạng thái archived read-only |
| Admin SKU table | variant_id, sku, selection labels, active, sale_ready, price_vnd, stock, pack_details, gallery status, technical | Row actions và bulk semantic; không sửa tổ hợp đã tạo; hiện rõ default |
| Listing / PLP | model.id, slug, name, category, image, price_vnd, variant_count, merchandising | Một card/Model. "4 lựa chọn", không suy "4 màu". Giá là default variant; lọc/sort giá base default tại API |
| Category navigation | current category names từ API | Hierarchy master staff không tự trở thành public tree; filter exact category label, không giả parent bao gồm descendants |
| PDP | model, ordered typed_dimensions hoặc legacy group, variants, media, fixed_values, measurements, information, related | Khởi tạo Default thật; chọn từng nhóm, clear lựa chọn downstream không tương thích. Giá/ảnh/SKU/technical chuyển theo resolved Variant; thiếu selection khóa CTA |
| PDP quantity | selected exact variant + pack_details + quantity, cart eligibility | +/- số đơn vị bán; show bộ/chiếc tách biệt; thông báo out-of-stock/quantity-limit, không show raw inventory |
| Cart / Checkout | product_id,variant_id,name,SKU,configuration,pack_details,quantity, server prices | Preserve identity, refresh/review drift; không đổi Variant thay khách hoặc nhân quantity vào Pack |
| Similar / content picker | Public-ready Model và reason/price nếu hợp lệ | Related item trả starting_price_vnd riêng (min ready variant); không biến giá mặc định trên card listing thành "từ" sai |
| Promotions / Reviews / Fulfillment | Read APIs của mỗi domain | Sale banner không suy từ merchandising, rating không fabricate, ETA không suy từ stock |

Các trạng thái UI cần thiết kế: loading, empty, error + retry, stale edit, archived read-only, blockers + jump-to-section, inactive master (readable but not assignable), no variant selection, incomplete selection, incompatible/invalid selection, zero-stock SKU (vẫn có thể thấy cấu hình), price refresh required, invalid/missing media fallback, add pending/success/failure. Khi có một lựa chọn duy nhất vẫn là một Variant; direct add chỉ dành cho một sale-ready cấu hình xác định và eligibility hợp lệ. Không flash dữ liệu demo khi live API lỗi; null khác 0 hoặc false.

### 7.3 Public API shapes và ranh giới

- List model DTO: `id,slug,name,description,category,default_variant_id,image,price_vnd,variant_count,merchandising,warranty_summary`. Pagination envelope `items,total,page,limit,has_more,revision` (revision fingerprint membership/order anchors, không phải optimistic edit revision).
- PDP detail: `{model,variants,typed_dimensions,dimensions,gallery,fixed_values,measurements,information,related}`. Variant DTO `id,sku,label,price_vnd,finish,size,pack,pack_details,image,typed_selection,technical,gallery`. `typed_dimensions` dùng UUID definitions, code, label, role, kind, active, values; với legacy dùng `dimensions` key/label/options.
- Readiness filter: Model published + explicit Default ready; Variant active, price >0 và complete typed tuple (legacy có cùng shape finish/size/pack như default). Public detail không chứa raw stock, warehouse, staff-only terms; legacy /products compatibility chỉ expose boolean available, không dùng làm DTO PDP đầy đủ.
- Resolve đầy đủ đúng kiểu + match duy nhất. Typed dimensions dùng UUID → source value, không dùng `key` hay label; legacy dùng string finish/size/pack. Response `{variant,compatible,typed_compatible}`; state partial/null không được create Cart line. UI phải theo các option hợp lệ từ rows public-ready có thật, backend xác nhận cuối cùng.
- `/cart/eligibility`: `requested_qty` positive integer, limit 99 đơn vị bán; trả eligible và reason (`unavailable/out_of_stock/quantity_limit/insufficient_quantity` hoặc null), không reserve. Checkout/Order cần authoritative quote và validate lại; snapshot lịch sử không đổi khi catalog thay đổi.

## 8. API reference — đường đọc/ghi hiện hữu

Base REST `/api/v1`, staff API yêu cầu staff session và quyền server; route đại diện đã đối chiếu `backend/src/main.rs`, `catalog*.rs`. ID ở staff là product id (không slug); public detail dùng slug. Các JSON dưới là shape công việc, không phải OpenAPI đầy đủ.

| Method + route | Mục đích / payload / version |
|---|---|
| GET, POST `/admin/references` | List; create theo kind/type fields, ID server cấp |
| PUT `/admin/references/{id}` | Edit metadata, revision reference; DELETE rejected |
| GET, POST `/admin/products` | List staff projection; create Draft ProductInput |
| PUT `/admin/products/{id}` | Full generic ProductInput + revision Model; typed phải preserve_variants=true, variants=[]; không đổi default qua generic path. Lifecycle draft→published→archived. Không gửi stock/price tổng như intent update SKU |
| GET `/admin/products/{id}/fixed-values` | Read fixed values |
| PUT `/admin/products/{id}/fixed-values/{did}` | `{value,revision}` (Model); type input theo §3 |
| GET, PUT `/admin/products/{id}/measurements` | `{revision,overallLength:{value,unit}}` hoặc explicit null, Model revision |
| GET, PUT `/admin/products/{id}/dimensions` | `{revision,dimensions:[{definition_id,role,values}]}` (schema revision); order qua array |
| POST `/admin/products/{id}/combinations/preview` | Đọc preview, revision, warning, rows; không persist |
| POST `/admin/products/{id}/combinations/generate` | `{revision,selected:[selectionMap]}`; per-row result |
| POST `/admin/products/{id}/variants/create` | `{revision,selection,sku,label?}` (schema); manual |
| GET `/admin/products/{id}/typed-variants` | Full typed rows, schema revision, canonical/selection/sale_ready/stock |
| PUT `/admin/products/{id}/typed-variants/{vid}` | `{revision,price_vnd?,stock?,active?,default_variant_id?}`; ít nhất một intent. null là absent; zero/false là deliberate |
| GET, PUT `/admin/products/{id}/technical-definitions` | `{revision,definition_ids:[UUID]}`; list includes status/has_values; max 64 |
| GET, PUT `/admin/products/{id}/typed-variants/{vid}/technical` | `{revision,values:{definitionUUID:value}}`; null value clears active definition, absent unchanged |
| PUT `/admin/products/{id}/typed-variants/{vid}/pack` | `{revision,pack_id}`; typed non-Pack-dimensional only |
| GET, PUT `/admin/products/{id}/gallery` | `{revision,media:[{id,path,alt,primary_image}]}` (media revision) |
| GET, PUT `/admin/products/{id}/typed-variants/{vid}/gallery` | `{revision,images:[{media_id,primary_image}]}` (media revision) |
| POST `/admin/products/{id}/typed-variants/bulk-media` | `{revision,items:[{variant_id,images}]}`; independent row results |
| GET, PUT `/admin/products/{id}/merchandising` | `{revision,status:"new"/"hot"/"bestseller"/null}` (Model revision) |
| GET `/admin/products/{id}/readiness` | Structured blockers/warnings; GET /admin/readiness/products map Draft readiness |
| GET `/admin/products/{id}/storefront-preview` | Private staff preview, no publish |
| GET `/catalog/categories` | Current public category name list |
| GET `/catalog/products` | `q,category,material,max_price,page,limit,sort`; page 1..100000, limit 1..100 (default 24), sort relevant/price-asc/price-desc/name; unknown fields invalid |
| GET `/catalog/products/{slug}` | Public detail by slug |
| POST `/catalog/products/{slug}/resolve` | `{dimensions:selectionMap}`; exact resolution và compatible groups |
| GET `/catalog/products/{slug}/recommendations` | Model + reason + starting_price_vnd, up to 6 published ready related |
| POST `/cart/eligibility` | product_id, variant_id, requested_qty; advisory |
| POST `/promotions/catalog-prices` | items [{product_id,variant_id}], automatic current effective unit price; no fabricated sale on failure |
| GET `/engagement/products/{id}/reviews` | Review data from Engagement |
| GET `/checkout/options?zone=...` | Fulfillment options from Commerce; not raw Catalog property |

Generic ProductInput hiện còn các compatibility fields: id, slug?, name, category, description, price_vnd, stock, status, image?, warranty_summary?, default_variant_id?, variants[], preserve_variants?, revision?. Omission warranty_summary giữ giá trị; explicit null/blank clear. Typed update dùng preserve_variants=true và giữ default hiện tại (hoặc omit), không dùng body variants để cập nhật tuple. API payload phải đọc lại từ server trước ghi; không trực tiếp insert/update database để bypass constraints, cache/revision, snapshot hoặc readiness.

## 9. Checklist để chuyển một bản thiết kế hàng hóa / Figma sang GRIP

Trước khi vẽ màn hình mới hoặc nhập dữ liệu thật, điền data brief này:

| Câu hỏi | Đầu ra cần có |
|---|---|
| Khách gọi mặt hàng là gì, nhóm hàng nào, slug nào? | Model name / description / category thật / unique slug |
| Các đặc tính chung nào có ý nghĩa khi so sánh hàng? | Property dictionary: code, label, kind, unit/target, Fixed values |
| Khách phải chọn những gì trước khi mua? | Ordered dimensions và allowed values, stable references |
| Tổ hợp nào thực sự bán được? | Ma trận SKU thực tế, không mặc định full Cartesian |
| Một SKU bán theo đơn vị nào, bên trong bao nhiêu? | Pack scope/reference, selling_unit, base_unit, quantity |
| Giá và stock được quản trị ở cấp nào? | VND per Variant, stock per selling unit, active flag, explicit default |
| Thông số nào khác theo SKU và không tạo tổ hợp? | Technical definitions/values, không duplicate fixed/dimension |
| Ảnh nào xác nhận toàn Model/Variant? | Ordered gallery, primary, alt, owner; unique media ID |
| Có thay đổi nào ảnh hưởng ID code, tuple, pack drift? | Phân loại semantic vs metadata; kiểm tra history; revise đúng scope |
| Người dùng khi lỗi, hết hàng, chưa đủ lựa chọn sẽ thấy gì? | State list cho Admin/PDP/Cart, API authoritative, no fake data |

### Field-level definition checklist cho BA/designer

Mỗi property tự định nghĩa cần có: **business meaning** (đo cái gì, thuộc đối tượng nào), display name VN, stable code, kind, unit hoặc master target, scope theo Model, allowed values/ID, có cho shopper chọn không, có làm thay SKU/giá/media/availability không, nơi hiển thị, null/false/zero behavior, owner chỉnh sửa và rules khi inactive. Chỉ gọi một property "filterable" nếu public query có nguồn/filter tương ứng; danh sách fields ở PDP không tự động trở thành facet.

## 10. Những khoảng trống cần business quyết định trước khi mở rộng (không phải claim đã có)

| Nhu cầu quản lý | Hiện tại / hướng xử lý |
|---|---|
| Category templates/required attributes theo ngành | SRS không chọn Category-owned schema; dùng checklist vận hành thủ công; nếu muốn tự áp schema cần quyết định domain và migration/API |
| Đơn vị diện tích, khối lượng, thể tích, công suất; multi-axis measurement | Number v1 length mm/cm, native overallLength only. Cần type/unit registry + validator/projection trước khi thiết kế field mới |
| Facet động theo tất cả attribute definitions, hierarchy filter, brand/style/price range | Public filter hiện q, exact category/material facet, max_price, sort; không suy QL master thành facet. Cần query/index/API/design contract mới |
| CRUD information sections / material facets / recommendations | DB + read projection có, authoring staff route chuyên biệt chưa thấy trong catalog code đã xem; xác định ownership và command cần bổ sung |
| Media upload/asset pipeline và public swatch metadata | Media dùng đường dẫn nội bộ, reference swatch có trong master; public TypedDim Choice không trả swatch. Muốn upload hoặc swatch thật cần contract media/public DTO, không chỉ vẽ frontend |
| Barcode, supplier, cost, tax classification, warehouse, stock movement, reservation, bundle of different SKUs | Không có fields/chức năng Catalog tương ứng trong schema đã đối chiếu. Inventory qty hiện là ledger đơn giản. Pack là số đơn vị cơ sở của cùng cấu hình, không phải bundle BOM |
| Product history/audit, import CSV, multi-language, staged publish, SEO meta | Không giả định đã có trong Catalog current API; lên yêu cầu/migration riêng nếu cần |

Các quyết định trên ghi rõ "extension"; không sửa SRS hoặc thêm field bằng JSON tùy ý để lách typed domain.

## 11. Nguồn đối chiếu / điểm vào code cho đội triển khai

- Ngữ nghĩa và UI: [SRS Product](srs/catalog/srs_001_product.md) §5–25; [Public Semantic Invariants](srs/catalog/01-semantic-invariants.md); [Browse](srs/catalog/02-browse-list-ui-ux.md); [PDP](srs/catalog/03-product-detail-ui-ux.md); [Merchandising/Cart](srs/catalog/04-merchandising-cart-interactions.md); [Admin](admin.md); [Storefront](storefront.md).
- Base schema: [0001 core](../backend/migrations/0001_core.sql), [0003 sellable variants](../backend/migrations/0003_sellable_variants.sql), [0100 public Catalog](../backend/migrations/0100_catalog_public.sql), [0410 refs](../backend/migrations/0410_catalog_refs.sql), [0420 dimensions](../backend/migrations/0420_catalog_dimensions.sql), [0421 technical](../backend/migrations/0421_catalog_support.sql), [0422 SKU](../backend/migrations/0422_catalog_sku_identity.sql), [0423 merchandising](../backend/migrations/0423_catalog_merchandising.sql), [0424 Pack assignment](../backend/migrations/0424_catalog_pack_assignment.sql), [0425 unit family](../backend/migrations/0425_catalog_reference_unit_family.sql), [0426 media ownership](../backend/migrations/0426_catalog_media_ownership.sql), [0700 version](../backend/migrations/0700_catalog_optimistic.sql), [0710 current Pack projection](../backend/migrations/0710_current_pack_projection.sql), [0711 warranty](../backend/migrations/0711_product_warranty_summary.sql), [0714 measurements](../backend/migrations/0714_product_measurements.sql).
- API: [routes](../backend/src/main.rs), [model DTO](../backend/src/model.rs), [product CRUD/lifecycle](../backend/src/catalog.rs), [reference/fixed/measurements/readiness](../backend/src/catalog_refs.rs), [typed dimension/generation/selling/technical/media](../backend/src/catalog_dimensions.rs), [public Catalog projections](../backend/src/catalog_public.rs).
- Frontend reference points: [Products admin](../frontend/src/features/admin/Products.svelte), [References admin](../frontend/src/features/admin/References.svelte), [TypedVariants](../frontend/src/features/admin/TypedVariants.svelte), [Admin API adapter](../frontend/src/features/admin/adminApi.ts), [Storefront repository](../frontend/src/features/storefront/repository.ts), [Catalog DTO](../frontend/src/features/storefront/catalog.ts), [PDP](../frontend/src/features/storefront/Detail.svelte), [selection compatibility](../frontend/src/lib/catalogSelection.ts).
- Acceptance: [master-data](reference-tests/catalog/master-data.feature), [product-model](reference-tests/catalog/product-model.feature), [variant](reference-tests/catalog/variant.feature), [variant-generation](reference-tests/catalog/variant-generation.feature), [public-query](reference-tests/catalog/public-query.feature), [bulk-variant](reference-tests/catalog/bulk-variant.feature). Backend developer tests: [catalog_dimensions_acceptance.py](../backend/tests/catalog_dimensions_acceptance.py), [catalog_refs_live.py](../backend/tests/catalog_refs_live.py), [catalog_model_semantics_live.py](../backend/tests/catalog_model_semantics_live.py), [catalog_pack_drift_acceptance.py](../backend/tests/catalog_pack_drift_acceptance.py), [catalog_public_acceptance.py](../backend/tests/catalog_public_acceptance.py), [catalog_readiness_live.py](../backend/tests/catalog_readiness_live.py). [Acceptance handoff](acceptance-handoff-catalog-cms-current.md) phân biệt historical evidence với kiểm chứng current target, gồm các owner-approved alternatives. Test trên disposable development fixture, không tạo hàng thật trong production.

**Cách bảo trì tài liệu:** khi đổi SQL migration / contract / scope, cập nhật data dictionary, payload mẫu, public mapping, các state và test tương ứng; phân biệt normative SRS với behavior thực tế bằng commit nguồn rõ ràng. Không có migration hoặc schema mới được triển khai chỉ vì nội dung sổ tay này.
