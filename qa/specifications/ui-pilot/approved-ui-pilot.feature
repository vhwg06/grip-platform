@grip-platform @spec-only
Feature: Existing bounded UI pilot acceptance specifications
  The scenarios mirror the exact reviewed 18-case inventory, for traceability only.
  Browser execution is not enabled by this document. Each scenario is UNTESTED or FIXTURE_BLOCKED.
  No scenario is accepted as tested; visual parity requires actual same-state evidence.

  # Pilot ID: browse-loaded-desktop
  # Lane: storefront; route: #/catalog; action: public-read; evidence scope: page
  # Figma node: 864:4561; native 1440x2360; viewport 1440x900; DPR 1
  # Manifest SRS: Catalog PUBLIC-001/008; Browse 12–24
  # Pinned SRS: docs/srs/catalog/srs_001_product.md §22 ListPublicProductModels; docs/srs/catalog/02-browse-list-ui-ux.md §§12–24
  # Fixture: compose-public-seed-differs-from-rich-design; disposition: UNTESTED
  # Existing conditional fixture dispositions: PUBLIC_CATALOG_SEED_UNAVAILABLE
  @UC-PLATFORM-CATALOG-BROWSE @browser @untested @SC-PLATFORM-UI-BROWSE-LOADED-DESKTOP
  Scenario: browse-loaded-desktop
    Given a clean anonymous disposable fixture with exactly the three approved public Catalog models moc, noma and cella
    And the public Catalog response is HTTP 200 JSON with distinct model identities, the expected total, shopper-safe fields and registered synthetic default references
    When the shopper opens the Catalog browse route at the specified viewport
    Then the result grid visibly contains each named public model and the displayed result count matches the public response

  # Pilot ID: browse-loaded-mobile
  # Lane: storefront; route: #/catalog; action: public-read; evidence scope: page
  # Figma node: 864:4562; native 390x2220; viewport 390x844; DPR 1
  # Manifest SRS: Catalog PUBLIC-001/008; Browse 12–24
  # Pinned SRS: docs/srs/catalog/srs_001_product.md §22 ListPublicProductModels; docs/srs/catalog/02-browse-list-ui-ux.md §§12–24
  # Fixture: compose-public-seed-differs-from-rich-design; disposition: UNTESTED
  # Existing conditional fixture dispositions: PUBLIC_CATALOG_SEED_UNAVAILABLE
  @UC-PLATFORM-CATALOG-BROWSE @browser @untested @SC-PLATFORM-UI-BROWSE-LOADED-MOBILE
  Scenario: browse-loaded-mobile
    Given a clean anonymous disposable fixture with exactly the three approved public Catalog models moc, noma and cella
    And the public Catalog response is HTTP 200 JSON with distinct model identities, the expected total, shopper-safe fields and registered synthetic default references
    When the shopper opens the Catalog browse route at the specified viewport
    Then the result grid visibly contains each named public model and the displayed result count matches the public response

  # Pilot ID: browse-filter-desktop
  # Lane: storefront; route: #/catalog; action: public-filter; evidence scope: page
  # Figma node: 924:112; native 1440x2360; viewport 1440x900; DPR 1
  # Manifest SRS: Catalog PUBLIC-008; Browse 18–23
  # Pinned SRS: docs/srs/catalog/srs_001_product.md §22 ListPublicProductModels; docs/srs/catalog/02-browse-list-ui-ux.md §§18–23
  # Fixture: compose-public-seed-differs-from-rich-design; disposition: UNTESTED
  # Existing conditional fixture dispositions: PUBLIC_CATALOG_SEED_UNAVAILABLE, WOOD_FILTER_VARIATION_NOT_IN_SEED
  @UC-PLATFORM-CATALOG-BROWSE-FILTER @browser @untested @SC-PLATFORM-UI-BROWSE-FILTER-DESKTOP
  Scenario: browse-filter-desktop
    Given the approved three-model synthetic Catalog browse grid and a public wood-material HTTP 200 JSON response with an items array, integer total and shopper-safe fields
    And the filtered total is nonzero and below the unfiltered total, matches its item count, and each filtered model identity belongs to the approved seed
    When the shopper selects the ordinary “Gỗ” choice in the “Chất liệu” group
    Then the visible count matches the filtered response and every included model is visible in the result grid
    And each excluded model is absent from that grid

  # Pilot ID: browse-filter-mobile
  # Lane: storefront; route: #/catalog; action: public-filter-dialog-keyboard; evidence scope: page
  # Figma node: 924:243; native 390x2220; viewport 390x844; DPR 1
  # Manifest SRS: Catalog Browse 18–23; keyboard open/close
  # Pinned SRS: docs/srs/catalog/02-browse-list-ui-ux.md §§18–23
  # Fixture: compose-public-seed-differs-from-rich-design; disposition: UNTESTED
  # Existing conditional fixture dispositions: PUBLIC_CATALOG_SEED_UNAVAILABLE
  @UC-PLATFORM-CATALOG-FILTER-DIALOG @browser @untested @SC-PLATFORM-UI-BROWSE-FILTER-MOBILE
  Scenario: browse-filter-mobile
    Given the approved three-model synthetic Catalog browse grid
    When the shopper opens the “Lọc sản phẩm” button at the specified mobile viewport
    Then the filter dialog is visible and contains keyboard focus
    And after the open-dialog evidence capture Escape closes the dialog and restores focus to its opener

  # Pilot ID: pdp-default-desktop
  # Lane: storefront; route: #/products/moc; action: public-read-resolve; evidence scope: page
  # Figma node: 864:4563; native 1440x1800; viewport 1440x900; DPR 1
  # Manifest SRS: Catalog PUBLIC-002/003/007; PDP 27–34
  # Pinned SRS: docs/srs/catalog/srs_001_product.md §22 GetPublicProductModel and ResolveVariant; docs/srs/catalog/03-product-detail-ui-ux.md §§27–34
  # Fixture: compose-public-seed-differs-from-rich-design; disposition: UNTESTED
  # Existing conditional fixture dispositions: PUBLIC_CATALOG_SEED_UNAVAILABLE, PUBLIC_PDP_SEED_UNAVAILABLE, SEED_RESOLVE_SHAPE_UNSUPPORTED
  @UC-PLATFORM-CATALOG-PDP-DEFAULT @browser @untested @SC-PLATFORM-UI-PDP-DEFAULT-DESKTOP
  Scenario: pdp-default-desktop
    Given the approved synthetic Catalog seed and public Mộc detail HTTP 200 JSON with model and variants shape, shopper-safe fields, exactly one current default variant and registered synthetic variant references
    And the default variant selection shape is supported by the approved fixture
    When the shopper opens the Mộc product detail route at the specified viewport
    Then the rendered product heading matches the public model name
    And the visible current regular price matches the positive safe integer price from the public response

  # Pilot ID: pdp-default-mobile
  # Lane: storefront; route: #/products/moc; action: public-read-resolve; evidence scope: page
  # Figma node: 864:4564; native 390x2600; viewport 390x844; DPR 1
  # Manifest SRS: Catalog PUBLIC-002/003/007; PDP 27–34
  # Pinned SRS: docs/srs/catalog/srs_001_product.md §22 GetPublicProductModel and ResolveVariant; docs/srs/catalog/03-product-detail-ui-ux.md §§27–34
  # Fixture: compose-public-seed-differs-from-rich-design; disposition: UNTESTED
  # Existing conditional fixture dispositions: PUBLIC_CATALOG_SEED_UNAVAILABLE, PUBLIC_PDP_SEED_UNAVAILABLE, SEED_RESOLVE_SHAPE_UNSUPPORTED
  @UC-PLATFORM-CATALOG-PDP-DEFAULT @browser @untested @SC-PLATFORM-UI-PDP-DEFAULT-MOBILE
  Scenario: pdp-default-mobile
    Given the approved synthetic Catalog seed and public Mộc detail HTTP 200 JSON with model and variants shape, shopper-safe fields, exactly one current default variant and registered synthetic variant references
    And the default variant selection shape is supported by the approved fixture
    When the shopper opens the Mộc product detail route at the specified viewport
    Then the rendered product heading matches the public model name
    And the visible current regular price matches the positive safe integer price from the public response

  # Pilot ID: pdp-no-reviews-desktop
  # Lane: storefront; route: #/products/moc; action: public-read-resolve; evidence scope: panel
  # Figma node: 1002:9844; native 720x480; viewport 720x900; DPR 1
  # Manifest SRS: ENG-PUB-REV-001/002; ENG-CAT-001/002
  # Pinned SRS: docs/srs/Engagement/02-grip-engagement-srs.md ENG-PUB-REV-001/002 and ENG-CAT-001/002; docs/srs/catalog/03-product-detail-ui-ux.md §44
  # Fixture: compose-public-seed-differs-from-rich-design; disposition: UNTESTED
  # Existing conditional fixture dispositions: PUBLIC_CATALOG_SEED_UNAVAILABLE, PUBLIC_PDP_SEED_UNAVAILABLE, SEED_RESOLVE_SHAPE_UNSUPPORTED, EMPTY_REVIEW_FIXTURE_UNAVAILABLE
  @UC-PLATFORM-CATALOG-PDP-NO-REVIEWS @browser @untested @SC-PLATFORM-UI-PDP-NO-REVIEWS-DESKTOP
  Scenario: pdp-no-reviews-desktop
    Given the approved synthetic Mộc PDP fixture with public reviews HTTP 200 JSON, review count zero, null average, empty review list and null next offset
    And the public Mộc detail preflight has the model and variants shape, shopper-safe fields and one supported current default variant with registered synthetic references
    When the shopper opens the Mộc product detail route at the specified viewport
    Then the reviews panel visibly states “Chưa có đánh giá được hiển thị.”
    And within that panel no zero-rating pattern is observed and the public full-reviews navigation link is visible

  # Pilot ID: pdp-no-reviews-mobile
  # Lane: storefront; route: #/products/moc; action: public-read-resolve; evidence scope: panel
  # Figma node: 1002:9845; native 390x600; viewport 390x844; DPR 1
  # Manifest SRS: ENG-PUB-REV-001/002; ENG-CAT-001/002
  # Pinned SRS: docs/srs/Engagement/02-grip-engagement-srs.md ENG-PUB-REV-001/002 and ENG-CAT-001/002; docs/srs/catalog/03-product-detail-ui-ux.md §44
  # Fixture: compose-public-seed-differs-from-rich-design; disposition: UNTESTED
  # Existing conditional fixture dispositions: PUBLIC_CATALOG_SEED_UNAVAILABLE, PUBLIC_PDP_SEED_UNAVAILABLE, SEED_RESOLVE_SHAPE_UNSUPPORTED, EMPTY_REVIEW_FIXTURE_UNAVAILABLE
  @UC-PLATFORM-CATALOG-PDP-NO-REVIEWS @browser @untested @SC-PLATFORM-UI-PDP-NO-REVIEWS-MOBILE
  Scenario: pdp-no-reviews-mobile
    Given the approved synthetic Mộc PDP fixture with public reviews HTTP 200 JSON, review count zero, null average, empty review list and null next offset
    And the public Mộc detail preflight has the model and variants shape, shopper-safe fields and one supported current default variant with registered synthetic references
    When the shopper opens the Mộc product detail route at the specified viewport
    Then the reviews panel visibly states “Chưa có đánh giá được hiển thị.”
    And within that panel no zero-rating pattern is observed and the public full-reviews navigation link is visible

  # Pilot ID: guest-sign-in-desktop
  # Lane: account; route: #/account/sign-in; action: guest-blank-form-keyboard; evidence scope: page
  # Figma node: 838:1442; native 1440x760; viewport 1440x900; DPR 1
  # Manifest SRS: ACC-PUB-001/002; account guest entry
  # Pinned SRS: docs/srs/Account/02-grip-account-srs.md ACC-PUB-001 (entry and credential mechanism only); ACC-PUB-002 mapped in manifest but not exercised
  # Fixture: anonymous-no-authentication; disposition: UNTESTED
  # Existing conditional fixture dispositions: PUBLIC_CATALOG_SEED_UNAVAILABLE
  @UC-PLATFORM-ACCOUNT-GUEST-FORM @browser @untested @SC-PLATFORM-UI-GUEST-SIGN-IN-DESKTOP
  Scenario: guest-sign-in-desktop
    Given an anonymous session with the shared public Catalog seed preflight satisfied
    When the shopper opens the default sign-in route at the specified viewport without submitting any credentials
    Then the sign-in heading and email and password inputs are visible
    And both inputs are initially empty and have native required flags
    And the password input is reachable by at most four Tab presses from the focused email input

  # Pilot ID: guest-sign-in-mobile
  # Lane: account; route: #/account/sign-in; action: guest-blank-form-keyboard; evidence scope: page
  # Figma node: 840:2057; native 390x760; viewport 390x844; DPR 1
  # Manifest SRS: ACC-PUB-001/002; account guest entry
  # Pinned SRS: docs/srs/Account/02-grip-account-srs.md ACC-PUB-001 (entry and credential mechanism only); ACC-PUB-002 mapped in manifest but not exercised
  # Fixture: anonymous-no-authentication; disposition: UNTESTED
  # Existing conditional fixture dispositions: PUBLIC_CATALOG_SEED_UNAVAILABLE
  @UC-PLATFORM-ACCOUNT-GUEST-FORM @browser @untested @SC-PLATFORM-UI-GUEST-SIGN-IN-MOBILE
  Scenario: guest-sign-in-mobile
    Given an anonymous session with the shared public Catalog seed preflight satisfied
    When the shopper opens the default sign-in route at the specified viewport without submitting any credentials
    Then the sign-in heading and email and password inputs are visible
    And both inputs are initially empty and have native required flags
    And the password input is reachable by at most four Tab presses from the focused email input

  # Pilot ID: owned-saved-hub-desktop
  # Lane: account; route: #/saved; action: explicit-fixture-blocked-no-access; evidence scope: page
  # Figma node: 1001:9456; native 1440x980; viewport 1440x900; DPR 1
  # Manifest SRS: ENG-SAV-001/002/006
  # Pinned SRS: docs/srs/Engagement/02-grip-engagement-srs.md ENG-SAV-001/002/006 (intended mapping, not exercised)
  # Fixture: owned-list-auth-fixture-not-provisioned; disposition: FIXTURE_BLOCKED (OWNED_LIST_FIXTURE_NOT_PROVISIONED)
  @UC-PLATFORM-ENGAGEMENT-OWNED-SAVED-HUB @browser @fixture-blocked @SC-PLATFORM-UI-OWNED-SAVED-HUB-DESKTOP
  Scenario: owned-saved-hub-desktop
    Given the authorized synthetic owned-list authentication fixture is not provisioned
    When this case is classified without opening the Saved route
    Then record OWNED_LIST_FIXTURE_NOT_PROVISIONED and do not attempt authentication, navigation or mutation
    And no product assertion or visual observation is recorded

  # Pilot ID: owned-saved-hub-mobile
  # Lane: account; route: #/saved; action: explicit-fixture-blocked-no-access; evidence scope: page
  # Figma node: 1001:9457; native 390x1120; viewport 390x844; DPR 1
  # Manifest SRS: ENG-SAV-001/002/006
  # Pinned SRS: docs/srs/Engagement/02-grip-engagement-srs.md ENG-SAV-001/002/006 (intended mapping, not exercised)
  # Fixture: owned-list-auth-fixture-not-provisioned; disposition: FIXTURE_BLOCKED (OWNED_LIST_FIXTURE_NOT_PROVISIONED)
  @UC-PLATFORM-ENGAGEMENT-OWNED-SAVED-HUB @browser @fixture-blocked @SC-PLATFORM-UI-OWNED-SAVED-HUB-MOBILE
  Scenario: owned-saved-hub-mobile
    Given the authorized synthetic owned-list authentication fixture is not provisioned
    When this case is classified without opening the Saved route
    Then record OWNED_LIST_FIXTURE_NOT_PROVISIONED and do not attempt authentication, navigation or mutation
    And no product assertion or visual observation is recorded

  # Pilot ID: public-ideas-loaded-desktop
  # Lane: content-admin; route: #/content; action: public-read; evidence scope: page
  # Figma node: 864:3790; native 1440x1140; viewport 1440x900; DPR 1
  # Manifest SRS: Content public discovery; visible public article link
  # Pinned SRS: docs/srs/Content/02-grip-content-srs.md CNT-DIS-001; docs/srs/Content/03-grip-content-ui-ux-research.md §§6–7
  # Fixture: public-content-seed-or-natural-empty; disposition: UNTESTED
  # Existing conditional fixture dispositions: PUBLIC_CATALOG_SEED_UNAVAILABLE, PUBLISHED_CONTENT_FIXTURE_EMPTY (current classifier recognizes filtered empty copy only; see README)
  @UC-PLATFORM-CONTENT-IDEAS-LOADED @browser @untested @SC-PLATFORM-UI-PUBLIC-IDEAS-LOADED-DESKTOP
  Scenario: public-ideas-loaded-desktop
    Given a clean anonymous fixture with shared public Catalog seed preflight satisfied
    And at least one eligible published article exists naturally in the public Ideas hub
    When the shopper opens the bare Ideas hub route at the specified viewport
    Then the “Ý tưởng & cảm hứng” heading and at least one visible public article link are present


  # Pilot ID: public-ideas-loaded-mobile
  # Lane: content-admin; route: #/content; action: public-read; evidence scope: page
  # Figma node: 864:3830; native 390x1540; viewport 390x844; DPR 1
  # Manifest SRS: Content public discovery; visible public article link
  # Pinned SRS: docs/srs/Content/02-grip-content-srs.md CNT-DIS-001; docs/srs/Content/03-grip-content-ui-ux-research.md §§6–7
  # Fixture: public-content-seed-or-natural-empty; disposition: UNTESTED
  # Existing conditional fixture dispositions: PUBLIC_CATALOG_SEED_UNAVAILABLE, PUBLISHED_CONTENT_FIXTURE_EMPTY (current classifier recognizes filtered empty copy only; see README)
  @UC-PLATFORM-CONTENT-IDEAS-LOADED @browser @untested @SC-PLATFORM-UI-PUBLIC-IDEAS-LOADED-MOBILE
  Scenario: public-ideas-loaded-mobile
    Given a clean anonymous fixture with shared public Catalog seed preflight satisfied
    And at least one eligible published article exists naturally in the public Ideas hub
    When the shopper opens the bare Ideas hub route at the specified viewport
    Then the “Ý tưởng & cảm hứng” heading and at least one visible public article link are present


  # Pilot ID: public-ideas-empty-desktop
  # Lane: content-admin; route: #/content; action: public-natural-empty-filter-keyboard-clear; evidence scope: panel
  # Figma node: 864:3853; native 720x520; viewport 1440x900; DPR 1
  # Manifest SRS: Content discovery empty result and clear
  # Pinned SRS: docs/srs/Content/02-grip-content-srs.md CNT-DIS-001/002; docs/srs/Content/03-grip-content-ui-ux-research.md §6
  # Fixture: public-content-seed-or-natural-empty; disposition: UNTESTED
  # Existing conditional fixture dispositions: PUBLIC_CATALOG_SEED_UNAVAILABLE, NATURAL_EMPTY_CONTENT_FIXTURE_UNAVAILABLE
  @UC-PLATFORM-CONTENT-IDEAS-EMPTY-FILTER @browser @untested @SC-PLATFORM-UI-PUBLIC-IDEAS-EMPTY-DESKTOP
  Scenario: public-ideas-empty-desktop
    Given a clean anonymous fixture with shared public Catalog seed preflight satisfied
    When the shopper opens the Ideas hub at the specified viewport and uses the existing “Phòng khách” filter if the filtered-empty state is not already visible
    Then the “Ý tưởng & cảm hứng” heading and natural filtered-empty “Chưa có nội dung phù hợp” state are visible
    And if the filter was used then after panel evidence capture the “Xóa bộ lọc” control is focused and Enter restores the Ideas hub heading


  # Pilot ID: public-ideas-empty-mobile
  # Lane: content-admin; route: #/content; action: public-natural-empty-filter-keyboard-clear; evidence scope: panel
  # Figma node: 864:3861; native 390x600; viewport 390x844; DPR 1
  # Manifest SRS: Content discovery empty result and clear
  # Pinned SRS: docs/srs/Content/02-grip-content-srs.md CNT-DIS-001/002; docs/srs/Content/03-grip-content-ui-ux-research.md §6
  # Fixture: public-content-seed-or-natural-empty; disposition: UNTESTED
  # Existing conditional fixture dispositions: PUBLIC_CATALOG_SEED_UNAVAILABLE, NATURAL_EMPTY_CONTENT_FIXTURE_UNAVAILABLE
  @UC-PLATFORM-CONTENT-IDEAS-EMPTY-FILTER @browser @untested @SC-PLATFORM-UI-PUBLIC-IDEAS-EMPTY-MOBILE
  Scenario: public-ideas-empty-mobile
    Given a clean anonymous fixture with shared public Catalog seed preflight satisfied
    When the shopper opens the Ideas hub at the specified viewport and uses the existing “Phòng khách” filter if the filtered-empty state is not already visible
    Then the “Ý tưởng & cảm hứng” heading and natural filtered-empty “Chưa có nội dung phù hợp” state are visible
    And if the filter was used then after panel evidence capture the “Xóa bộ lọc” control is focused and Enter restores the Ideas hub heading


  # Pilot ID: existing-admin-draft-desktop
  # Lane: content-admin; route: no-draft-route; action: explicit-fixture-blocked-no-access; evidence scope: page
  # Figma node: 864:6118; native 1440x2100; viewport 1440x900; DPR 1
  # Manifest SRS: Content Admin existing private article draft
  # Pinned SRS: docs/srs/Content/02-grip-content-srs.md CNT-ADM-EDT-002/004 and CNT-PUB-001 (intended mapping, not exercised)
  # Fixture: authorized-existing-admin-draft-not-provisioned; disposition: FIXTURE_BLOCKED (AUTHORIZED_EXISTING_ADMIN_DRAFT_NOT_PROVISIONED)
  @UC-PLATFORM-CONTENT-EXISTING-DRAFT @browser @fixture-blocked @SC-PLATFORM-UI-EXISTING-ADMIN-DRAFT-DESKTOP
  Scenario: existing-admin-draft-desktop
    Given no authorized existing private Admin draft fixture is provisioned
    When this case is classified without opening any draft route
    Then record AUTHORIZED_EXISTING_ADMIN_DRAFT_NOT_PROVISIONED and do not attempt authentication, navigation or mutation
    And no product assertion or visual observation is recorded

  # Pilot ID: existing-admin-draft-mobile
  # Lane: content-admin; route: no-draft-route; action: explicit-fixture-blocked-no-access; evidence scope: page
  # Figma node: 864:6119; native 390x2500; viewport 390x844; DPR 1
  # Manifest SRS: Content Admin existing private article draft
  # Pinned SRS: docs/srs/Content/02-grip-content-srs.md CNT-ADM-EDT-002/004 and CNT-PUB-001 (intended mapping, not exercised)
  # Fixture: authorized-existing-admin-draft-not-provisioned; disposition: FIXTURE_BLOCKED (AUTHORIZED_EXISTING_ADMIN_DRAFT_NOT_PROVISIONED)
  @UC-PLATFORM-CONTENT-EXISTING-DRAFT @browser @fixture-blocked @SC-PLATFORM-UI-EXISTING-ADMIN-DRAFT-MOBILE
  Scenario: existing-admin-draft-mobile
    Given no authorized existing private Admin draft fixture is provisioned
    When this case is classified without opening any draft route
    Then record AUTHORIZED_EXISTING_ADMIN_DRAFT_NOT_PROVISIONED and do not attempt authentication, navigation or mutation
    And no product assertion or visual observation is recorded

