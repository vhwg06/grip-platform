// Self-contained browser evaluator: Playwright serializes this function.
// The Node regression calls this exact implementation with controlled events.
/** @param {boolean} collect */
export async function viewportImageReadiness(collect){
  await document.fonts.ready;
  const inViewport=(img)=>{
    const box=img.getBoundingClientRect();return box.width>0&&box.height>0&&box.bottom>0&&box.top<innerHeight;
  };
  const images=Array.from(document.images).filter(inViewport);
  if(!collect||images.length>9999){
    // Original assertion, target set and deadline; no diagnostic overhead
    // for other cases or unbounded cohorts.
    await Promise.race([Promise.allSettled(images.map(img=>img.decode())),new Promise(resolve=>setTimeout(resolve,5000))]);
    return {ready:images.every(img=>img.complete&&img.naturalWidth>0),review:null};
  }
  const snapshot=(targets)=>{
    const counts={completeDecoded:0,completeZero:0,incomplete:0,connected:0,detached:0,lazy:0,eager:0,other:0};
    for(const img of targets){
      if(!img.complete)counts.incomplete++;
      else if(img.naturalWidth>0)counts.completeDecoded++;
      else counts.completeZero++;
      if(img.isConnected)counts.connected++;else counts.detached++;
      if(img.loading==='lazy')counts.lazy++;else if(img.loading==='eager')counts.eager++;else counts.other++;
    }
    return counts;
  };
  const initial=snapshot(images);
  // Exactly one decode per ORIGINAL image. Pass original promises directly
  // to the same allSettled/deadline race; passive handlers are NOT awaited.
  const states=images.map(()=>0);
  const promises=images.map(img=>img.decode());
  promises.forEach((promise,i)=>{void promise.then(()=>{states[i]=1;},()=>{states[i]=2;});});
  // allSettled may resolve early after a rejected decode, even while a
  // lazy image's real request is incomplete. Keep the SAME deadline,
  // original targets and single decode per image. Only observe actual
  // load/error events; never initiate another read or change loading.
  const settled=Promise.allSettled(promises);
  const deadline=new Promise(resolve=>setTimeout(()=>resolve('deadline'),5000));
  const first=await Promise.race([settled,deadline]);
  if(first!=='deadline'&&!images.every(img=>img.complete&&img.naturalWidth>0)){
    let changed;
    const observed=new Promise(resolve=>{
      changed=()=>{if(images.every(img=>img.complete&&img.naturalWidth>0))resolve(null);};
      for(const img of images){img.addEventListener('load',changed);img.addEventListener('error',changed);}
      changed(); // Avoid missing readiness between the first race and installation.
    });
    try{await Promise.race([observed,deadline]);}
    finally{for(const img of images){img.removeEventListener('load',changed);img.removeEventListener('error',changed);}}
  }
  const ready=images.every(img=>img.complete&&img.naturalWidth>0);
  if(ready)return {ready,review:null};
  const final=snapshot(images);
  const decode={fulfilled:states.filter(v=>v===1).length,rejected:states.filter(v=>v===2).length,pending:states.filter(v=>v===0).length};
  const current=Array.from(document.images).filter(inViewport),originals=new Set(images);
  const retainedViewportCount=current.filter(img=>originals.has(img)).length;
  const review={targetCount:images.length,initial,final,decode,
    currentViewportCount:current.length,newViewportCount:current.length-retainedViewportCount,retainedViewportCount,
    visibleFallbackCount:Array.from(document.querySelectorAll('.media-unavailable')).filter(inViewport).length};
  return {ready,review};
}
