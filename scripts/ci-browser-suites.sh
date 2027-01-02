#!/bin/bash
set -euo pipefail
source "$(dirname "$0")/ci-fixture.sh"
cd "$repo_root/frontend"
shopt -s globstar nullglob

# Each shard runs its own services. Reset mutable state between scenarios.
shard="${1:-0}"
shards="${2:-1}"
if (( shards < 1 || shard < 0 || shard >= shards )); then
    echo 'Expected a zero-based shard index and a positive shard count.' >&2
    exit 2
fi
suite_dir=$(mktemp -d)
live_pid= mock_pid= live_dev_pid= mock_dev_pid=
cleanup() {
    for pid in "$live_pid" "$mock_pid" "$live_dev_pid" "$mock_dev_pid"; do
        if [[ -n "$pid" ]]; then
            kill "$pid" 2>/dev/null || true
            wait "$pid" 2>/dev/null || true
        fi
    done
    rm -rf -- "$suite_dir"
}
trap cleanup EXIT

export NODE_PATH="$repo_root/qa/ui-pilot/node_modules${NODE_PATH:+:$NODE_PATH}"
: "${CHROMIUM:=$(node -p "require('playwright').chromium.executablePath()")}"
export CHROMIUM GRIP_CHROMIUM="$CHROMIUM" CHROMIUM_PATH="$CHROMIUM" BROWSER_PATH="$CHROMIUM"
export GRIP_API_PROXY_TARGET=http://127.0.0.1:18080
live=http://127.0.0.1:4173
mock=http://127.0.0.1:5173
live_dev=http://127.0.0.1:5197
mock_dev=http://127.0.0.1:5174

python3 "$repo_root/scripts/qa-proxy.py" "$repo_root/frontend/dist" 18080 4173 >"$suite_dir/live.log" 2>&1 &
live_pid=$!
python3 "$repo_root/scripts/qa-proxy.py" "$repo_root/frontend/dist/browser-mock" 18080 5173 >"$suite_dir/mock.log" 2>&1 &
mock_pid=$!
VITE_API_MODE=live VITE_API_BASE_URL=/api/v1 node node_modules/vite/bin/vite.js --strictPort --port 5197 >"$suite_dir/live-dev.log" 2>&1 &
live_dev_pid=$!
VITE_API_MODE=mock node node_modules/vite/bin/vite.js --strictPort --port 5174 >"$suite_dir/mock-dev.log" 2>&1 &
mock_dev_pid=$!
for url in "$live" "$mock" "$live_dev" "$mock_dev"; do
    if ! curl --retry 30 --retry-delay 1 --retry-connrefused -fsS "$url" >/dev/null; then
        cat "$suite_dir/"*.log >&2
        exit 1
    fi
done

browser_fixture() {
    fixture_reset && fixture_credentials || return 1
    export QA_CUSTOMER_EMAIL="$GRIP_TEST_EMAIL" QA_CUSTOMER_PASSWORD="$GRIP_TEST_PASSWORD"
    export QA_OTHER_EMAIL=other@example.test QA_STAFF_EMAIL=ci-admin@example.test QA_SUPPORT_EMAIL=ci-support@example.test
    QA_OTHER_PASSWORD=$(openssl rand -hex 20) &&
    QA_STAFF_PASSWORD=$(openssl rand -hex 20) &&
    QA_SUPPORT_PASSWORD=$(openssl rand -hex 20) || return 1
    export QA_OTHER_PASSWORD QA_STAFF_PASSWORD QA_SUPPORT_PASSWORD
    for secret in "$QA_OTHER_PASSWORD" "$QA_STAFF_PASSWORD" "$QA_SUPPORT_PASSWORD"; do
        echo "::add-mask::$secret"
    done
    fixture_provision "$GRIP_PROVISION_BIN" "$QA_CUSTOMER_PASSWORD" "$QA_CUSTOMER_EMAIL" &&
    fixture_provision "$GRIP_PROVISION_BIN" "$QA_OTHER_PASSWORD" "$QA_OTHER_EMAIL" &&
    fixture_start_api "$repo_root/backend/target/debug/grip-api" &&
    python3 "$repo_root/scripts/ci-browser-data.py" staff
}

# Retain only named, synthetic component evidence from successful scenarios.
# These files are deliberately separate from the functional PASS/FAIL gate.
retain_wave16_evidence() {
    local scenario=$1 fixture=$2 component= file dest file_dest
    local -a files=()
    case "$scenario" in
        tests/storefront-save-failure-native-browser.py)
            component=save-failure
            files=(
                1440-listing-save-failure-source.png 1440-listing-save-failure-actual.png
                390-listing-save-failure-source.png 390-listing-save-failure-actual.png
                1440-pdp-save-failure-source.png 1440-pdp-save-failure-actual.png
                390-pdp-save-failure-source.png 390-pdp-save-failure-actual.png
                storefront-save-failure-native-results.json
            ) ;;
        tests/release30_saved_create_empty_browser.py)
            component=saved-default-empty
            files=(
                default-empty-1440-source.png default-empty-1440-actual.png
                default-empty-390-source.png default-empty-390-actual.png
                default-empty-native-evidence.json
                saved-create-1440-source.png saved-create-1440-actual.png
                saved-create-390-source.png saved-create-390-actual.png
                saved-create-native-evidence.json
                named-empty-1440-source.png named-empty-1440-actual.png
                named-empty-390-source.png named-empty-390-actual.png
                named-empty-native-evidence.json
            ) ;;
        tests/commerce/checkout_stages_visual_browser.py)
            component=checkout-accepted-terms
            files=(
                1113-1239-source-accepted-terms.png 1113-1239-actual-accepted-terms.png 1113-1239-terms-native.json
                1113-1274-source-accepted-terms.png 1113-1274-actual-accepted-terms.png 1113-1274-terms-native.json
            ) ;;
        tests/storefront-qa-repair.cjs)
            component=pdp-out-of-stock
            files=(
                pdp-out-of-stock-390-source.png pdp-out-of-stock-390-actual.png
                pdp-out-of-stock-1440-source.png pdp-out-of-stock-1440-actual.png
                pdp-out-of-stock-native-evidence.json
            ) ;;
        tests/business-admin-visual-r17.cjs)
            component=business-saved-draft-actions
            files=(
                1106-795-source-draft-actions.png 1106-795-actual-draft-actions.png 1106-795-draft-native.json
                1106-815-source-draft-actions.png 1106-815-actual-draft-actions.png 1106-815-draft-native.json
            ) ;;
        tests/catalog-admin-visual-r17.cjs)
            component=catalog-archived-reference
            files=(
                catalog-archived-reference-390-source.png catalog-archived-reference-390-actual.png
                catalog-archived-reference-1440-source.png catalog-archived-reference-1440-actual.png
                catalog-archived-reference-native-evidence.json
            ) ;;
        tests/release17_contextual_save_browser.py)
            component=pdp-guest-save-auth
            files=(
                pdp-auth-1440-source.png pdp-auth-1440-actual.png
                pdp-auth-390-source.png pdp-auth-390-actual.png
                pdp-auth-native-evidence.json
                listing-auth-1440-source.png listing-auth-1440-actual.png
                listing-auth-390-source.png listing-auth-390-actual.png
                listing-auth-native-evidence.json
            ) ;;
        tests/storefront-filter-native-browser.py)
            component=catalog-selected-facet
            files=(
                catalog-facet-1440-source.png catalog-facet-1440-actual.png
                catalog-facet-390-source.png catalog-facet-390-actual.png
                catalog-facet-native-evidence.json
            ) ;;
        tests/business-context-native-browser.py)
            component=business-inactive-context
            files=(
                1079-20978-source-inactive-context.png 1079-20978-actual-inactive-context.png 1079-20978-inactive-native.json
                1109-1004-source-inactive-context.png 1109-1004-actual-inactive-context.png 1109-1004-inactive-native.json
            ) ;;
        tests/release26_named_delete_panel_browser.py)
            component=saved-named-delete
            files=(
                named-delete-1440-source.png named-delete-1440-actual.png
                named-delete-390-source.png named-delete-390-actual.png
                named-delete-native-evidence.json
            ) ;;
        tests/review-authoring-browser.py)
            component=rating-row
            files=(
                rating-row-1440-source.png rating-row-1440-actual.png
                rating-row-390-source.png rating-row-390-actual.png
                rating-row-native-evidence.json
            ) ;;
        tests/account-address-confirm-browser.py)
            component=address-delete-modal
            files=(
                838-1450-source-delete-modal.png 838-1450-actual-delete-modal.png 838-1450-delete-native.json
                840-2147-source-delete-modal.png 840-2147-actual-delete-modal.png 840-2147-delete-native.json
            ) ;;
        tests/saved-rename-browser.py)
            component=saved-rename
            files=(
                rename-1440-source.png rename-1440-panel.png
                rename-390-source.png rename-390-panel.png
                rename-browser-results.json
            ) ;;
        tests/commerce/live_browser_flow.py)
            component=return-ineligible
            files=(
                987-8613-source-warning-action.png 987-8613-actual-warning-action.png 987-8613-return-native.json
                987-8657-source-warning-action.png 987-8657-actual-warning-action.png 987-8657-return-native.json
                968-5287-source-selected-date.png 968-5287-actual-selected-date.png 968-5287-reschedule-native.json
                968-5288-source-selected-date.png 968-5288-actual-selected-date.png 968-5288-reschedule-native.json
                968-5281-source-delivered-hero.png 968-5281-actual-delivered-hero.png 968-5281-delivered-native.json
                968-5282-source-delivered-hero.png 968-5282-actual-delivered-hero.png 968-5282-delivered-native.json
                968-5285-source-cancel-actions.png 968-5285-actual-cancel-actions.png 968-5285-cancel-native.json
                968-5286-source-cancel-actions.png 968-5286-actual-cancel-actions.png 968-5286-cancel-native.json
            ) ;;
        tests/commerce/coupon_native_visual_browser.py)
            component=applied-coupon
            files=(
                1031-445-source-applied-coupon.png 1031-445-actual-applied-coupon.png 1031-445-coupon-native.json
                1031-516-source-applied-coupon.png 1031-516-actual-applied-coupon.png 1031-516-coupon-native.json
                1031-571-source-invalid-coupon.png 1031-571-actual-invalid-coupon.png 1031-571-invalid-native.json
                1031-642-source-invalid-coupon.png 1031-642-actual-invalid-coupon.png 1031-642-invalid-native.json
            ) ;;
        tests/commerce/order_tracking_visual_browser.py)
            component=tracking-safe-failure
            files=(
                967-5029-source-warning-action.png 967-5029-actual-warning-action.png 967-5029-tracking-native.json
                967-5030-source-warning-action.png 967-5030-actual-warning-action.png 967-5030-tracking-native.json
                967-5027-source-lookup-form.png 967-5027-actual-lookup-form.png 967-5027-lookup-native.json
                967-5028-source-lookup-form.png 967-5028-actual-lookup-form.png 967-5028-lookup-native.json
            ) ;;
        tests/storefront-pdp-residual-r19.cjs)
            component=pdp-add-pending
            files=(
                pdp-add-pending-1440-source.png pdp-add-pending-1440-actual.png
                pdp-add-pending-390-source.png pdp-add-pending-390-actual.png
                pdp-add-pending-native-evidence.json
            ) ;;
        tests/content-admin-lifecycle-browser.py)
            component=cms-schedule-conflict
            files=(
                cms-schedule-conflict-390-source.png cms-schedule-conflict-390-actual.png
                cms-schedule-conflict-720-source.png cms-schedule-conflict-720-actual.png
                cms-schedule-conflict-native-evidence.json
                cms-cancel-schedule-720-source.png cms-cancel-schedule-720-actual.png
                cms-cancel-schedule-native-evidence.json
                cms-draft-failure-720-source.png cms-draft-failure-720-actual.png
                cms-draft-failure-390-source.png cms-draft-failure-390-actual.png
                cms-draft-failure-native-evidence.json
                cms-draft-pending-720-source.png cms-draft-pending-720-actual.png
                cms-draft-pending-390-source.png cms-draft-pending-390-actual.png
                cms-draft-pending-native-evidence.json
            ) ;;
        tests/storefront-pdp-geometry-r27.cjs)
            component=pdp-quantity
            files=(
                pdp-quantity-1440-source.png pdp-quantity-1440-actual.png
                pdp-quantity-390-source.png pdp-quantity-390-actual.png
                pdp-quantity-native-evidence.json
            ) ;;
        tests/order-pagination-readonly-browser.py)
            component=orders-empty
            files=(
                967-5025-source-empty-orders.png 967-5025-actual-empty-orders.png 967-5025-empty-native.json
                967-5026-source-empty-orders.png 967-5026-actual-empty-orders.png 967-5026-empty-native.json
            ) ;;
        tests/content-admin-inventory-browser.py)
            component=cms-inventory
            files=(
                inventory-search-no-result-390.png inventory-search-no-result-720.png inventory-search-no-result-1440.png
                inventory-search-no-result-source-864-4368.svg inventory-search-no-result-evidence.json
                cms-type-chooser-720-source.png cms-type-chooser-720-actual.png
                cms-type-chooser-390-source.png cms-type-chooser-390-actual.png
                cms-type-chooser-native-evidence.json
                cms-empty-inventory-720-source.png cms-empty-inventory-720-actual.png
                cms-empty-inventory-native-evidence.json
                cms-archived-row-720-source.png cms-archived-row-720-actual.png
                cms-archived-row-390-source.png cms-archived-row-390-actual.png
                cms-archived-row-native-evidence.json
            ) ;;
        tests/storefront-live.cjs)
            component=pdp-add-error
            files=(
                pdp-add-error-1440-source.png pdp-add-error-1440-actual.png
                pdp-add-error-390-source.png pdp-add-error-390-actual.png
                pdp-add-error-native-evidence.json
                pdp-add-success-1440-source.png pdp-add-success-1440-actual.png
                pdp-add-success-390-source.png pdp-add-success-390-actual.png
                pdp-add-success-native-evidence.json
                catalog-direct-focus-1440-source.png catalog-direct-focus-1440-actual.png
                catalog-direct-focus-390-source.png catalog-direct-focus-390-actual.png
                catalog-direct-focus-native-evidence.json
                catalog-direct-pending-1440-source.png catalog-direct-pending-1440-actual.png
                catalog-direct-pending-390-source.png catalog-direct-pending-390-actual.png
                catalog-direct-pending-native-evidence.json
                catalog-direct-error-1440-source.png catalog-direct-error-1440-actual.png
                catalog-direct-error-390-source.png catalog-direct-error-390-actual.png
                catalog-direct-error-native-evidence.json
                catalog-direct-success-1440-source.png catalog-direct-success-1440-actual.png
                catalog-direct-success-390-source.png catalog-direct-success-390-actual.png
                catalog-direct-success-native-evidence.json
            ) ;;
        tests/content-admin-editor-browser.py)
            component=cms-version-state
            files=(
                cms-version-synced-720-source.png cms-version-synced-720-actual.png
                cms-version-dirty-720-source.png cms-version-dirty-720-actual.png
                cms-version-native-evidence.json
                cms-degraded-product-1440-source.png cms-degraded-product-1440-actual.png
                cms-degraded-product-390-source.png cms-degraded-product-390-actual.png
                cms-degraded-product-native-evidence.json
                cms-article-commerce-guidance-1440-source.png cms-article-commerce-guidance-1440-actual.png
                cms-article-commerce-guidance-390-source.png cms-article-commerce-guidance-390-actual.png
                cms-article-commerce-guidance-native-evidence.json
                cms-private-preview-notice-1440-source.png cms-private-preview-notice-1440-actual.png
                cms-private-preview-notice-390-source.png cms-private-preview-notice-390-actual.png
                cms-private-preview-notice-native-evidence.json
            ) ;;
        tests/release22_review_submission_browser.py)
            component=reviews-pending-empty
            files=(
                reviews-pending-empty-720-source.png reviews-pending-empty-720-actual.png
                reviews-pending-empty-390-source.png reviews-pending-empty-390-actual.png
                reviews-pending-empty-native-evidence.json
            ) ;;
        tests/commerce/order_refresh_browser.py)
            component=reschedule-stale-warning
            files=(
                968-5291-source-stale-warning.png 968-5291-actual-stale-warning.png 968-5291-stale-native.json
                968-5292-source-stale-warning.png 968-5292-actual-stale-warning.png 968-5292-stale-native.json
            ) ;;
        tests/release30_saved_share_panel_browser.py)
            component=saved-private-share
            files=(
                saved-private-share-1440-source.png saved-private-share-1440-actual.png
                saved-private-share-390-source.png saved-private-share-390-actual.png
                saved-private-share-native-evidence.json
            ) ;;
        tests/commerce/direct_pack_drift_browser.py)
            component=historical-order-total
            if [[ "${GRIP_TEST_WIDTH:-390}" == "1440" ]]; then
                files=(968-5275-source-historical-total.png 968-5275-actual-historical-total.png 968-5275-total-native.json)
            else
                files=(968-5276-source-historical-total.png 968-5276-actual-historical-total.png 968-5276-total-native.json)
            fi ;;
        tests/release25_content_empty_chooser_browser.py)
            component=ideas-filtered-empty
            files=(
                ideas-filtered-empty-720-source.png ideas-filtered-empty-720-actual.png
                ideas-filtered-empty-390-source.png ideas-filtered-empty-390-actual.png
                ideas-filtered-empty-native-evidence.json
            ) ;;
        tests/account-member-confirm-browser.py)
            component=member-role-options
            files=(
                1080-21184-source-role-options.png 1080-21184-actual-role-options.png 1080-21184-role-native.json
                1080-21183-source-role-options.png 1080-21183-actual-role-options.png 1080-21183-role-native.json
            ) ;;
        tests/commerce/buyer_invalid_visual_browser.py)
            component=buyer-phone-error
            files=(
                878-7784-source-phone-error.png 878-7784-actual-phone-error.png 878-7784-buyer-phone-native.json
                878-7832-source-phone-error.png 878-7832-actual-phone-error.png 878-7832-buyer-phone-native.json
            ) ;;
        tests/account-guidance-browser.py)
            component=empty-delivery
            files=(
                838-1447-source-empty-delivery.png 838-1447-actual-empty-delivery.png 838-1447-delivery-native.json
                845-2541-source-empty-delivery.png 845-2541-actual-empty-delivery.png 845-2541-delivery-native.json
                838-1448-source-save-address.png 838-1448-actual-save-address.png 838-1448-address-add-native.json
                840-2111-source-save-address.png 840-2111-actual-save-address.png 840-2111-address-add-native.json
            ) ;;
        tests/storefront-browse-r30.cjs)
            component=catalog-requires-options
            files=(
                catalog-requires-options-1440-source.png catalog-requires-options-1440-actual.png
                catalog-requires-options-390-source.png catalog-requires-options-390-actual.png
                catalog-requires-options-native-evidence.json
            ) ;;
        tests/order-pagination-positive-browser.py)
            component=security-logout-panel
            files=(
                838-1453-source-logout-panel.png 838-1453-actual-logout-panel.png 838-1453-logout-native.json
                840-2195-source-logout-panel.png 840-2195-actual-logout-panel.png 840-2195-logout-native.json
            ) ;;
        tests/content-discovery-layout-browser.py)
            component=cms-continuation
            files=(
                cms-continuation-1440-source.png cms-continuation-1440-actual.png
                cms-continuation-390-source.png cms-continuation-390-actual.png
                cms-continuation-native-evidence.json
            ) ;;
        *) return 0 ;;
    esac
    # Local functional runs do not need an Actions artifact destination.
    [[ -n "${RUNNER_TEMP:-}" ]] || return 0
    dest="$RUNNER_TEMP/wave16-evidence/$component"
    if ! mkdir -p -- "$dest"; then
        echo "::warning::Wave16 visual evidence gap ($scenario): cannot create artifact directory"
        return 0
    fi
    local copied=0
    for file in "${files[@]}"; do
        file_dest="$dest"
        # Keep the existing return evidence in its original folder; only exact
        # same-scenario selected-date files use the new bounded component folder.
        case "$scenario:$file" in
            tests/commerce/live_browser_flow.py:968-5287-source-selected-date.png|tests/commerce/live_browser_flow.py:968-5287-actual-selected-date.png|tests/commerce/live_browser_flow.py:968-5287-reschedule-native.json|tests/commerce/live_browser_flow.py:968-5288-source-selected-date.png|tests/commerce/live_browser_flow.py:968-5288-actual-selected-date.png|tests/commerce/live_browser_flow.py:968-5288-reschedule-native.json)
                file_dest="$RUNNER_TEMP/wave16-evidence/reschedule-selected-date"
                if ! mkdir -p -- "$file_dest"; then
                    echo "::warning::Wave16 visual evidence gap ($scenario): cannot create artifact directory for $file"
                    continue
                fi ;;
            tests/content-admin-inventory-browser.py:cms-type-chooser-720-source.png|tests/content-admin-inventory-browser.py:cms-type-chooser-720-actual.png|tests/content-admin-inventory-browser.py:cms-type-chooser-390-source.png|tests/content-admin-inventory-browser.py:cms-type-chooser-390-actual.png|tests/content-admin-inventory-browser.py:cms-type-chooser-native-evidence.json)
                file_dest="$RUNNER_TEMP/wave16-evidence/cms-type-chooser"
                if ! mkdir -p -- "$file_dest"; then
                    echo "::warning::Wave16 visual evidence gap ($scenario): cannot create artifact directory for $file"
                    continue
                fi ;;
            tests/release17_contextual_save_browser.py:listing-auth-1440-source.png|tests/release17_contextual_save_browser.py:listing-auth-1440-actual.png|tests/release17_contextual_save_browser.py:listing-auth-390-source.png|tests/release17_contextual_save_browser.py:listing-auth-390-actual.png|tests/release17_contextual_save_browser.py:listing-auth-native-evidence.json)
                file_dest="$RUNNER_TEMP/wave16-evidence/listing-save-auth"
                if ! mkdir -p -- "$file_dest"; then
                    echo "::warning::Wave16 visual evidence gap ($scenario): cannot create artifact directory for $file"
                    continue
                fi ;;
            tests/commerce/live_browser_flow.py:968-5281-source-delivered-hero.png|tests/commerce/live_browser_flow.py:968-5281-actual-delivered-hero.png|tests/commerce/live_browser_flow.py:968-5281-delivered-native.json|tests/commerce/live_browser_flow.py:968-5282-source-delivered-hero.png|tests/commerce/live_browser_flow.py:968-5282-actual-delivered-hero.png|tests/commerce/live_browser_flow.py:968-5282-delivered-native.json)
                file_dest="$RUNNER_TEMP/wave16-evidence/delivered-order-hero"
                if ! mkdir -p -- "$file_dest"; then
                    echo "::warning::Wave16 visual evidence gap ($scenario): cannot create artifact directory for $file"
                    continue
                fi ;;
            tests/content-admin-lifecycle-browser.py:cms-cancel-schedule-720-source.png|tests/content-admin-lifecycle-browser.py:cms-cancel-schedule-720-actual.png|tests/content-admin-lifecycle-browser.py:cms-cancel-schedule-native-evidence.json)
                file_dest="$RUNNER_TEMP/wave16-evidence/cms-cancel-schedule"
                if ! mkdir -p -- "$file_dest"; then
                    echo "::warning::Wave16 visual evidence gap ($scenario): cannot create artifact directory for $file"
                    continue
                fi ;;
            tests/content-admin-lifecycle-browser.py:cms-draft-failure-720-source.png|tests/content-admin-lifecycle-browser.py:cms-draft-failure-720-actual.png|tests/content-admin-lifecycle-browser.py:cms-draft-failure-390-source.png|tests/content-admin-lifecycle-browser.py:cms-draft-failure-390-actual.png|tests/content-admin-lifecycle-browser.py:cms-draft-failure-native-evidence.json)
                file_dest="$RUNNER_TEMP/wave16-evidence/cms-draft-failure"
                if ! mkdir -p -- "$file_dest"; then
                    echo "::warning::Wave16 visual evidence gap ($scenario): cannot create artifact directory for $file"
                    continue
                fi ;;
            tests/content-admin-lifecycle-browser.py:cms-draft-pending-720-source.png|tests/content-admin-lifecycle-browser.py:cms-draft-pending-720-actual.png|tests/content-admin-lifecycle-browser.py:cms-draft-pending-390-source.png|tests/content-admin-lifecycle-browser.py:cms-draft-pending-390-actual.png|tests/content-admin-lifecycle-browser.py:cms-draft-pending-native-evidence.json)
                file_dest="$RUNNER_TEMP/wave16-evidence/cms-draft-pending"
                if ! mkdir -p -- "$file_dest"; then
                    echo "::warning::Wave16 visual evidence gap ($scenario): cannot create artifact directory for $file"
                    continue
                fi ;;
            tests/account-guidance-browser.py:838-1448-source-save-address.png|tests/account-guidance-browser.py:838-1448-actual-save-address.png|tests/account-guidance-browser.py:838-1448-address-add-native.json|tests/account-guidance-browser.py:840-2111-source-save-address.png|tests/account-guidance-browser.py:840-2111-actual-save-address.png|tests/account-guidance-browser.py:840-2111-address-add-native.json)
                file_dest="$RUNNER_TEMP/wave16-evidence/address-add-save"
                if ! mkdir -p -- "$file_dest"; then
                    echo "::warning::Wave16 visual evidence gap ($scenario): cannot create artifact directory for $file"
                    continue
                fi ;;
            tests/content-admin-inventory-browser.py:cms-empty-inventory-720-source.png|tests/content-admin-inventory-browser.py:cms-empty-inventory-720-actual.png|tests/content-admin-inventory-browser.py:cms-empty-inventory-native-evidence.json)
                file_dest="$RUNNER_TEMP/wave16-evidence/cms-empty-inventory"
                if ! mkdir -p -- "$file_dest"; then
                    echo "::warning::Wave16 visual evidence gap ($scenario): cannot create artifact directory for $file"
                    continue
                fi ;;
            tests/commerce/live_browser_flow.py:968-5285-source-cancel-actions.png|tests/commerce/live_browser_flow.py:968-5285-actual-cancel-actions.png|tests/commerce/live_browser_flow.py:968-5285-cancel-native.json|tests/commerce/live_browser_flow.py:968-5286-source-cancel-actions.png|tests/commerce/live_browser_flow.py:968-5286-actual-cancel-actions.png|tests/commerce/live_browser_flow.py:968-5286-cancel-native.json)
                file_dest="$RUNNER_TEMP/wave16-evidence/order-cancel-actions"
                if ! mkdir -p -- "$file_dest"; then
                    echo "::warning::Wave16 visual evidence gap ($scenario): cannot create artifact directory for $file"
                    continue
                fi ;;
            tests/content-admin-inventory-browser.py:cms-archived-row-720-source.png|tests/content-admin-inventory-browser.py:cms-archived-row-720-actual.png|tests/content-admin-inventory-browser.py:cms-archived-row-390-source.png|tests/content-admin-inventory-browser.py:cms-archived-row-390-actual.png|tests/content-admin-inventory-browser.py:cms-archived-row-native-evidence.json)
                file_dest="$RUNNER_TEMP/wave16-evidence/cms-archived-row"
                if ! mkdir -p -- "$file_dest"; then
                    echo "::warning::Wave16 visual evidence gap ($scenario): cannot create artifact directory for $file"
                    continue
                fi ;;
            tests/storefront-live.cjs:pdp-add-success-1440-source.png|tests/storefront-live.cjs:pdp-add-success-1440-actual.png|tests/storefront-live.cjs:pdp-add-success-390-source.png|tests/storefront-live.cjs:pdp-add-success-390-actual.png|tests/storefront-live.cjs:pdp-add-success-native-evidence.json)
                file_dest="$RUNNER_TEMP/wave16-evidence/pdp-add-success"
                if ! mkdir -p -- "$file_dest"; then
                    echo "::warning::Wave16 visual evidence gap ($scenario): cannot create artifact directory for $file"
                    continue
                fi ;;
            tests/commerce/coupon_native_visual_browser.py:1031-571-source-invalid-coupon.png|tests/commerce/coupon_native_visual_browser.py:1031-571-actual-invalid-coupon.png|tests/commerce/coupon_native_visual_browser.py:1031-571-invalid-native.json|tests/commerce/coupon_native_visual_browser.py:1031-642-source-invalid-coupon.png|tests/commerce/coupon_native_visual_browser.py:1031-642-actual-invalid-coupon.png|tests/commerce/coupon_native_visual_browser.py:1031-642-invalid-native.json)
                file_dest="$RUNNER_TEMP/wave16-evidence/invalid-coupon-warning"
                if ! mkdir -p -- "$file_dest"; then
                    echo "::warning::Wave16 visual evidence gap ($scenario): cannot create artifact directory for $file"
                    continue
                fi ;;
            tests/content-admin-editor-browser.py:cms-degraded-product-1440-source.png|tests/content-admin-editor-browser.py:cms-degraded-product-1440-actual.png|tests/content-admin-editor-browser.py:cms-degraded-product-390-source.png|tests/content-admin-editor-browser.py:cms-degraded-product-390-actual.png|tests/content-admin-editor-browser.py:cms-degraded-product-native-evidence.json)
                file_dest="$RUNNER_TEMP/wave16-evidence/cms-degraded-product"
                if ! mkdir -p -- "$file_dest"; then
                    echo "::warning::Wave16 visual evidence gap ($scenario): cannot create artifact directory for $file"
                    continue
                fi ;;
            tests/storefront-live.cjs:catalog-direct-focus-1440-source.png|tests/storefront-live.cjs:catalog-direct-focus-1440-actual.png|tests/storefront-live.cjs:catalog-direct-focus-390-source.png|tests/storefront-live.cjs:catalog-direct-focus-390-actual.png|tests/storefront-live.cjs:catalog-direct-focus-native-evidence.json)
                file_dest="$RUNNER_TEMP/wave16-evidence/catalog-direct-focus"
                if ! mkdir -p -- "$file_dest"; then
                    echo "::warning::Wave16 visual evidence gap ($scenario): cannot create artifact directory for $file"
                    continue
                fi ;;
            tests/content-admin-editor-browser.py:cms-article-commerce-guidance-1440-source.png|tests/content-admin-editor-browser.py:cms-article-commerce-guidance-1440-actual.png|tests/content-admin-editor-browser.py:cms-article-commerce-guidance-390-source.png|tests/content-admin-editor-browser.py:cms-article-commerce-guidance-390-actual.png|tests/content-admin-editor-browser.py:cms-article-commerce-guidance-native-evidence.json)
                file_dest="$RUNNER_TEMP/wave16-evidence/cms-article-commerce-guidance"
                if ! mkdir -p -- "$file_dest"; then
                    echo "::warning::Wave16 visual evidence gap ($scenario): cannot create artifact directory for $file"
                    continue
                fi ;;
            tests/content-admin-editor-browser.py:cms-private-preview-notice-1440-source.png|tests/content-admin-editor-browser.py:cms-private-preview-notice-1440-actual.png|tests/content-admin-editor-browser.py:cms-private-preview-notice-390-source.png|tests/content-admin-editor-browser.py:cms-private-preview-notice-390-actual.png|tests/content-admin-editor-browser.py:cms-private-preview-notice-native-evidence.json)
                file_dest="$RUNNER_TEMP/wave16-evidence/cms-private-preview-notice"
                if ! mkdir -p -- "$file_dest"; then
                    echo "::warning::Wave16 visual evidence gap ($scenario): cannot create artifact directory for $file"
                    continue
                fi ;;
            tests/storefront-live.cjs:catalog-direct-pending-1440-source.png|tests/storefront-live.cjs:catalog-direct-pending-1440-actual.png|tests/storefront-live.cjs:catalog-direct-pending-390-source.png|tests/storefront-live.cjs:catalog-direct-pending-390-actual.png|tests/storefront-live.cjs:catalog-direct-pending-native-evidence.json)
                file_dest="$RUNNER_TEMP/wave16-evidence/catalog-direct-pending"
                if ! mkdir -p -- "$file_dest"; then
                    echo "::warning::Wave16 visual evidence gap ($scenario): cannot create artifact directory for $file"
                    continue
                fi ;;
            tests/storefront-live.cjs:catalog-direct-error-1440-source.png|tests/storefront-live.cjs:catalog-direct-error-1440-actual.png|tests/storefront-live.cjs:catalog-direct-error-390-source.png|tests/storefront-live.cjs:catalog-direct-error-390-actual.png|tests/storefront-live.cjs:catalog-direct-error-native-evidence.json)
                file_dest="$RUNNER_TEMP/wave16-evidence/catalog-direct-error"
                if ! mkdir -p -- "$file_dest"; then
                    echo "::warning::Wave16 visual evidence gap ($scenario): cannot create artifact directory for $file"
                    continue
                fi ;;
            tests/storefront-live.cjs:catalog-direct-success-1440-source.png|tests/storefront-live.cjs:catalog-direct-success-1440-actual.png|tests/storefront-live.cjs:catalog-direct-success-390-source.png|tests/storefront-live.cjs:catalog-direct-success-390-actual.png|tests/storefront-live.cjs:catalog-direct-success-native-evidence.json)
                file_dest="$RUNNER_TEMP/wave16-evidence/catalog-direct-success"
                if ! mkdir -p -- "$file_dest"; then
                    echo "::warning::Wave16 visual evidence gap ($scenario): cannot create artifact directory for $file"
                    continue
                fi ;;
        esac
        # Never copy logs, fixture bundles, or links to other files.
        if [[ -f "$fixture/$file" && ! -L "$fixture/$file" && -s "$fixture/$file" ]] &&
           cp -- "$fixture/$file" "$file_dest/$file"; then
            copied=$((copied + 1))
        else
            echo "::warning::Wave16 visual evidence gap ($scenario): missing or unreadable $file"
        fi
    done
    echo "Wave16 visual evidence retained ($scenario): $copied/${#files[@]} files (not a visual acceptance verdict)"
    return 0
}

run_scenario() (
    trap fixture_stop_api EXIT
    local scenario=$1 web=$live
    local -a args=()
    fixture_dir=$(mktemp -d "$suite_dir/case-XXXXXX")
    export GRIP_SANDBOX_TENDER=false
    case "$scenario" in
        tests/admin-browser.cjs|tests/storefront-browser.cjs|tests/smoke-content.py|tests/accountbiz-ui.py:mock)
            web=$mock ;;
        tests/commerce/browser_flow.py)
            web=$mock_dev ;;
        tests/commerce/live_browser_flow.py|tests/commerce/repair5_browser.py)
            web=$live_dev ;;
        tests/commerce/sandbox_tender_browser.py)
            web=$live_dev
            export GRIP_SANDBOX_TENDER=true ;;
    esac
    export PUBLIC_ORIGIN="$web"
    export GRIP_TEST_WEB="$web" GRIP_BASE_URL="$web" GRIP_URL="$web/" QA_WEB_URL="$web" QA_API_URL="$web/api/v1"
    export BUYER_EVIDENCE="$fixture_dir" TRACK_EVIDENCE="$fixture_dir" GRIP_SCREENSHOTS="$fixture_dir"
    if [[ "$web" == "$live" || "$web" == "$live_dev" ]]; then
        browser_fixture || exit 1
    fi

    case "$scenario" in
        tests/commerce/live_browser_flow.py)
            export RETURN_NATIVE_CAPTURE_DIR="$fixture_dir" ;;
        tests/content-admin-inventory-browser.py)
            export GRIP_CONTENT_EVIDENCE_DIR="$fixture_dir" ;;
        tests/storefront-live.cjs)
            python3 "$repo_root/backend/tests/catalog_browser_seed.py" || exit 1 ;;
        tests/storefront-typed.cjs)
            python3 "$repo_root/backend/tests/catalog_dimensions_acceptance.py" || exit 1 ;;
        tests/commerce/staff_order_contact_browser.py)
            export QA_FIXTURE_PROFILE=split
            QA_FIXTURE_JSON=$(python3 "$repo_root/scripts/ci-browser-data.py" order) || exit 1
            export QA_FIXTURE_JSON ;;
        tests/account-order-status-browser.py|tests/commerce/personal_receipt_visual_browser.py)
            args+=(--place-fake-cod) ;;
        tests/commerce/coupon_native_visual_browser.py|tests/commerce/order_tracking_visual_browser.py)
            args+=(--candidate) ;;
        tests/smoke-content.py)
            args+=(--base "$web" --out "$fixture_dir") ;;
        tests/accountbiz-ui.py)
            args+=(--live) ;;
        tests/accountbiz-ui.py:mock)
            scenario=tests/accountbiz-ui.py ;;
        tests/release17_saved_hub_browser.py:mobile)
            scenario=tests/release17_saved_hub_browser.py
            args+=(--width 390) ;;
        tests/commerce/handoff_pack_review_browser.py:desktop|tests/commerce/direct_pack_drift_browser.py:desktop)
            scenario=${scenario%:desktop}
            export GRIP_TEST_WIDTH=1440 ;;
        playwright)
            python3 "$repo_root/scripts/ci-browser-data.py" editorial || exit 1
            cd "$repo_root/qa/ui-pilot" || exit 1
            export PILOT_CANDIDATE_SHA="$(git rev-parse HEAD)"
            export PILOT_CANDIDATE_TREE="$(git rev-parse 'HEAD^{tree}')"
            export PILOT_REF_TREE="$(git rev-parse HEAD:figma)"
            GRIP_BROWSER_FIXTURES=ready npm test
            exit $? ;;
    esac

    cd "$fixture_dir" || exit 1
    local scenario_status=0
    case "$scenario" in
        *.cjs) timeout --kill-after=10s 180s node "$repo_root/frontend/$scenario" "${args[@]}" ;;
        *.py) timeout --kill-after=10s 180s python3 "$repo_root/frontend/$scenario" "${args[@]}" ;;
        *.sh) timeout --kill-after=10s 180s bash "$repo_root/frontend/$scenario" "${args[@]}" ;;
    esac || scenario_status=$?
    if (( scenario_status == 0 )); then
        retain_wave16_evidence "$scenario" "$fixture_dir"
    fi
    exit "$scenario_status"
)

scenarios=()
for scenario in tests/**/*.py tests/**/*.cjs tests/**/*.sh; do
    # This module is imported by suites in both the browser and HTTP lanes.
    [[ "$scenario" == tests/qa5_pack_fixture.py || "$scenario" == */__init__.py ]] || scenarios+=("$scenario")
done
scenarios+=(
    tests/accountbiz-ui.py:mock
    tests/release17_saved_hub_browser.py:mobile
    tests/commerce/handoff_pack_review_browser.py:desktop
    tests/commerce/direct_pack_drift_browser.py:desktop
    playwright
)

failed=0
for index in "${!scenarios[@]}"; do
    if (( index % shards != shard )); then continue; fi
    scenario=${scenarios[$index]}
    echo "::group::$scenario"
    if run_scenario "$scenario"; then
        echo "PASS $scenario"
    else
        echo "::error::Browser scenario failed: $scenario"
        failed=1
    fi
    echo '::endgroup::'
done
exit "$failed"
