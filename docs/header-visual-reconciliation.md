# Header source/reference reconciliation (release 4 evidence)

This is a developer analysis of the original Figma raster and committed release 4 developer capture, not a change to independent QA findings. Figma 637:104 (mobile) target is 390×64; the committed comparison records 98.922% exact pixels and 0.657% pixels differing by more than 10 on any RGB channel. Exact acceptance remains open.

Desktop Figma 637:103 target was returned as a 1024×53 raster (original frame 1408×72). Resize the committed 1408×72 developer capture to the actual reference raster using PIL Lanczos. Overall exact pixel proportion 82.037%; mean absolute RGB error 3.1017/255; 7.284% pixels exceed 10 RGB delta. The independent QA report separately measured approximately 82.039% exact. These are not equivalent to full visual acceptance.

| Region: source raster coordinates | Reference dark-ink bbox (x0,y0,x1,y1) | Resized actual bbox |
|---|---|---|
| Brand | 24,21,54,31 | 24,21,54,31 |
| Khám phá | 132,23,175,30 | 132,23,178,32 |
| Bộ sưu tập | 204,22,256,32 | 204,23,255,32 |
| Về GRIP | 299,22,336,30 | 299,23,336,30 |
| Tìm kiếm label | 535,23,574,30 | 536,22,574,30 |
| Search icon | No dark ink | 514,19,529,34 |
| Account, saved, cart controls | No dark ink | 881,19,993,34 |

Dark-ink bboxes threshold maximum of RGB channels <150 in corresponding regions. The first item's active accent in the Figma reference also differs from the developer capture of the Content route (third link active). Real geometry differences among matched text are no more than 2 pixels in alignment and 3 pixels in width in this downsampled raster. Excluding utility x≥810, search icon x504–529 and navigation x116–364 zones gives 1.6669 mean absolute channel error on the remaining 28,355 pixels, but this is a diagnostic mask, not an acceptance metric.

The search, account, save and cart actions are required functionality under the SRS and must remain usable with visible controls. Do not hide or remove them to improve a metric. For independent visual recheck use the correct catalog route and state with the original-size source export if available. Investigate any residual true geometry/type/color differences then; missing icon pixels in the reference and reduced export size are explicit reference limitations. Remaining target references and all other frame-level visual checks stay open.
