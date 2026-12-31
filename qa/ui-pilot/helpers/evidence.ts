import { test, type Browser, type Page, type Locator } from '@playwright/test';
import AxeBuilder from '@axe-core/playwright';
import { createHash } from 'node:crypto';
import { mkdir, readFile, realpath, stat, writeFile } from 'node:fs/promises';
import path from 'node:path';
import { PNG } from 'pngjs';
import pixelmatch from 'pixelmatch';

type Status = 'PASS_SCOPED' | 'FAIL' | 'UNTESTED' | 'FIXTURE_BLOCKED';
type Visual = 'PARTIAL' | 'UNTESTED' | 'FIXTURE_BLOCKED';
type Box = { x:number; y:number; width:number; height:number };
export type PilotCase = {
  id:string; lane:'storefront'|'account'|'content-admin'; node:string; srs:string;
  native:{width:number;height:number}; viewport:{width:number;height:number};
  scope:'page'|'panel'; fixture:string;
};
type Check = {name:string;passed:boolean;observed:boolean|number|null;scope:'ui'|'direct-api';blockedExternal:number;blockedMutation:number};
type Evidence = {
  schema:number; caseId:string; lane:string; candidateSha:string; candidateTree:string;
  referenceTree:string; nodeId:string; srs:string; fixture:string;
  browser?:{name:'chromium';version:string};
  functional:Status; visual:Visual; accessibility:Status;
  viewport:{width:number;height:number;deviceScaleFactor:number};
  capture:{scope:string;width:number;height:number;box:Box|null;sha256:string}|null;
  reference:{path:string;sha256:string;renderSha256:string;width:number;height:number;format:'SVG_DERIVED_PNG'}|null;
  comparison:{changedPixels:number;totalPixels:number;ratio:number;threshold:number;dimensionsMatch:boolean;autoWithinThreshold:boolean}|null;
  checks:Check[]; axe:{id:string;impact:string|null;nodeCount:number}[];
  network:{blockedExternal:number;blockedMutation:number}; blockReason:string|null;
};
export type PilotContext = {
  page:Page;
  check:(name:string,passed:boolean,observed?:boolean|number|null)=>boolean;
  checkApi:(name:string,passed:boolean,observed?:boolean|number|null)=>boolean;
  visible:(name:string,locator:Locator)=>Promise<boolean>;
  block:(reason:string)=>never;
  allowSelection:(product:unknown,variant:unknown)=>boolean;
  allowResolveDimensions:(dimensions:unknown)=>boolean;
};
type CaptureTarget = {panel?:Locator; afterCapture?:()=>Promise<void>};
class FixtureBlocked extends Error {}
const output=path.resolve(process.cwd(),'test-results/pilot');
const designRoot=path.resolve(process.cwd(),'../../figma');
const productOrigin='http://127.0.0.1:4173';
const sha=(buf:Buffer)=>createHash('sha256').update(buf).digest('hex');
const MAX_REFERENCE_BYTES=40*1024*1024;
const MAX_PIXELS=16_000_000;
const MAX_CASE_BYTES=5*1024*1024;
const artifactBytes=new Map<string,number>();
const THRESHOLD=0.1;
const REVIEW_RATIO=0.001;
const isHex=(s:unknown)=>typeof s==='string'&&/^[0-9a-f]{40}$/.test(s);
const imageName=(c:PilotCase,kind:string)=>path.join(output,c.id+'.'+kind+'.png');
async function savePng(c:PilotCase,kind:string,bytes:Buffer):Promise<boolean>{
  const consumed=artifactBytes.get(c.id)??0;
  if(consumed+bytes.byteLength>MAX_CASE_BYTES)return false;
  await writeFile(imageName(c,kind),bytes);artifactBytes.set(c.id,consumed+bytes.byteLength);return true;
}

function initial(c:PilotCase):Evidence{
  const candidateSha=process.env.PILOT_CANDIDATE_SHA;
  const candidateTree=process.env.PILOT_CANDIDATE_TREE;
  const referenceTree=process.env.PILOT_REF_TREE;
  if(!isHex(candidateSha)||!isHex(candidateTree)||!isHex(referenceTree))throw Error('Missing verified pilot commit/tree identity');
  if(!/^[a-z0-9-]+$/.test(c.id)||!/^\d+:\d+$/.test(c.node))throw Error('Invalid static case identity');
  return {schema:1,caseId:c.id,lane:c.lane,candidateSha:candidateSha!,candidateTree:candidateTree!,referenceTree:referenceTree!,
    nodeId:c.node,srs:c.srs,fixture:c.fixture,functional:'UNTESTED',visual:'UNTESTED',accessibility:'UNTESTED',
    viewport:{...c.viewport,deviceScaleFactor:1},capture:null,reference:null,comparison:null,checks:[],axe:[],
    network:{blockedExternal:0,blockedMutation:0},blockReason:null};
}
async function saveEvidence(c:PilotCase,e:Evidence){
  await mkdir(output,{recursive:true});
  await writeFile(path.join(output,c.id+'.evidence.json'),JSON.stringify(e,null,2)+'\n');
}
export async function recordBlocked(c:PilotCase,reason:string){
  const e=initial(c);
  e.functional=e.accessibility='FIXTURE_BLOCKED';e.visual='FIXTURE_BLOCKED';e.blockReason=reason;
  await saveEvidence(c,e);
  test.skip(true,reason);
}

/** Original exported SVG only. No network fetch, script, foreign content or external references.
 * An unsupported or very large reference is blocked, not replaced with app pixels. */
function selfContainedSvg(svg:string):boolean{
  if(!/<svg(?:\s|>)/i.test(svg)||/<!DOCTYPE|<!ENTITY|<\s*(?:script|foreignObject|iframe|object|embed)\b|(?:\s)on[a-z]+\s*=|@import/i.test(svg))return false;
  const allowed=(value:string)=>value.startsWith('#')||/^data:image\/(?:png|jpeg|jpg|webp|gif);base64,/i.test(value);
  for(const match of svg.matchAll(/(?:\b(?:href|src))\s*=\s*["']([^"']*)["']/gi))if(!allowed(match[1].trim()))return false;
  for(const match of svg.matchAll(/url\(\s*(['"]?)(.*?)\1\s*\)/gi))if(!allowed(match[2].trim()))return false;
  return true;
}
type ManifestNode={id:string;category:string;status:string;format:string;outputPath:string;bounds:{width:number;height:number}};
let manifestPromise:Promise<{nodes:ManifestNode[]}>|undefined;
async function renderReference(browser:Browser,c:PilotCase,e:Evidence):Promise<Buffer|undefined>{
  try{
    const manifest=await (manifestPromise??=readFile(path.join(designRoot,'meta/manifest.json'),'utf8').then(JSON.parse));
    const node=manifest.nodes.find(item=>item.id===c.node);
    if(!node||!['screen','state'].includes(node.category)||node.status!=='exported'||node.format!=='SVG'||
      node.bounds.width!==c.native.width||node.bounds.height!==c.native.height||!node.outputPath.endsWith('.svg'))return;
    const root=await realpath(designRoot);
    const input=await realpath(path.join(root,node.outputPath));
    if(!input.startsWith(root+path.sep))return;
    const meta=await stat(input);
    if(!meta.isFile()||meta.size>MAX_REFERENCE_BYTES||c.native.width*c.native.height>MAX_PIXELS)return;
    const bytes=await readFile(input);
    if(!selfContainedSvg(bytes.toString('utf8')))return;
    const ref=await browser.newContext({viewport:c.native,deviceScaleFactor:1,offline:true,serviceWorkers:'block'});
    try{
      await ref.route('**/*',route=>route.request().url().startsWith('data:')?route.continue():route.abort());
      const p=await ref.newPage();
      await p.setContent('<!doctype html><html><head><meta charset="utf-8"><meta http-equiv="Content-Security-Policy" content="default-src \'none\'; img-src data:; style-src \'unsafe-inline\'"></head><body style="margin:0;background:white"><img alt="" style="display:block" src="data:image/svg+xml;base64,'+bytes.toString('base64')+'"></body></html>',{waitUntil:'load',timeout:60000});
      const size=await p.locator('img').evaluate(async element=>{
        const image=element as HTMLImageElement;await image.decode();return {width:image.naturalWidth,height:image.naturalHeight};
      });
      if(size.width!==c.native.width||size.height!==c.native.height)return;
      const raster=await p.screenshot({type:'png',scale:'css',animations:'disabled',caret:'hide'});
      const png=PNG.sync.read(raster);
      if(png.width!==size.width||png.height!==size.height)return;
      if(!await savePng(c,'reference',raster))return;
      e.reference={path:'figma/'+node.outputPath,sha256:sha(bytes),renderSha256:sha(raster),width:png.width,height:png.height,format:'SVG_DERIVED_PNG'};
      return raster;
    }finally{await ref.close();}
  }catch{return;}
}
function padded(png:PNG,width:number,height:number){
  const out=new PNG({width,height});out.data.fill(255);
  // Preserve original pixel coordinates and dimensions; no resizing.
  PNG.bitblt(png,out,0,0,png.width,png.height,0,0);return out;
}
async function compare(c:PilotCase,e:Evidence,actual:Buffer,expected:Buffer){
  const a=PNG.sync.read(actual),b=PNG.sync.read(expected);
  const width=Math.max(a.width,b.width),height=Math.max(a.height,b.height);
  if(width*height>MAX_PIXELS){e.visual='FIXTURE_BLOCKED';e.blockReason='CAPTURE_SIZE_LIMIT';return;}
  const dimensionsMatch=a.width===b.width&&a.height===b.height;
  const lhs=dimensionsMatch?a:padded(a,width,height),rhs=dimensionsMatch?b:padded(b,width,height);
  const diff=new PNG({width,height});
  const changedPixels=pixelmatch(rhs.data,lhs.data,diff.data,width,height,{threshold:THRESHOLD,includeAA:false});
  const totalPixels=width*height,ratio=changedPixels/totalPixels;
  if(!await savePng(c,'diff',PNG.sync.write(diff))){e.visual='FIXTURE_BLOCKED';e.blockReason='ARTIFACT_BUDGET';return;}
  e.comparison={changedPixels,totalPixels,ratio,threshold:THRESHOLD,dimensionsMatch,
    autoWithinThreshold:dimensionsMatch&&ratio<=REVIEW_RATIO};
  // Always requires independent human acceptance of same fixture, visual differences and content.
  e.visual='PARTIAL';
}
async function capture(c:PilotCase,e:Evidence,page:Page,panel?:Locator):Promise<Buffer|undefined>{
  try{
    let box:Box|null=null,scope:string='page',take:()=>Promise<Buffer>;
    if(c.scope==='panel'&&panel&&await panel.isVisible()){
      await panel.scrollIntoViewIfNeeded();
      box=await panel.boundingBox();
      if(!box||box.width*box.height>MAX_PIXELS)return;
      take=()=>panel.screenshot({type:'png',scale:'css',animations:'disabled',caret:'hide',timeout:20000});scope='panel';
    }else{
      const size=await page.evaluate(()=>({width:document.documentElement.scrollWidth,height:document.documentElement.scrollHeight}));
      if(size.width*size.height>MAX_PIXELS)return;
      take=()=>page.screenshot({type:'png',fullPage:true,scale:'css',animations:'disabled',caret:'hide',timeout:20000});
      if(c.scope==='panel')scope='page-fallback';
    }
    let actual=await take(),stable=false;
    // Bound natural capture stabilization; no DOM modification or fixture fabrication.
    for(let attempt=0;attempt<2;attempt++){
      const next=await take();stable=sha(next)===sha(actual);actual=next;if(stable)break;
    }
    if(!stable)e.blockReason??='UNSTABLE_CAPTURE';
    if(scope==='panel'&&panel){
      const finalBox=await panel.boundingBox();
      if(!finalBox||finalBox.width*finalBox.height>MAX_PIXELS)return;
      if(box&&(['x','y','width','height'] as const).some(k=>Math.abs(finalBox[k]-box![k])>1))e.blockReason??='PANEL_BOUNDS_CHANGED';
      box=finalBox;
    }
    const png=PNG.sync.read(actual);
    if(png.width*png.height>MAX_PIXELS)return;
    if(!await savePng(c,'actual',actual))return;
    e.capture={scope,width:png.width,height:png.height,box,sha256:sha(actual)};
    return actual;
  }catch{return;}
}

/** The isolated product may perform three documented read-like POSTs while rendering.
 * Restrict them to the exact synthetic seed identities and previously observed public ready
 * variants/default selection; all other methods/targets/bodies remain blocked. */
const syntheticProducts=new Set(['moc','noma','cella']);
const identifier=(v:unknown):v is string=>typeof v==='string'&&/^[a-zA-Z0-9_-]{1,90}$/.test(v);
function object(v:unknown):v is Record<string,unknown>{return !!v&&typeof v==='object'&&!Array.isArray(v);}
function exactKeys(v:unknown,keys:string[]):v is Record<string,unknown>{
  return object(v)&&Object.keys(v).length===keys.length&&keys.every(k=>Object.hasOwn(v,k));
}
function canonicalJson(v:unknown):string{
  if(object(v))return '{'+Object.keys(v).sort().map(k=>JSON.stringify(k)+':'+canonicalJson(v[k])).join(',')+'}';
  if(Array.isArray(v))return '['+v.map(canonicalJson).join(',')+']';
  return JSON.stringify(v)??'null';
}
function validDimension(v:unknown):boolean{
  if(typeof v==='string')return v.length>0&&v.length<=120;
  if(typeof v==='boolean')return true;
  return exactKeys(v,['amount','unit'])&&typeof v.amount==='number'&&Number.isFinite(v.amount)&&
    v.amount>=0&&(v.unit==='mm'||v.unit==='cm');
}
async function enforceReadOnly(page:Page,e:Evidence){
  const selections=new Map<string,Set<string>>();
  const dimensions=new Set(['{}']);
  function allowSelection(product:unknown,variant:unknown):boolean{
    if(typeof product!=='string'||!syntheticProducts.has(product)||!identifier(variant))return false;
    const set=selections.get(product)??new Set<string>();set.add(variant);selections.set(product,set);return true;
  }
  function allowResolveDimensions(value:unknown):boolean{
    if(!object(value)||Object.keys(value).length>12||!Object.entries(value).every(([k,v])=>identifier(k)&&validDimension(v)))return false;
    dimensions.add(canonicalJson(value));return true;
  }
  function approvedPair(product:unknown,variant:unknown){
    return typeof product==='string'&&identifier(variant)&&selections.get(product)?.has(variant)===true;
  }
  function approvedReadPost(pathname:string,body:unknown):boolean{
    if(pathname==='/api/v1/promotions/catalog-prices'){
      return exactKeys(body,['items'])&&Array.isArray(body.items)&&body.items.length>=1&&body.items.length<=12&&
        body.items.every(item=>exactKeys(item,['product_id','variant_id'])&&approvedPair(item.product_id,item.variant_id))&&
        new Set(body.items.map(item=>JSON.stringify([item.product_id,item.variant_id]))).size===body.items.length;
    }
    if(pathname==='/api/v1/cart/eligibility'){
      return exactKeys(body,['product_id','variant_id','requested_qty'])&&
        approvedPair(body.product_id,body.variant_id)&&body.requested_qty===1;
    }
    if(pathname==='/api/v1/catalog/products/moc/resolve'){
      return selections.has('moc')&&exactKeys(body,['dimensions'])&&object(body.dimensions)&&
        dimensions.has(canonicalJson(body.dimensions));
    }
    return false;
  }
  await page.context().route('**/*',async route=>{
    const r=route.request(),u=new URL(r.url());
    if(u.protocol==='data:'||u.protocol==='about:')return route.continue();
    if(u.origin!==productOrigin){e.network.blockedExternal++;return route.abort();}
    const method=r.method();
    if(['GET','HEAD','OPTIONS'].includes(method))return route.continue();
    if(method==='POST'&&!u.search&&!u.hash){
      let body:unknown;
      try{
        const raw=r.postData();
        if(raw&&raw.length<=8192&&/^application\/json(?:\s*;|$)/i.test(r.headers()['content-type']??''))body=JSON.parse(raw);
      }catch{/* fail closed */}
      if(approvedReadPost(u.pathname,body))return route.continue();
    }
    e.network.blockedMutation++;return route.abort();
  });
  return {allowSelection,allowResolveDimensions};
}
export async function runPilot(c:PilotCase,page:Page,browser:Browser,exercise:(ctx:PilotContext)=>Promise<CaptureTarget|void>){
  const e=initial(c);e.browser={name:'chromium',version:browser.version()};
  await mkdir(output,{recursive:true});
  await page.setViewportSize(c.viewport);
  const readScope=await enforceReadOnly(page,e);
  const record=(scope:Check['scope'],name:string,passed:boolean,observed:boolean|number|null=null)=>{
    e.checks.push({name,passed,observed,scope,blockedExternal:e.network.blockedExternal,blockedMutation:e.network.blockedMutation});return passed;
  };
  const check=(name:string,passed:boolean,observed:boolean|number|null=null)=>record('ui',name,passed,observed);
  // The explicitly issued public GET is a separate observation, not a guard-altered browser render.
  const checkApi=(name:string,passed:boolean,observed:boolean|number|null=null)=>record('direct-api',name,passed,observed);
  const hasIndependentFailure=()=>e.checks.some(result=>!result.passed&&
    (result.scope==='direct-api'||(result.blockedExternal===0&&result.blockedMutation===0)));
  const guardAffected=()=>e.network.blockedExternal>0||e.network.blockedMutation>0;
  const visible=async(name:string,locator:Locator)=>{
    try{await locator.waitFor({state:'visible',timeout:12000});return check(name,true,true);}
    catch{return check(name,false,false);}
  };
  const block=(reason:string):never=>{throw new FixtureBlocked(reason);};
  let target:CaptureTarget|undefined;
  try{
    target=(await exercise({page,check,checkApi,visible,block,...readScope}))||undefined;
    const imagesReady=await page.evaluate(async()=>{
      await document.fonts.ready;
      const images=Array.from(document.images).filter(img=>{
        const box=img.getBoundingClientRect();return box.width>0&&box.height>0&&box.bottom>0&&box.top<innerHeight;
      });
      await Promise.race([Promise.allSettled(images.map(img=>img.decode())),new Promise(resolve=>setTimeout(resolve,5000))]);
      return images.every(img=>img.complete&&img.naturalWidth>0);
    });
    if(!imagesReady&&e.network.blockedExternal)e.blockReason??='EXTERNAL_ASSET_BLOCKED';
    else check('viewport-images-decoded',imagesReady);
    const width=await page.evaluate(()=>document.documentElement.scrollWidth);
    check('document-horizontal-reflow',width<=c.viewport.width+1,width);
    try{
      const scan=await new AxeBuilder({page}).withTags(['wcag2a','wcag2aa','wcag21a','wcag21aa','wcag22aa']).analyze();
      e.axe=scan.violations.map(v=>({id:v.id,impact:v.impact??null,nodeCount:v.nodes.length}));
      e.accessibility=guardAffected()?'UNTESTED':e.axe.length?'FAIL':'PASS_SCOPED';
    }catch{e.accessibility='UNTESTED';}
    const actual=await capture(c,e,page,target?.panel);
    const expected=actual&&!e.blockReason&&!e.network.blockedExternal&&!e.network.blockedMutation&&e.capture?.scope===c.scope?await renderReference(browser,c,e):undefined;
    if(actual&&expected)await compare(c,e,actual,expected);
    else {e.visual='FIXTURE_BLOCKED';e.blockReason??='REFERENCE_OR_CAPTURE_UNAVAILABLE';}
    await target?.afterCapture?.();
    e.functional=hasIndependentFailure()?'FAIL':guardAffected()||!e.checks.length?'UNTESTED':'PASS_SCOPED';
    if(guardAffected()){
      e.visual='FIXTURE_BLOCKED';
      e.blockReason=e.network.blockedMutation?'OUT_OF_SCOPE_REQUEST_BLOCKED':'EXTERNAL_ASSET_BLOCKED';
    }
  }catch(err){
    if(err instanceof FixtureBlocked){
      const observedFailure=hasIndependentFailure();
      e.functional=observedFailure?'FAIL':guardAffected()?'UNTESTED':'FIXTURE_BLOCKED';e.visual=e.accessibility='FIXTURE_BLOCKED';
      e.blockReason=guardAffected()?(e.network.blockedMutation?'OUT_OF_SCOPE_REQUEST_BLOCKED':'EXTERNAL_ASSET_BLOCKED'):err.message;
      await saveEvidence(c,e);
      if(observedFailure)throw Error('Independent observed functional check failed before missing fixture: '+c.id);
      test.skip(true,e.blockReason);return;
    }
    const observedFailure=hasIndependentFailure();
    // A harness exception without an independently observed failed check is not a product defect.
    e.functional=observedFailure?'FAIL':'UNTESTED';
    e.blockReason=e.network.blockedMutation?'OUT_OF_SCOPE_REQUEST_BLOCKED':e.network.blockedExternal?'EXTERNAL_ASSET_BLOCKED':'PILOT_EXPECTED_STATE_NOT_REACHED';
    // Do not upload DOM, request bodies, console or any raw exception (which may include unrelated data).
    if(page.url().startsWith(productOrigin+'/'))await capture(c,e,page,target?.panel);
  }
  await saveEvidence(c,e);
  if(e.functional!=='PASS_SCOPED'||e.accessibility==='FAIL')throw Error('Pilot scoped functional/a11y evidence requires review: '+c.id);
}
