<script lang="ts">
  import { get } from 'svelte/store';
  import { tick } from 'svelte';
  import { MediaQuery } from 'svelte/reactivity';
  import {pendingAdds,hasPendingAdds,retryAdd,dismissAdd} from '../storefront/pending-add';
  import {saveCartLineForLater,cartSaveNotice} from '../accountbiz/cart-save';
  import {viewer} from '../accountbiz/session';
  import {createPlacementReceiptHandoff} from './placement-receipt-handoff';
  import type {CartLine} from './domain';
  import { cartLines,cartSubtotal,updateQuantity,removeLine,placeMockOrder,consumeCart,orders,replaceCart } from './cart';
  import { draft,resetCheckoutDraft,navigate,toView,checkoutComplete,errText } from './order-view';
  import { money } from './domain';
  import {ServiceError,isOrderEmailValid,type OrderService,type ApiOrder,type TenderMethod} from './api';
  import Delivery from './Delivery.svelte';
  import {buyerFieldErrors} from './buyer-validation';
  import {SAVED_ADDRESS_DECISION_REQUIRED} from './saved-address-choice';
  import {buyerContinuationFingerprint,createQuoteContinuationScope,matchesBuyerContinuation} from './quote-continuation';
  import {currentAssemblyConsent,assemblyQuoteMatches} from './assembly-consent';
  import {packName,packQuantityLabel,configurationWithoutPack,quotePurchaseLine,purchasePacksMatchQuote,cartUnitsLabel,describePack,packCompositionLabel,refreshPackSelections} from './purchase-labels';
  import {handoffRevalidationAccepted,handoffReviewCanPlace,handoffReturnPath} from './handoff-review';
  import {handoffUnitPriceChanges} from './handoff-price-review';
  import {fulfillment,purchaseContext,couponCode,promoSnapshot,acceptedQuote,clearCheckout,tender,tenderAttempt,deliveryOptionsRevision,deliveryPreview,handoffAcknowledgedQuote,type Accepted} from './checkout-state';
  import {demoPricing,couponErrors} from './est';
  import {bindCartPreviewPricing} from '../storefront/cart-preview-pricing';
  import {bindAcceptedCheckoutPricing} from './checkout-pricing-binding';
  import {checkoutLineDisplayText} from './checkout-line-display';
  import {checkoutShippingDiscountPresentation} from './checkout-shipping-discount';
  import Button from '../../lib/foundation/Button.svelte';
  import Input from '../../lib/foundation/Input.svelte';
  let {path,api}:{path:string;api:OrderService|null}=$props();
  let savingLine=$state('');let cartSaveVisit:AbortController|null=null;
  // This signal only invalidates the UI visit; it never cancels a sent Save.
  $effect(()=>{void path;return()=>cartSaveVisit?.abort()});
  async function saveLater(line:CartLine){if(savingLine)return;const visit=new AbortController();cartSaveVisit=visit;savingLine=line.key;try{await saveCartLineForLater(line,visit.signal,path)}catch{}finally{if(cartSaveVisit===visit)cartSaveVisit=null;savingLine=''}}
  let packRecovery=$state<{quote:Accepted;key:string}|null>(null);
  const packChanges=$derived($cartLines.map(line=>({line,current:quotePurchaseLine(line,packRecovery?.quote.snapshot.lines??[])})));
  let busy=$state(false),message=$state(''),couponOpen=$state(false),coupon=$state(''),couponMessage=$state('');
  const quoteContinuationScope=createQuoteContinuationScope();
  let cartIssues=$state<Record<string,string>>({}),eligibilityBusy=$state(false),checkingLine=$state('');
  const eligibilityMessage:Record<string,string>={unavailable:'Sản phẩm hiện không còn khả dụng.',out_of_stock:'Sản phẩm đang hết hàng.',insufficient_quantity:'Số lượng vượt khả năng cung ứng.',quantity_limit:'Số lượng vượt giới hạn mua.'};
  const unresolvedAdds=$derived($pendingAdds.length>0);
  const blockCart=$derived(!!Object.keys(cartIssues).length||eligibilityBusy||unresolvedAdds);
  function ensureResolvedAdds(){if(!get(pendingAdds).length)return true;message='Vui lòng hoàn tất hoặc bỏ yêu cầu thêm sản phẩm trước khi tiếp tục đặt hàng.';return false;}
  let paymentMethods=$state<{id:TenderMethod;label:string}[]>([{id:'cod',label:'Thanh toán khi nhận hàng'}]),methodError=$state(''),methodBusy=$state(false),outcome=$state<'approve'|'decline'>('approve');
  $effect(()=>{if(step!==2||!api)return;let live=true;methodBusy=true;methodError='';api.paymentMethods().then(v=>{if(live){paymentMethods=v.methods;if(!v.methods.some(m=>m.id===$tender))tender.set('cod');}}).catch(e=>{if(live){methodError=errText(e);paymentMethods=[{id:'cod',label:'Thanh toán khi nhận hàng'}];tender.set('cod')}}).finally(()=>{if(live)methodBusy=false});return()=>{live=false}});
  let promoBusy=$state(false),promoRevision=$state(0),promoReadError=$state('');
  const pricingReadMessage='Chưa xác nhận được giá theo từng dòng sản phẩm. Vui lòng kiểm tra lại.';
  const pricingStatusText=$derived(promoBusy?'Đang xác nhận…':'Chưa xác nhận');
  let receipt=$state<ApiOrder|null>(null), receiptBusy=$state(false),receiptError=$state('');
  const placementReceiptHandoff=createPlacementReceiptHandoff<ApiOrder>();
  // A completed purchase owns this history. Do not infer receipt business or
  // quotation from current membership, cart state, or a newly fetched quote.
  const receiptBusiness=$derived(receipt?.checkout_snapshot?.business?.business_name?.trim()||'');
  const receiptQuotation=$derived(receipt?.checkout_snapshot?.handoff?.quotation_ref?.trim()||'');
  const businessReceipt=$derived(!!receipt&&(!!receiptBusiness||!!receiptQuotation));
  const personalReceipt=$derived(!!receipt&&!!api&&!businessReceipt);
  const receiptCoupon=$derived(receipt?.checkout_snapshot?.commercial?.coupon?.code||'');
  const receiptCouponDiscount=$derived((receipt?.checkout_snapshot?.commercial?.coupon_discount_vnd??0)+(receipt?.checkout_snapshot?.commercial?.shipping_discount_vnd??0));
  const step=$derived(path.startsWith('/checkout/success')?4:path==='/checkout/review'?3:path==='/checkout/payment'?2:path==='/checkout'?1:0);
  const steps=['Xem đơn','Người mua & giao hàng','Thanh toán','Kiểm tra & đặt'];
  const hrefs=['/cart','/checkout','/checkout/payment','/checkout/review'];
  const titles=['Kiểm tra đơn hàng','Thông tin người mua và giao hàng','Thanh toán','Kiểm tra và đặt hàng'];
  const subtitles=['Xác nhận sản phẩm, số lượng và giá trước khi tiếp tục.','Nhập dữ liệu cần để liên hệ và giao đúng đơn này.','Chọn cách thanh toán cho đơn này.','Xem lại thông tin và tổng tiền trước khi tạo đơn.'];
  $effect(()=>{
    const id=path.split('/')[3],actorId=$viewer?.id??null;
    if(step!==4){placementReceiptHandoff.clear();receipt=null;receiptBusy=false;receiptError='';return;}
    let active=true;receiptError='';receiptBusy=false;receipt=null;
    if(!id){placementReceiptHandoff.clear();return;}
    // Only the immediate placement response may bridge to this success view.
    // A later visit or changed actor resolves the canonical authorized order.
    const immediate=placementReceiptHandoff.take(id,actorId);
    if(immediate){receipt=immediate;return;}
    if(!api){const found=get(orders).find(o=>o.id===id);receipt=found?toView(found):null;return;}
    receiptBusy=true;
    const current=()=>active&&(get(viewer)?.id??null)===actorId;
    api.detail(id).then(r=>{
      if(current()){if(r.id===id)receipt=r;else receiptError='Không tìm thấy xác nhận cho đơn hàng này.';}
    }).catch(e=>{if(current())receiptError=errText(e)}).finally(()=>{if(current())receiptBusy=false});
    return ()=>{active=false};
  });
  $effect(()=>{void path;message='';packRecovery=null;return()=>quoteContinuationScope.invalidate();});
  const go=(n:number)=>navigate(hrefs[n]);
  const isPickup=$derived($fulfillment.method==='pickup');
  const validBuyer=$derived(checkoutComplete($draft,!isPickup)&&isOrderEmailValid($draft.email));
  let buyerAttempted=$state(false),addressChoicePending=$state(false);
  $effect(()=>{if(!addressChoicePending&&message===SAVED_ADDRESS_DECISION_REQUIRED)message='';});
  $effect(()=>{if(step!==1)buyerAttempted=false;});
  const buyerErrors=$derived(buyerFieldErrors({
    draft:$draft,pickup:isPickup,live:!!api,zone:$fulfillment.zone,optionId:$fulfillment.option_id,slot:$fulfillment.slot,
    assemblySelected:$fulfillment.assembly_lines.length>0,
    assemblyConsentCurrent:!!api&&$fulfillment.assembly_lines.length>0&&currentAssemblyConsent($fulfillment,$cartLines)
  }));
  const correctingBuyer=$derived(buyerAttempted&&Object.values(buyerErrors).some(Boolean));
  const pricingCandidate=$derived($acceptedQuote?.snapshot.commercial||$promoSnapshot);
  const pricingBinding=$derived(api?($acceptedQuote?bindAcceptedCheckoutPricing($cartLines,$couponCode,$acceptedQuote.snapshot):pricingCandidate?bindCartPreviewPricing($cartLines,$couponCode,pricingCandidate):undefined):undefined);
  const shownPricing=$derived(api?pricingBinding?.pricing:pricingCandidate);
  // Only a resolved, current, server-confirmed coupon is rendered as applied.
  const appliedCoupon=$derived(step===0&&!promoBusy&&!shownPricing?.coupon_error&&$couponCode&&shownPricing?.coupon?.code===$couponCode?shownPricing.coupon:null);
  const desktopCart=new MediaQuery('min-width: 1024px');
  const mobileCheckout=new MediaQuery('max-width: 650px');
  let summaryOpen=$state(false);
  const compactSummary=$derived(mobileCheckout.current&&step<3);
  $effect(()=>{void step;summaryOpen=false;});
  const appliedDesktop=$derived(!!appliedCoupon&&desktopCart.current);
  const appliedAmount=$derived(appliedCoupon?(shownPricing?.coupon_discount_vnd??0)+(shownPricing?.shipping_discount_vnd??0):0);
  let couponArea=$state<HTMLElement>();
  let couponAppliedFocus=false;
  async function focusCouponControl(){
    await tick();
    couponArea?.querySelector<HTMLElement>(appliedCoupon?'button':'input')?.focus();
  }
  function applyCoupon(e:SubmitEvent){
    e.preventDefault();const next=coupon.trim().toUpperCase();
    if(next!==get(couponCode)){couponAppliedFocus=true;couponCode.set(next);}
    else if(!get(promoSnapshot)){couponAppliedFocus=true;promoRevision++;}
  }
  function removeCoupon(){couponAppliedFocus=false;coupon='';couponOpen=true;couponCode.set('');void focusCouponControl();}
  $effect(()=>{
    if(!promoBusy&&appliedCoupon&&couponAppliedFocus){couponAppliedFocus=false;void focusCouponControl();}
  });

  const acceptedLine=(l:CartLine)=>quotePurchaseLine(l,$acceptedQuote?.snapshot.lines??[]);
  const displayPack=(l:CartLine)=>acceptedLine(l)?.pack??l.pack;
  const displayPackDetails=(l:CartLine)=>{const q=acceptedLine(l);return q?q.pack_details??null:l.packDetails;};
  const unitsLabel=$derived(cartUnitsLabel($cartLines.map(l=>({...l,pack:displayPack(l),packDetails:displayPackDetails(l)}))));
  const handoffAccepted=$derived(handoffRevalidationAccepted($acceptedQuote,$handoffAcknowledgedQuote));
  const handoffPriceChanges=$derived(handoffUnitPriceChanges($acceptedQuote?.snapshot,!!api&&!!pricingBinding));
  const requireCurrentPackDetails=$derived(!!$purchaseContext?.handoffId);
  function acknowledgeHandoff(checked:boolean){const q=get(acceptedQuote);handoffAcknowledgedQuote.set(checked&&q?.snapshot.handoff?.revalidation_required?q.id:null);}
  const packRecoveryMessage=()=>get(purchaseContext)?.handoffId?'Quy cách hoặc số lượng bán hiện tại đã thay đổi. Vui lòng quay về báo giá doanh nghiệp để lấy lại giỏ hàng đúng lựa chọn.':'Quy cách hoặc số lượng bán đã thay đổi. Vui lòng về giỏ hàng và chọn lại sản phẩm.';
  const displayConfiguration=(l:CartLine)=>configurationWithoutPack(acceptedLine(l)?.variant_label??l.variant,displayPack(l));
  const quoteLine=(l:CartLine)=>api?pricingBinding?.byKey.get(l.key):shownPricing?.lines?.find(x=>x.product_id===l.id&&x.variant_id===l.variantId);
  const linePriceText=(l:CartLine)=>checkoutLineDisplayText(!!api,l,quoteLine(l),pricingStatusText,money);
  const previewOption=$derived(step===1&&$deliveryPreview?.id===$fulfillment.option_id&&$deliveryPreview?.zone===$fulfillment.zone?$deliveryPreview:null);
  const previewShipping=$derived(previewOption?.fee_vnd??null);
  const previewAssembly=$derived(previewOption?.assembly_vnd!=null?$fulfillment.assembly_lines.reduce((n,l)=>n+l.quantity,0)*previewOption.assembly_vnd:0);
  const displayedShipping=$derived($acceptedQuote?money($acceptedQuote.snapshot.commercial.shipping_vnd-$acceptedQuote.snapshot.commercial.shipping_discount_vnd):previewShipping!==null?money(previewShipping)+' · dự kiến':api?'Tính sau khi chọn dịch vụ':'Miễn phí (demo)');
  const shippingDiscount=$derived(checkoutShippingDiscountPresentation(!!api,!!$acceptedQuote,shownPricing,$couponCode));
  const displayedAssembly=$derived($acceptedQuote?.snapshot?.assembly_vnd??previewAssembly);
  const displayedTotal=$derived($acceptedQuote?.snapshot.total_vnd??(shownPricing?.total_vnd??$cartSubtotal)+(previewShipping??0)+previewAssembly);
  const selectedContextLink=$derived($purchaseContext?.handoffId?handoffReturnPath($purchaseContext.returnTo):'/checkout');
  async function focusContext(e:MouseEvent){
    if($purchaseContext?.handoffId||step!==1)return;
    e.preventDefault();await tick();document.getElementById('checkout-business')?.focus();
  }
  $effect(()=>{
    // Re-submitting the same coupon after a failed pricing request must revalidate it.
    void promoRevision;
    const rows=$cartLines,code=$couponCode;if(!rows.length||step===4||$acceptedQuote){promoBusy=false;return;}
    let good=true;couponMessage='';promoReadError='';promoBusy=true;promoSnapshot.set(null);
    const priceKey=JSON.stringify([rows,code]);const result=api?api.price(rows,code):Promise.resolve(demoPricing(rows.reduce((n,l)=>n+l.quantity*l.price,0),code));
    result.then(v=>{if(!good||JSON.stringify([get(cartLines),get(couponCode)])!==priceKey)return;if(api&&!bindCartPreviewPricing(rows,code,v))throw Error(pricingReadMessage);promoSnapshot.set(v);couponMessage=v.coupon_error?(couponErrors[v.coupon_error]||v.coupon_error):v.coupon?'Đã áp dụng '+v.coupon.code+'.':'';}).catch(e=>{if(good){promoSnapshot.set(null);couponMessage=errText(e);promoReadError=couponMessage;}}).finally(()=>{if(good)promoBusy=false});return()=>{good=false};
  });
  $effect(()=>{const rows=$cartLines;if(!api||step!==0||!rows.length){cartIssues={};eligibilityBusy=false;return;}
    let valid=true;eligibilityBusy=true;cartIssues={};
    Promise.all(rows.map(async l=>{try{const r=await api.eligibility(l,l.quantity);return [l.key,r.eligible?'':eligibilityMessage[r.reason||'']||'Không thể xác nhận khả năng mua.'] as const;}catch(e){return [l.key,errText(e)] as const;}})).then(r=>{if(valid)cartIssues=Object.fromEntries(r.filter(x=>x[1]))}).finally(()=>{if(valid)eligibilityBusy=false});return()=>{valid=false};
  });
  function removeCartLine(key:string){message='';try{removeLine(key)}catch(e){message=errText(e)}}
  async function changeQty(l:CartLine,qty:number){if($purchaseContext?.handoffId){message='Không thể thay đổi số lượng của báo giá đã chấp nhận.';return;}
    if(!api||qty<=l.quantity){try{updateQuantity(l.key,qty)}catch(e){message=errText(e)}return;}if(checkingLine)return;
    checkingLine=l.key;message='';try{const r=await api.eligibility(l,qty);if(!r.eligible){message=eligibilityMessage[r.reason||'']||'Không thể xác nhận số lượng.';return;}if(get(cartLines).find(x=>x.key===l.key)?.quantity===l.quantity)updateQuantity(l.key,qty);}catch(e){message=errText(e)}finally{checkingLine='';}
  }
  function refreshPackCart(){
    const recovery=packRecovery;
    if(!recovery||recovery.key!==quoteKey()||Date.parse(recovery.quote.expires_at)<=Date.now()||get(purchaseContext)?.handoffId||get(pendingAdds).length){
      packRecovery=null;message='Lựa chọn đã thay đổi hoặc hết hạn. Vui lòng kiểm tra lại.';return;
    }
    const next=refreshPackSelections(get(cartLines),recovery.quote.snapshot.lines);
    if(!next){message=packRecoveryMessage();return;}
    packRecovery=null;
    replaceCart(next);acceptedQuote.set(null);draft.update(d=>({...d,accepted:false}));
    fulfillment.update(f=>({...f,assembly_consent_key:null}));
    message='Đã cập nhật quy cách theo lựa chọn đã xác nhận. Vui lòng kiểm tra lại tổng tiền và dịch vụ.';
    if(step!==1)go(1);
  }
  const quoteKey=()=>JSON.stringify([get(cartLines),get(fulfillment),get(couponCode),get(purchaseContext),get(draft).delivery_address]);
  const buyerContinuationKey=()=>buyerContinuationFingerprint(get(draft),addressChoicePending);
  const buyerChangedMessage='Thông tin người mua hoặc lựa chọn của đơn đã thay đổi. Vui lòng kiểm tra lại trước khi tiếp tục.';
  async function quoteFor(next:number,force=false){
    if(busy||!ensureResolvedAdds())return;message='';packRecovery=null;if(!api){go(next);return;}
    if(!$fulfillment.option_id||!$fulfillment.slot){message='Vui lòng chọn dịch vụ và lịch nhận hàng.';return;}
    const f=get(fulfillment),lines=get(cartLines);if(f.assembly_lines.length&&!currentAssemblyConsent(f,lines)){message='Hãy xác nhận lại phí, ngày và sản phẩm lắp đặt hiện tại.';if(step!==1)go(1);return;}
    const existing=get(acceptedQuote);
    if(!force&&existing&&Date.parse(existing.expires_at)>Date.now()&&purchasePacksMatchQuote(lines,existing.snapshot.lines,requireCurrentPackDetails)&&assemblyQuoteMatches(f,lines,existing.snapshot)&&bindAcceptedCheckoutPricing(lines,get(couponCode),existing.snapshot)){
      if(next===2)draft.update(d=>({...d,accepted:false}));go(next);return;
    }
    busy=true;const key=quoteKey(),attempt=quoteContinuationScope.start(path,buyerContinuationKey());
    const currentVisit=()=>quoteContinuationScope.current(attempt,path);
    const currentBuyer=()=>matchesBuyerContinuation(attempt,buyerContinuationKey());
    try{const q=await api.quote(lines,f,get(couponCode),get(purchaseContext));if(!currentVisit())return;if(key!==quoteKey()||get(pendingAdds).length)throw Error('Giỏ hàng hoặc dịch vụ đã thay đổi. Vui lòng kiểm tra lại.');if(!currentBuyer())throw Error(buyerChangedMessage);if(!purchasePacksMatchQuote(lines,q.snapshot.lines,requireCurrentPackDetails)){acceptedQuote.set(null);if(!requireCurrentPackDetails&&refreshPackSelections(lines,q.snapshot.lines))packRecovery={quote:q,key};message=packRecoveryMessage();return;}if(!assemblyQuoteMatches(f,lines,q.snapshot)){fulfillment.update(x=>({...x,assembly_consent_key:null}));deliveryOptionsRevision.update(n=>n+1);acceptedQuote.set(null);message='Điều kiện lắp đặt đã thay đổi. Hãy xác nhận lại phí và lịch lắp đặt.';if(step!==1)go(1);return;}if(!bindAcceptedCheckoutPricing(lines,get(couponCode),q.snapshot)){acceptedQuote.set(null);throw Error(pricingReadMessage);}acceptedQuote.set(q);if(next===2)draft.update(d=>({...d,accepted:false}));go(next);}catch(e){if(currentVisit())message=currentBuyer()?errText(e):buyerChangedMessage;}finally{busy=false;}
  }
  async function review(){if(!ensureResolvedAdds())return;if(api&&(!$acceptedQuote||Date.parse($acceptedQuote.expires_at)<=Date.now())){acceptedQuote.set(null);await quoteFor(2);return;}go(3);}
  async function buyerSubmit(e:SubmitEvent){
    e.preventDefault();if(busy)return;
    const form=e.currentTarget as HTMLFormElement;
    if(addressChoicePending){
      message=SAVED_ADDRESS_DECISION_REQUIRED;await tick();
      form.querySelector<HTMLElement>('[data-saved-address-confirmation] button')?.focus();return;
    }
    buyerAttempted=true;message='';
    const nativeInvalid=form.querySelector<HTMLElement>(':invalid:not(form):not(fieldset)');
    if(Object.values(buyerErrors).some(Boolean)||nativeInvalid){
      await tick();
      const first=form.querySelector<HTMLElement>('[aria-invalid="true"], :invalid:not(form):not(fieldset)');
      if(first)first.focus();else message='Vui lòng hoàn tất lựa chọn giao nhận trước khi tiếp tục.';
      return;
    }
    await quoteFor(2);
  }
  async function submit(){
    if(busy||!ensureResolvedAdds())return;
    if(!validBuyer||!$draft.accepted){message='Vui lòng kiểm tra đầy đủ thông tin và xác nhận trước khi đặt.';return;}
    busy=true;message='';const submitted=get(cartLines).map(l=>({...l})),receiptActor=get(viewer)?.id??null;
    try {
      let order:ApiOrder;
      if(api){if(!$acceptedQuote||Date.parse($acceptedQuote.expires_at)<=Date.now()){acceptedQuote.set(null);throw new Error('Báo giá đã hết hạn. Hãy kiểm tra lại.')}if(!purchasePacksMatchQuote(submitted,$acceptedQuote.snapshot.lines,requireCurrentPackDetails)){acceptedQuote.set(null);throw Error(packRecoveryMessage())}if(!assemblyQuoteMatches(get(fulfillment),submitted,$acceptedQuote.snapshot)){acceptedQuote.set(null);fulfillment.update(f=>({...f,assembly_consent_key:null}));deliveryOptionsRevision.update(n=>n+1);go(1);throw Error('Cần xác nhận lại điều kiện lắp đặt.')}const reviewed=$acceptedQuote;if(!handoffReviewCanPlace(reviewed,get(handoffAcknowledgedQuote)))throw new Error('Hãy xác nhận các điều kiện hiện tại so với báo giá gốc.');if($tender==='sandbox'){
          const q=$acceptedQuote;
          let a=get(tenderAttempt);
          if(!a||a.quote_id!==q.id||a.status!=='authorized'){
            a=await api.paymentAttempt(q.id,outcome);
            if(a.status!=='authorized'){tenderAttempt.set(null);throw new Error('Thanh toán sandbox bị từ chối. Chưa tạo đơn hàng, chưa thu tiền. Hãy thử lại hoặc chọn phương thức khác.');}
            tenderAttempt.set(a);
          }
          if(Date.parse(a.expires_at)<=Date.now()){tenderAttempt.set(null);throw new Error('Phiên sandbox đã hết hạn. Hãy thử lại.');}
        }
        if(!ensureResolvedAdds())return;
        if(get(acceptedQuote)?.id!==reviewed.id||!handoffReviewCanPlace(reviewed,get(handoffAcknowledgedQuote)))throw Error('Báo giá hoặc xác nhận đã thay đổi. Vui lòng kiểm tra lại.');
        order=await api.place(submitted,{customer_name:$draft.customer_name,phone:$draft.phone,customer_email:$draft.email,delivery_address:isPickup?'':$draft.delivery_address,note:[!isPickup&&$draft.recipient.trim()?'Người nhận: '+$draft.recipient.trim():'',$draft.note].filter(Boolean).join('; ')},reviewed.id,$tender,$tenderAttempt?.id,handoffRevalidationAccepted(reviewed,get(handoffAcknowledgedQuote)));consumeCart(submitted);}
      else {const p=demoPricing(get(cartSubtotal),get(couponCode));if(p.coupon_error)throw new Error(couponErrors[p.coupon_error]);order=toView(placeMockOrder('standard',0,p.coupon_discount_vnd,get(couponCode)));}
      placementReceiptHandoff.remember(order,receiptActor);resetCheckoutDraft();clearCheckout();navigate('/checkout/success/'+encodeURIComponent(order.id));
    }catch(e){if(e instanceof ServiceError&&e.status===409){acceptedQuote.set(null);message=errText(e)+' Vui lòng kiểm tra lại báo giá hiện tại.';}else message=errText(e)}finally{busy=false;}
  }
</script>

{#if step===4}
<div class={["gr-commerce","narrow","checkout-view",businessReceipt&&"business-receipt",personalReceipt&&"personal-receipt"]} data-figma-node={businessReceipt?(mobileCheckout.current?'1077:20762':'1077:20749'):(mobileCheckout.current?'864:5503':'864:5500')}>
  {#if receiptBusy}<h1 role="status">Đang kiểm tra đơn hàng…</h1>{:else if receipt}
    {#if businessReceipt}
      <section class="business-success-panel" aria-labelledby="checkout-business-success-title">
        <h1 id="checkout-business-success-title">Đặt hàng thành công</h1>
        <p class="success-intro">Đơn hàng của bạn đã được tạo.</p>
        <dl class="success-order">
          <div class="success-order-code"><dt>Mã đơn hàng</dt><dd>{receipt.code||receipt.id}</dd></div>
          <div class="success-order-total"><dt>Tổng đơn hàng</dt><dd>{money(receipt.total_vnd)}</dd></div>
        </dl>
        {#if receiptCoupon&&receiptCouponDiscount>0}<p class="success-coupon">{receiptCoupon} đã áp dụng · tiết kiệm {money(receiptCouponDiscount)}.</p>{/if}
        <section class="receipt-context" aria-label="Ngữ cảnh mua hàng đã xác nhận">
          <dl>{#if receiptBusiness}<div><dt>Mua cho</dt><dd>{receiptBusiness}</dd></div>{/if}
            {#if receiptQuotation}<div><dt>Từ báo giá:</dt><dd>{receiptQuotation}</dd></div>{/if}</dl>
        </section>
        {#if receipt.items.some(l=>packName(l.pack))}
          <section class="success-packs" aria-label="Quy cách sản phẩm đã đặt"><h2>Quy cách sản phẩm đã đặt</h2>
            <ul>{#each receipt.items.filter(l=>packName(l.pack)) as l}<li>{l.name}{#if configurationWithoutPack(l.variant_label,l.pack)} · {configurationWithoutPack(l.variant_label,l.pack)}{/if} · {packQuantityLabel(l.quantity,l.pack,l.pack_details)}{#if packCompositionLabel(l.pack,l.pack_details)} · {packCompositionLabel(l.pack,l.pack_details)}{/if}</li>{/each}</ul>
          </section>
        {/if}
        <p class="success-help">Tra cứu bằng mã đơn và số điện thoại.</p>
        <a class="call success-order-link" href={'#/orders/'+encodeURIComponent(receipt.id)}>Xem đơn hàng</a>
      </section>
    {:else if personalReceipt}
      <section class="personal-success-panel" aria-labelledby="checkout-personal-success-title">
        <h1 id="checkout-personal-success-title">Đặt hàng thành công</h1>
        <p class="success-intro">Đơn hàng của bạn đã được tạo.</p>
        <dl class="success-order">
          <div class="success-order-code"><dt>Mã đơn hàng</dt><dd>{receipt.code||receipt.id}</dd></div>
          <div class="success-order-total"><dt>Tổng đơn hàng</dt><dd>{money(receipt.total_vnd)}</dd></div>
        </dl>
        {#if receiptCoupon&&receiptCouponDiscount>0}<p class="success-coupon">{receiptCoupon} đã áp dụng · tiết kiệm {money(receiptCouponDiscount)}.</p>{/if}
        {#if receipt.items.some(l=>packName(l.pack))}
          <section class="success-packs" aria-label="Quy cách sản phẩm đã đặt"><h2>Quy cách sản phẩm đã đặt</h2>
            <ul>{#each receipt.items.filter(l=>packName(l.pack)) as l}<li>{l.name}{#if configurationWithoutPack(l.variant_label,l.pack)} · {configurationWithoutPack(l.variant_label,l.pack)}{/if} · {packQuantityLabel(l.quantity,l.pack,l.pack_details)}{#if packCompositionLabel(l.pack,l.pack_details)} · {packCompositionLabel(l.pack,l.pack_details)}{/if}</li>{/each}</ul>
          </section>
        {/if}
        <p class="success-help">Tra cứu bằng mã đơn và số điện thoại.</p>
        <a class="call success-order-link" href={'#/orders/'+encodeURIComponent(receipt.id)}>Xem chi tiết đơn hàng</a>
      </section>
    {:else}
    <div class="eyebrow">GRIP / {api?'ĐƠN HÀNG':'ĐƠN DEMO'}</div>
    <h1>Đã đặt hàng thành công</h1><p class="muted">Mã đơn giúp bạn xem lại chi tiết và theo dõi trạng thái.</p>
    <div class="panel"><dl class="rows"><div><dt>Mã đơn hàng</dt><dd>{receipt.code||receipt.id}</dd></div><div><dt>Tổng đơn hàng</dt><dd>{money(receipt.total_vnd)}</dd></div></dl></div>
    {#if receiptBusiness||receiptQuotation}
      <section class="receipt-context" aria-label="Ngữ cảnh mua hàng đã xác nhận">
        <dl>{#if receiptBusiness}<div><dt>Mua cho</dt><dd>{receiptBusiness}</dd></div>{/if}
          {#if receiptQuotation}<div><dt>Từ báo giá:</dt><dd>{receiptQuotation}</dd></div>{/if}</dl>
      </section>
    {/if}
    {#if receipt.items.some(l=>packName(l.pack))}<div class="panel stack"><h2>Quy cách sản phẩm đã đặt</h2><ul>{#each receipt.items.filter(l=>packName(l.pack)) as l}<li>{l.name}{#if configurationWithoutPack(l.variant_label,l.pack)} · {configurationWithoutPack(l.variant_label,l.pack)}{/if} · {packQuantityLabel(l.quantity,l.pack,l.pack_details)}{#if packCompositionLabel(l.pack,l.pack_details)} · {packCompositionLabel(l.pack,l.pack_details)}{/if}</li>{/each}</ul></div>{/if}
    <a class="call" href={'#/orders/'+encodeURIComponent(receipt.id)}>Xem chi tiết đơn hàng</a>
    {/if}
  {:else}<h1>Không tìm thấy xác nhận</h1><p>{receiptError||'Không có đơn hàng tương ứng với phiên này.'}</p><a href="#/orders">Về đơn hàng của tôi</a>{/if}
</div>
{:else}
<div class={["gr-commerce","checkout-view",step===0?"cart-stage":step===3?"review-stage":"form-stage",appliedCoupon&&"coupon-applied"]} data-figma-node={appliedDesktop?'1031:445':['864:4553','864:4868','864:5014','864:5240'][step]}>
  <nav class="progress" aria-label="Tiến trình đặt hàng">
    {#each steps as s,i}{#if i<step}<a href={'#'+hrefs[i]}>{s}</a>{:else}<span aria-current={i===step?'step':undefined}>{s}</span>{/if}{/each}
    {#if step===3&&mobileCheckout.current}<span class="review-progress-note">Xác nhận lần cuối trước khi đặt.</span>{/if}
  </nav>
  <div class="checkout-grid">
    <header class={["page-title",$purchaseContext&&"has-context"]}><div class="page-heading-copy"><h1>{step===1&&correctingBuyer&&!mobileCheckout.current?'Cập nhật thông tin người mua':mobileCheckout.current&&step===1?'Thông tin người mua':titles[step]}</h1><p class="muted">{step===1&&correctingBuyer?'Sửa các trường báo lỗi để tiếp tục.':mobileCheckout.current?['Xác nhận những gì bạn sắp mua.','Thêm dữ liệu để giao đúng đơn này.','Chọn cách thanh toán.','Xác nhận lần cuối trước khi tạo đơn.'][step]:subtitles[step]}</p></div>
      {#if $purchaseContext}<div class="purchase-context-card"><div><small>Mua cho</small> <strong>{$purchaseContext.businessName||'Doanh nghiệp'}</strong>{#if $purchaseContext.quotationRef}<small class="quotation-ref">Từ báo giá: {$purchaseContext.quotationRef}</small>{/if}</div><a href={'#'+selectedContextLink} onclick={focusContext} aria-label={$purchaseContext.handoffId?'Thay đổi · Quay về báo giá doanh nghiệp':'Thay đổi ngữ cảnh mua hàng'}>Thay đổi</a></div>{/if}
    </header>
    {#snippet summaryPanel()}
    {#if $cartLines.length}
    <aside class={["summary",compactSummary&&"compact-summary",compactSummary&&summaryOpen&&"summary-expanded"]} aria-label={step===3?'Tổng đơn hàng':'Đơn hàng'}>
      <div class="summary-heading"><h2 class={compactSummary&&step===0?'grip-sr':''}>{step===3?'Tổng đơn hàng':compactSummary&&step!==0?'Đơn hàng · '+unitsLabel:'Đơn hàng'}</h2>
        {#if !compactSummary||step===0}<span class="muted summary-units">{unitsLabel}</span>{/if}
        {#if compactSummary}<button type="button" class="link summary-toggle" aria-expanded={summaryOpen} aria-controls="checkout-summary-details" onclick={()=>summaryOpen=!summaryOpen}>{summaryOpen?'Thu gọn':'Xem chi tiết'}</button>{/if}
      </div>
      {#if compactSummary&&!summaryOpen}
        {#if step!==0}<div class="compact-lines">{#each $cartLines as l (l.key)}<div>{l.name}{#if packName(displayPack(l))}<small>{packQuantityLabel(l.quantity,displayPack(l),displayPackDetails(l))}</small>{#if packCompositionLabel(displayPack(l),displayPackDetails(l))}<small>{packCompositionLabel(displayPack(l),displayPackDetails(l))}</small>{/if}{:else} × {l.quantity}{/if}</div>{/each}<p>Vận chuyển <span>{shippingDiscount?money(shippingDiscount.gross):displayedShipping}</span></p>{#if shippingDiscount}<p>{shippingDiscount.label} <span>−{money(shippingDiscount.discount)}</span></p>{/if}</div>{/if}
        <strong class="compact-total">{api&&!shownPricing?pricingStatusText:money(displayedTotal)}</strong>
      {/if}
      {#if api&&promoReadError&&!$acceptedQuote}<p class="error" role="alert">{promoReadError} <button type="button" class="link" disabled={promoBusy} onclick={()=>promoRevision++}>Thử tải lại giá</button></p>{/if}
      <div id="checkout-summary-details" hidden={compactSummary&&!summaryOpen}>
      <div class={['summary-items',step!==0&&$cartLines.some(l=>packName(displayPack(l)))?'pack-lines':'']}>{#each $cartLines as l (l.key)}<div><span>{l.name}{#if packName(displayPack(l))}{#if displayConfiguration(l)}<small>{displayConfiguration(l)}</small>{/if}<small>{packQuantityLabel(l.quantity,displayPack(l),displayPackDetails(l))}</small>{#if packCompositionLabel(displayPack(l),displayPackDetails(l))}<small>{packCompositionLabel(displayPack(l),displayPackDetails(l))}</small>{/if}{:else} × {l.quantity}{/if}</span><strong>{linePriceText(l)}</strong></div>{/each}</div>
      <dl class="rows"><div><dt>Tạm tính</dt><dd>{api&&!shownPricing?pricingStatusText:money(shownPricing?.regular_merchandise_vnd??$cartSubtotal)}</dd></div>{#if step===0&&shownPricing}
        {#if shownPricing.automatic_discount_vnd>0}<div class="cart-promo-breakdown automatic-breakdown"><dt>Ưu đãi sản phẩm</dt><dd>Tự động · Giảm {money(shownPricing.automatic_discount_vnd)}</dd></div>{/if}
        {#if appliedCoupon||shownPricing.coupon_discount_vnd>0}<div class="cart-promo-breakdown coupon-breakdown"><dt>Mã khuyến mãi</dt><dd>{appliedCoupon?.code?appliedCoupon.code+' · ':''}{shownPricing.coupon_discount_vnd>0?'Giảm '+money(shownPricing.coupon_discount_vnd):'Kiểm tra hiệu lực khi chọn dịch vụ'}</dd></div>{/if}
      {:else if shownPricing&&(shownPricing.automatic_discount_vnd+shownPricing.coupon_discount_vnd)>0}<div><dt>Giảm giá</dt><dd>−{money(shownPricing.automatic_discount_vnd+shownPricing.coupon_discount_vnd)}</dd></div>{/if}<div><dt>Giao/nhận hàng</dt><dd>{shippingDiscount?money(shippingDiscount.gross):displayedShipping}</dd></div>{#if shippingDiscount}<div><dt>{shippingDiscount.label}</dt><dd>−{money(shippingDiscount.discount)}</dd></div>{/if}{#if displayedAssembly}<div><dt>Lắp đặt</dt><dd>{money(displayedAssembly)}{#if !$acceptedQuote} · dự kiến{/if}</dd></div>{/if}<div class="total"><dt>{step===0?'Tổng tạm tính':step===3&&$acceptedQuote?'Tổng thanh toán':!$acceptedQuote&&previewOption?'Tổng dự kiến':'Tổng hiện tại'}</dt><dd>{api&&!shownPricing?pricingStatusText:money(displayedTotal)}</dd></div></dl>
      {#if previewOption&&!$acceptedQuote}<p class="coupon-recheck">Phí theo dịch vụ đã chọn;{#if $couponCode} ưu đãi vận chuyển (nếu có) và{/if} tổng tiền sẽ được xác nhận trước khi thanh toán.</p>{/if}
      {#if $acceptedQuote&&step!==0}<p class="checkout-schedule">Lịch đã chọn: {$acceptedQuote.snapshot.fulfillment.slot}</p>{/if}
      {#if step===3&&validBuyer&&!unresolvedAdds}<div class="review-placement"><Button class="checkout-cta" disabled={busy||!$draft.accepted||(Boolean(api)&&!$acceptedQuote)||($acceptedQuote?.snapshot.handoff?.revalidation_required&&!handoffAccepted)} onclick={submit}>{busy?'Đang đặt hàng…':'Đặt hàng'}</Button><p>Sau khi đặt, đơn hàng được tạo và Checkout kết thúc.</p></div>{/if}
      {#if step===0}<p class="coupon-recheck">{$couponCode?'Mã được kiểm tra lại khi giỏ hàng đổi.':'Giá và khả năng giao sẽ được kiểm tra lại trước khi đặt.'}</p>{/if}
      </div>
    </aside>
    {/if}
    {/snippet}
    {#if step!==3}{@render summaryPanel()}{/if}
    <section class="checkout-main">
    {#if step===0&&$cartSaveNotice}<p role="status" class="muted">{$cartSaveNotice} <a href="#/saved">Đã lưu</a></p>{/if}
    {#if unresolvedAdds}
      <section class="panel stack pending-adds" aria-label="Yêu cầu thêm vào giỏ">
        <h2>{$hasPendingAdds?'Đang xác nhận sản phẩm':'Cần xử lý yêu cầu thêm sản phẩm'}</h2>
        <p class="muted">Các sản phẩm dưới đây chưa được tính vào giỏ hàng và tổng tiền.</p>
        {#each $pendingAdds as request (request.id)}
          <article class="pending-add-row" aria-label={request.name+' · '+request.configuration}>
            <strong>{request.name}</strong><p>{request.configuration||request.variantId} · Số lượng: {request.quantity}</p>
            {#if request.phase==='pending'}
              <p role="status">{request.message}</p>
            {:else}
              <p class="error" role="alert">Không thể thêm vào giỏ. {request.message}</p>
              <div class="actions">{#if !request.requiresReload}<Button compact variant="secondary" onclick={()=>retryAdd(request.id)}>Thử lại</Button>{/if}<Button compact variant="secondary" onclick={()=>dismissAdd(request.id)}>Bỏ yêu cầu</Button><a href={'#/products/'+encodeURIComponent(request.slug)}>{request.requiresReload?'Xem lại sản phẩm':'Xem sản phẩm'}</a></div>
            {/if}
          </article>
        {/each}
        <small>Vui lòng chờ xác nhận hoặc xử lý yêu cầu chưa thành công trước khi tiếp tục đặt hàng.</small>
      </section>
    {/if}
    {#if !$cartLines.length}
      {#if unresolvedAdds}<div class="empty"><h2>Chưa có sản phẩm đã xác nhận</h2><p class="muted">Giỏ hàng chỉ thay đổi sau khi kiểm tra thành công.</p><Button disabled>Tiếp tục</Button></div>
      {:else}<div class="empty"><h2>Giỏ hàng đang trống</h2><p class="muted">Thêm sản phẩm để bắt đầu mua sắm.</p><a class="call" href="#/catalog">Khám phá sản phẩm</a></div>{/if}
    {:else if step===0}
      <h2>Sản phẩm</h2>
      <ul class="lines" aria-describedby={$purchaseContext?.handoffId?'handoff-lock-guidance':undefined}>{#each $cartLines as l (l.key)}
        <li class="cartline">{#if l.image}<img src={l.image} alt=""/>{/if}
          <div class="line-name"><span class="line-copy"><strong>{l.name}</strong>{#if displayConfiguration(l)}<small>{displayConfiguration(l)}</small>{/if}{#if packName(displayPack(l))}<small>{packQuantityLabel(l.quantity,displayPack(l),displayPackDetails(l))}</small>{#if packCompositionLabel(displayPack(l),displayPackDetails(l))}<small>{packCompositionLabel(displayPack(l),displayPackDetails(l))}</small>{/if}{/if}</span><span class="line-actions"><button class="link" aria-label={'Xóa '+l.name} aria-describedby={$purchaseContext?.handoffId?'handoff-lock-guidance':undefined} disabled={!!$purchaseContext?.handoffId} onclick={()=>removeCartLine(l.key)}>Xóa</button>{#if !$purchaseContext?.handoffId}<button class="link" disabled={!!savingLine} aria-label={'Lưu để mua sau '+l.name} onclick={()=>saveLater(l)}>{savingLine===l.key?'Đang lưu…':'Lưu để mua sau'}</button>{/if}</span></div>
          <div class="qty" role="group" aria-label={'Số lượng '+l.name} aria-describedby={$purchaseContext?.handoffId?'handoff-lock-guidance':undefined}><button aria-label="Giảm số lượng" disabled={l.quantity<=1||!!$purchaseContext?.handoffId||!!checkingLine} onclick={()=>changeQty(l,l.quantity-1)}>−</button><output>{l.quantity}</output><button aria-label="Tăng số lượng" disabled={l.quantity>=99||!!$purchaseContext?.handoffId||!!checkingLine} onclick={()=>changeQty(l,l.quantity+1)}>+</button></div>
          <div class="line-total">{#if quoteLine(l)&&quoteLine(l)!.base_unit_vnd!==l.price}<small>Đơn giá đã cập nhật: {money(quoteLine(l)!.base_unit_vnd)}</small>{/if}{#if quoteLine(l)?.automatic_vnd||quoteLine(l)?.coupon_vnd}<small><s>{money((quoteLine(l)?.base_unit_vnd??l.price)*l.quantity)}</s> · {quoteLine(l)?.automatic?.name||'Ưu đãi'}</small>{/if}<strong>{linePriceText(l)}</strong></div>{#if cartIssues[l.key]}<p class="error" role="status">{cartIssues[l.key]}</p>{/if}
        </li>{/each}</ul>
      <p class="muted cart-units">{unitsLabel} · {$cartLines.length} mặt hàng</p>
      {#if $purchaseContext?.handoffId}<p id="handoff-lock-guidance" class="handoff-lock-guidance">Sản phẩm và số lượng theo báo giá đã chấp nhận. Để thay đổi, <a href={'#'+selectedContextLink}>quay về báo giá doanh nghiệp</a>.</p>{:else}<p class="coupon-adjust">Điều chỉnh số lượng</p><p class="muted coupon-help">Thay đổi hoặc xóa sản phẩm trước khi đặt hàng.</p>{/if}{#if shownPricing?.automatic_discount_vnd}<p class="offer-note">Ưu đãi tự động đã được tính vào giá hiệu lực.</p>{/if}<p class="muted mobile-shipping">Giao hàng: chờ địa chỉ</p>
      <div bind:this={couponArea} class="coupon-area">
        {#if appliedCoupon}
          <div class="coupon-resolved">
            <div><span>Mã khuyến mãi</span><p role="status">{#if mobileCheckout.current}<span class="grip-sr">Mã đã áp dụng: </span>{appliedCoupon.code}{:else}{appliedCoupon.code+' đã áp dụng'}{/if}{appliedAmount>0?' · Giảm '+money(appliedAmount):' · Kiểm tra hiệu lực khi chọn dịch vụ'}</p></div>
            <button type="button" class="link" onclick={removeCoupon}>Xóa mã</button>
          </div>
        {:else}
          <details class={["coupon",shownPricing?.coupon_error&&"coupon-error"]} bind:open={couponOpen}><summary><span>Mã khuyến mãi{#if !couponOpen}<small>Áp dụng một mã cho đơn này</small>{/if}</span>{#if !couponOpen}<span class="coupon-add">Thêm mã</span>{/if}</summary>{#if !api}<small>Mã thử nghiệm: GRIP10</small>{/if}{#if couponMessage}<p id="coupon-validation" role="status">{couponMessage}</p>{/if}<form class="inline-form" onsubmit={applyCoupon}><Input label="Mã khuyến mãi" hideLabel bind:value={coupon} placeholder="Nhập mã khuyến mãi" required aria-describedby={couponMessage?'coupon-validation':undefined}/><Button compact type="submit" disabled={promoBusy}>Áp dụng</Button>{#if $couponCode}<button type="button" class="link" onclick={removeCoupon}>Gỡ mã</button>{/if}</form></details>
        {/if}
      </div>
      <Button class="cart-continue" disabled={promoBusy||blockCart||!!checkingLine||Boolean($promoSnapshot?.coupon_error)} onclick={()=>go(1)}>Tiếp tục</Button>
      <p class="muted coupon-next">{mobileCheckout.current?($couponCode?'Mã được kiểm tra lại khi giỏ hàng đổi.':'Giá sẽ được kiểm tra lại trước khi đặt.'):'Bạn vẫn có thể kiểm tra lại trước khi đặt hàng.'}</p>
    {:else if unresolvedAdds}
      <div class="panel stack"><h2>Giỏ hàng chưa được xác nhận đầy đủ</h2><p>Hoàn tất hoặc bỏ yêu cầu thêm sản phẩm trước khi tiếp tục.</p><a href="#/cart">Về giỏ hàng</a></div>
    {:else if step===1}
      <form onsubmit={buyerSubmit} novalidate class="stack buyer-form">
        {#if correctingBuyer}<span role="status" class="grip-sr">Sửa các trường báo lỗi để tiếp tục.</span>{/if}
        <section class="buyer-group stack"><h2>Thông tin người mua</h2>
        <Input id="buyer-name" error={buyerAttempted?buyerErrors.name:''} label="Họ tên" bind:value={$draft.customer_name} autocomplete="name" required maxlength={100}/>
        <Input id="buyer-email" error={buyerAttempted?buyerErrors.email:''} label="Email (không bắt buộc)" type="email" bind:value={$draft.email} autocomplete="email" maxlength={254}/>
        <Input id="buyer-phone" error={buyerAttempted?buyerErrors.phone:''} label="Số điện thoại" type="tel" bind:value={$draft.phone} autocomplete="tel" pattern={'[0-9 +]{7,24}'} required maxlength={24}/>
        </section><section class="buyer-group stack"><h2>{isPickup?'Nhận ở đâu?':'Giao đến đâu?'}</h2>
        {#snippet addressFields()}{#if !isPickup}<Input label="Người nhận (nếu khác người mua)" bind:value={$draft.recipient} maxlength={100}/>
        <Input id="buyer-address" error={buyerAttempted?buyerErrors.address:''} label="Địa chỉ giao hàng" bind:value={$draft.delivery_address} autocomplete="street-address" required maxlength={300}/>{/if}{/snippet}
        {#if api}<Delivery {api} children={addressFields} errors={buyerAttempted?buyerErrors:undefined} bind:addressChoicePending/>{:else}{@render addressFields()}{/if}
        <label class="field">Ghi chú (không bắt buộc)<textarea bind:value={$draft.note} maxlength="300" rows="3"></textarea></label>
        </section><Button class="checkout-cta" type="submit" disabled={busy}>{busy?'Đang xác nhận tổng tiền…':correctingBuyer?'Cập nhật thông tin':'Tiếp tục thanh toán'}</Button>
      </form>
    {:else if !validBuyer}
      <div class="empty"><h2>Cần thông tin giao hàng</h2><p>Thông tin liên hệ không được lưu sau khi tải lại trang.</p><a class="call" href="#/checkout">Nhập thông tin giao hàng</a></div>
    {:else if step===2&&api&&!$acceptedQuote}<div class="panel"><h2>Cần xác nhận tổng tiền</h2><p>Giỏ hoặc dịch vụ đã thay đổi. Vui lòng kiểm tra báo giá trước khi xác nhận thanh toán.</p><Button disabled={busy} onclick={()=>quoteFor(2,true)}>Kiểm tra báo giá</Button><a href="#/checkout">Về thông tin giao nhận</a></div>
    {:else if step===2}
      <form class="stack payment-form" onsubmit={e=>{e.preventDefault();if($draft.accepted)review()}}>
        <h2>Phương thức khả dụng</h2>
        {#if methodBusy}<p role="status">Đang tải phương thức…</p>{/if}
        {#if methodError}<p class="muted">Không tải được phương thức bổ sung. Có thể tiếp tục với thanh toán khi nhận hàng.</p>{/if}
        <div class="payment-methods stack">{#each paymentMethods as method}<label class={["check","payment-method",$tender===method.id&&"selected"]}><input type="radio" bind:group={$tender} value={method.id} onchange={()=>{$draft.accepted=false;outcome='approve'}}/><span>{method.label}<small>{method.id==='cod'?'Thanh toán khi nhận đơn hiện tại.':'Chỉ kiểm thử nội bộ; không thu tiền.'}</small></span></label>{/each}<p class="muted">Không nhập thông tin thẻ. Không thu tiền trực tuyến.</p></div>
        {#if $tender==='sandbox'}<div class="panel"><strong>Chỉ kiểm thử nội bộ</strong><p>Không chuyển tiền hoặc gọi nhà cung cấp thanh toán. Kết quả do API sandbox xác nhận.</p><label class="field">Kết quả kiểm thử<select bind:value={outcome}><option value="approve">Ủy quyền giả lập thành công</option><option value="decline">Thanh toán giả lập bị từ chối</option></select></label></div>{/if}
        <label class="check"><input type="checkbox" bind:checked={$draft.accepted} required/>Tôi đồng ý với phương thức thanh toán và điều kiện đặt hàng đã hiển thị.</label>
        <Button class="checkout-cta" type="submit" disabled={busy||methodBusy||!$draft.accepted}>{busy?'Đang tính lại tổng tiền…':'Xem lại đơn hàng'}</Button>
      </form>
    {:else}
      <div class="stack review-recap"><section class="recap-block"><div class="block-title"><h2>Người mua</h2><a href="#/checkout" aria-label="Sửa thông tin người mua">Sửa</a></div><strong>{$draft.customer_name}</strong><p class="muted">{#if $draft.email.trim()}{$draft.email} · {/if}{$draft.phone}</p></section>
        <section class="recap-block"><div class="block-title"><h2>{isPickup?'Nhận hàng':'Giao hàng'}</h2><a href="#/checkout" aria-label="Sửa thông tin giao nhận">Sửa</a></div>
          {#if isPickup}<p>Nhận tại: {$acceptedQuote?.snapshot.fulfillment.venue||$acceptedQuote?.snapshot.fulfillment.label||'Điểm nhận đã chọn'}</p>{#if $acceptedQuote?.snapshot.fulfillment.alternate_collector}<p>Người nhận thay: {$acceptedQuote.snapshot.fulfillment.alternate_collector}</p>{/if}{:else}<p>Người nhận: {$draft.recipient.trim()||$draft.customer_name}</p><p>{$draft.delivery_address}</p>{/if}
          {#if $draft.note.trim()}<p class="captured-note"><strong>Ghi chú:</strong> {$draft.note}</p>{/if}
          {#if $acceptedQuote}<small class="checkout-schedule">{$acceptedQuote.snapshot.fulfillment.label} · {$acceptedQuote.snapshot.fulfillment.slot}</small>{/if}</section>
        <section class="recap-block"><div class="block-title"><h2>Thanh toán</h2><a href="#/checkout/payment" aria-label="Sửa phương thức thanh toán">Sửa</a></div><p>{$tender==='sandbox'?'Thanh toán sandbox (không thu tiền)':'Thanh toán khi nhận hàng'}</p><small>Thông tin thanh toán cho đơn hiện tại.</small></section>
        {#if $tender==='sandbox'}<label class="field">Kết quả kiểm thử<select value={outcome} onchange={e=>{outcome=e.currentTarget.value as 'approve'|'decline';tenderAttempt.set(null)}}><option value="approve">Ủy quyền giả lập thành công</option><option value="decline">Thanh toán giả lập bị từ chối</option></select></label>{/if}
        {#if !$draft.accepted}<p class="error">Chưa xác nhận phương thức thanh toán. <a href="#/checkout/payment">Quay lại</a></p>{/if}
        {#if !api}<p class="muted">Chế độ demo: đơn chỉ được lưu trên trình duyệt, không gửi đến cửa hàng.</p>{/if}
        {#if api && !$acceptedQuote}<p>Chưa có báo giá hợp lệ. Kiểm tra lại dịch vụ, hàng còn và tổng tiền trước khi đặt.</p><Button variant="secondary" disabled={busy} onclick={()=>quoteFor(2,true)}>Kiểm tra báo giá</Button>{/if}
        {#if $acceptedQuote?.snapshot.assembly_lines?.length}<div class="panel delivery-estimate"><h3>Lắp đặt theo sản phẩm</h3>{#if $acceptedQuote.snapshot.assembly_service}<p>Lịch lắp đặt (cùng ngày giao): {$acceptedQuote.snapshot.assembly_service.slot}</p>{/if}<ul>{#each $acceptedQuote.snapshot.assembly_lines as l}<li>{l.name} · {l.variant_label} × {l.quantity} · {money(l.total_vnd)}</li>{/each}</ul></div>{/if}
        {#if $acceptedQuote?.snapshot.handoff?.revalidation_required}
          <div class="panel stack"><h2>Xác nhận điều kiện từ báo giá</h2><p>Giá, tổng tiền hoặc quy cách hiện tại khác báo giá gốc. Kiểm tra các điều kiện trước khi đặt.</p>
          {#if $acceptedQuote.snapshot.handoff.quoted_total_vnd!=null}<dl class="rows"><div><dt>Tổng báo giá gốc</dt><dd>{money($acceptedQuote.snapshot.handoff.quoted_total_vnd)}</dd></div><div><dt>Tổng đơn hiện tại</dt><dd>{money($acceptedQuote.snapshot.total_vnd)}</dd></div></dl>{/if}
          {#each handoffPriceChanges??[] as change (change.key)}
            <div class="panel"><strong>{change.name}</strong>{#if change.variantLabel}<small>{change.variantLabel}</small>{/if}
              <dl class="rows"><div><dt>Đơn giá trong báo giá gốc</dt><dd>{money(change.quotedUnitVnd)}</dd></div><div><dt>Đơn giá hiện tại (chưa ưu đãi)</dt><dd>{money(change.currentUnitVnd)}</dd></div></dl>
            </div>
          {/each}
          {#each $acceptedQuote.snapshot.handoff.pack_revalidation||[] as change}
            <div class="panel"><strong>{$acceptedQuote.snapshot.lines.find(l=>l.product_id===change.product_id&&l.variant_id===change.variant_id)?.name||'Dòng sản phẩm trong báo giá'}</strong><small>{$acceptedQuote.snapshot.lines.find(l=>l.product_id===change.product_id&&l.variant_id===change.variant_id)?.variant_label||''}</small>
              <dl class="rows"><div><dt>Quy cách báo giá gốc</dt><dd>{describePack(change.quoted_pack,change.quoted_pack_details)}</dd></div><div><dt>Quy cách hiện tại</dt><dd>{describePack(change.current_pack,change.current_pack_details)}</dd></div></dl>
              {#if change.reason==='legacy_unknown'}<p class="muted">Báo giá cũ chưa lưu thông tin quy cách. Hãy xác nhận quy cách hiện tại.</p>{/if}
            </div>
          {/each}
          <label class="check"><input type="checkbox" checked={handoffAccepted} onchange={e=>acknowledgeHandoff(e.currentTarget.checked)}/>Tôi đã kiểm tra và chấp nhận các điều kiện hiện tại.</label>
          {#if !handoffAccepted}<small role="status">Xác nhận các điều kiện hiện tại để tiếp tục đặt hàng.</small>{/if}</div>
        {/if}
        <div class="delivery-estimate"><small>Thông tin quan trọng</small><p>Giá, khả năng cung ứng và dịch vụ sẽ được kiểm tra lại khi bạn đặt hàng.</p></div>
        <label class="check review-terms"><input type="checkbox" bind:checked={$draft.accepted}/>Tôi đồng ý với phương thức thanh toán và điều kiện đặt hàng đã hiển thị.</label>
      </div>
    {/if}
    {#if message}<p class="error" role="alert">{message}</p>{/if}
    {#if packRecovery&&!$purchaseContext?.handoffId}
      <section class="panel stack"><h2>Kiểm tra quy cách hiện tại</h2>
        <p>Sản phẩm vẫn giữ nguyên biến thể và số lượng đã chọn. Kiểm tra quy cách mới trước khi cập nhật giỏ hàng.</p>
        {#each packChanges as {line,current}}
          {#if current&&!purchasePacksMatchQuote([line],[current])}
            <div class="panel"><strong>{line.name} · {current.sku} × {line.quantity}</strong>
              <dl class="rows"><div><dt>Quy cách đã chọn</dt><dd>{describePack(line.pack,line.packDetails)}{#if line.pack&&line.packDetails===undefined} · Chưa lưu thành phần quy cách{/if}</dd></div><div><dt>Quy cách hiện tại</dt><dd>{describePack(current.pack,current.pack_details)}</dd></div></dl>
            </div>
          {/if}
        {/each}
        <Button disabled={busy||unresolvedAdds} onclick={refreshPackCart}>Xác nhận cập nhật quy cách</Button>
        <a href="#/cart">Về giỏ hàng để chọn lại</a>
      </section>
    {/if}
    </section>
    {#if step===3}{@render summaryPanel()}{/if}
  </div>
</div>
{/if}

<style>
.captured-note{white-space:pre-wrap;overflow-wrap:anywhere}
  .buyer-form :global([aria-invalid=true]+small){color:var(--danger);font:var(--label)}
</style>
