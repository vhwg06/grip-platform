// Diagnostics are enums derived from actual Playwright messages or failed steps.
// Never return/log the message, stack, URL, call arguments, headers or error value.
// In particular a short duration does not establish why a browser test failed.
const phases = Object.freeze({
  SANDBOX_POLICY_DENIED:'browser-launch',
  BROWSER_LAUNCH_PERMISSION_DENIED:'browser-launch',
  BROWSER_EXECUTABLE_UNAVAILABLE:'browser-launch',
  BROWSER_DEPENDENCY_UNAVAILABLE:'browser-launch',
  BROWSER_LAUNCH_ERROR:'browser-launch',
  BROWSER_CONTEXT_ERROR:'fixture-or-page',
  PAGE_CREATION_OR_SETUP_ERROR:'fixture-or-page',
  NAVIGATION_ERROR:'navigation',
  PAGE_INTERACTION_ERROR:'page-interaction',
  PLAYWRIGHT_API_STEP_ERROR:'unknown',
  EXPECTATION_ERROR:'assertion',
  FIXTURE_BROWSER_SETUP_ERROR:'fixture-init',
  FIXTURE_CONTEXT_SETUP_ERROR:'fixture-init',
  FIXTURE_PAGE_SETUP_ERROR:'fixture-init',
  FIXTURE_SETUP_ERROR:'fixture-init',
  FIXTURE_TEARDOWN_ERROR:'fixture-teardown',
  FIXTURE_STEP_ERROR:'fixture',
  HOOK_ERROR:'harness',
  HARNESS_IDENTITY_ERROR:'harness',
  HARNESS_MODULE_LOAD_ERROR:'harness',
  HARNESS_EVIDENCE_REVIEW:'harness',
  TEST_TIMEOUT_REPORTED:'unknown',
  TEST_INTERRUPTED:'unknown',
  OTHER_REPORTED_ERROR:'unknown',
  NO_REPORTED_ERROR_DETAIL:'unknown',
});
const signals = new Set(['error-message','step-error-message','failed-step','result-status']);
const MAX_DIAGNOSTICS = 24;

function diagnostic(category, signal) {
  return {category,phase:phases[category],signal};
}
export function validDiagnostic(value) {
  return value !== null && typeof value==='object' && !Array.isArray(value) &&
    Object.keys(value).sort().join(',')==='category,phase,signal' &&
    typeof value.category==='string' && typeof value.phase==='string' && typeof value.signal==='string' &&
    Object.hasOwn(phases,value.category) && value.phase===phases[value.category] && signals.has(value.signal);
}
export function mergeDiagnostics(existing, incoming) {
  const result=[];
  const seen=new Set();
  for(const item of [...existing,...incoming]) {
    if(!validDiagnostic(item)) continue;
    const key=item.category+'|'+item.signal;
    if(seen.has(key))continue;
    if(result.length===MAX_DIAGNOSTICS)break;
    seen.add(key);
    // Copy only the three enumerated fields, never any originating error object.
    result.push(diagnostic(item.category,item.signal));
  }
  return result;
}

function messageCategory(message) {
  if(typeof message!=='string'||!message.trim())return null;
  // A bounded inspection of the actual message, not matched fragments or stack.
  const s=message.slice(0,32768);
  const launch=/\bbrowserType\.launch(?:PersistentContext)?\b|\bchromium\.launch\b|\bbrowser\.launch\b|failed to launch (?:chromium|browser)/i.test(s);
  // Attribute sandbox denial only to explicit sandbox/namespace policy wording.
  if(launch && (/no usable sandbox/i.test(s) ||
    /\b(?:sandbox (?:initialization|setup|creation|namespace|policy)|setuid sandbox|SUID sandbox|namespace sandbox|sandboxing)\b[^\n]{0,120}(?:operation not permitted|permission denied|access denied|not supported|disabled by policy)/i.test(s) ||
    /failed to move to new namespace[^\n]{0,180}(?:operation not permitted|permission denied)/i.test(s)))return 'SANDBOX_POLICY_DENIED';
  if(launch && /(?:operation not permitted|permission denied|access denied|\bEACCES\b|\bEPERM\b)/i.test(s))return 'BROWSER_LAUNCH_PERMISSION_DENIED';
  if(launch && /executable (?:doesn't|does not) exist|browser executable (?:not found|is missing)/i.test(s))return 'BROWSER_EXECUTABLE_UNAVAILABLE';
  if((launch || /host system is missing dependencies to run browsers/i.test(s)) &&
    /missing dependencies to run browsers|error while loading shared libraries/i.test(s))return 'BROWSER_DEPENDENCY_UNAVAILABLE';
  if(launch)return 'BROWSER_LAUNCH_ERROR';
  if(/\bbrowser\.newContext\s*:/i.test(s))return 'BROWSER_CONTEXT_ERROR';
  if(/\b(?:browserContext\.newPage|browser\.newPage|page\.setViewportSize|browserContext\.route)\s*:/i.test(s))return 'PAGE_CREATION_OR_SETUP_ERROR';
  if(/\bpage\.(?:goto|reload|goBack|goForward)\s*:/i.test(s))return 'NAVIGATION_ERROR';
  if(/\b(?:locator\.(?:click|fill|press|waitFor|evaluate|screenshot)|page\.(?:click|evaluate|screenshot|waitForURL))\s*:/i.test(s))return 'PAGE_INTERACTION_ERROR';
  if(/(?:^|\n)(?:Error:\s*)?expect\([^\n]*\)\.|(?:^|\n)AssertionError\b/i.test(s))return 'EXPECTATION_ERROR';
  if(/(?:^|\n)(?:Error:\s*)?(?:Missing verified pilot commit\/tree identity|Invalid static case identity)/.test(s))return 'HARNESS_IDENTITY_ERROR';
  if(/(?:^|\n)(?:Error:\s*)?(?:Cannot find module|Cannot find package|ERR_MODULE_NOT_FOUND)/.test(s))return 'HARNESS_MODULE_LOAD_ERROR';
  if(/(?:^|\n)(?:Error:\s*)?(?:Pilot scoped functional\/a11y evidence requires review|Independent observed functional check failed before missing fixture)/.test(s))return 'HARNESS_EVIDENCE_REVIEW';
  if(/\b(?:Test timeout of \d+ms exceeded|Timeout \d+ms exceeded|test timed out)\b/i.test(s))return 'TEST_TIMEOUT_REPORTED';
  return null;
}

export function diagnoseReportedError(error, signal='error-message') {
  const observed=[];
  let hasMessage=false,current=error;
  // TestError.cause is also an observed error; never serialize it.
  for(let depth=0;current&&depth<3;depth++,current=current.cause) {
    if(typeof current.message==='string'&&current.message.trim()) {
      hasMessage=true;
      const category=messageCategory(current.message);
      if(category)observed.push(diagnostic(category,signal));
    }
  }
  if(observed.length)return mergeDiagnostics([],observed);
  return [diagnostic(hasMessage?'OTHER_REPORTED_ERROR':'NO_REPORTED_ERROR_DETAIL',signal)];
}

function failedStepDiagnostics(steps) {
  let result=[],remaining=250;
  function visit(step,hookPhase,depth) {
    if(!step||depth>16||remaining--<=0)return;
    // The Playwright hook/fixture titles below are exact framework labels;
    // arbitrary step titles and params never leave this function.
    const phase=step.category==='hook'&&step.title==='Before Hooks'?'setup':
      step.category==='hook'&&step.title==='After Hooks'?'teardown':hookPhase;
    if(step.error){
      let category;
      if(step.category==='fixture'){
        if(phase==='setup')category=step.title==='Fixture "browser"'?'FIXTURE_BROWSER_SETUP_ERROR':
          step.title==='Fixture "context"'?'FIXTURE_CONTEXT_SETUP_ERROR':
            step.title==='Fixture "page"'?'FIXTURE_PAGE_SETUP_ERROR':'FIXTURE_SETUP_ERROR';
        else category=phase==='teardown'?'FIXTURE_TEARDOWN_ERROR':'FIXTURE_STEP_ERROR';
      }else if(step.category==='expect')category='EXPECTATION_ERROR';
      else if(step.category==='pw:api')category='PLAYWRIGHT_API_STEP_ERROR';
      else if(step.category==='hook')category='HOOK_ERROR';
      if(category)result=mergeDiagnostics(result,[diagnostic(category,'failed-step')]);
      // Report only a specific observed message match, not redundant unknowns per step.
      const detail=diagnoseReportedError(step.error,'step-error-message').filter(d=>!['OTHER_REPORTED_ERROR','NO_REPORTED_ERROR_DETAIL'].includes(d.category));
      result=mergeDiagnostics(result,detail);
    }
    for(const child of Array.isArray(step.steps)?step.steps:[])visit(child,phase,depth+1);
  }
  for(const step of Array.isArray(steps)?steps:[])visit(step,null,0);
  return result;
}

export function diagnoseTestResult(result) {
  const errors=Array.isArray(result?.errors)&&result.errors.length?result.errors:(result?.error?[result.error]:[]);
  let diagnostics=[];
  if(['failed','timedOut','interrupted'].includes(result?.status)) {
    for(const error of errors.slice(0,24))diagnostics=mergeDiagnostics(diagnostics,diagnoseReportedError(error));
    diagnostics=mergeDiagnostics(diagnostics,failedStepDiagnostics(result.steps));
    if(result.status==='timedOut')diagnostics=mergeDiagnostics(diagnostics,[diagnostic('TEST_TIMEOUT_REPORTED','result-status')]);
    if(result.status==='interrupted')diagnostics=mergeDiagnostics(diagnostics,[diagnostic('TEST_INTERRUPTED','result-status')]);
    if(!diagnostics.length)diagnostics=[diagnostic('NO_REPORTED_ERROR_DETAIL','result-status')];
  }
  return {reportedErrorCount:errors.length,diagnostics};
}

// Failure-only image-readiness cohorts. This is a pure allowlisting projector:
// reject malformed, unreconciled or guarded observations; never serialize a
// URL, DOM identity, response body, error or arbitrary caller-provided key.
const ideasLoadedCases = new Set(['public-ideas-loaded-desktop','public-ideas-loaded-mobile']);
export const isIdeasLoadedCase = caseId=>ideasLoadedCases.has(caseId);
const IMAGE_REVIEW_MAX = 9999;
const boundedImageCount = n=>Number.isSafeInteger(n)&&n>=0&&n<=IMAGE_REVIEW_MAX;
const imageRecord = value=>value!==null&&typeof value==='object'&&!Array.isArray(value);
const exactImageKeys = (value,keys)=>imageRecord(value)&&Object.keys(value).length===keys.length&&keys.every(k=>Object.hasOwn(value,k));
function imageCounts(value,keys){
  if(!exactImageKeys(value,keys)||!keys.every(k=>boundedImageCount(value[k])))return undefined;
  return Object.fromEntries(keys.map(k=>[k,value[k]]));
}
const imageSnapshotKeys=['completeDecoded','completeZero','incomplete','connected','detached','lazy','eager','other'];
const imageDecodeKeys=['fulfilled','rejected','pending'];
const imageNetworkKeys=['started','status2xx','status3xx','status4xx','status5xx','statusOther','finished','failed'];
function imageSnapshot(value,total){
  const c=imageCounts(value,imageSnapshotKeys);
  return c&&c.completeDecoded+c.completeZero+c.incomplete===total&&c.connected+c.detached===total&&
    c.lazy+c.eager+c.other===total?c:undefined;
}
function imageNetworkCohort(value){
  const c=imageCounts(value,imageNetworkKeys);
  return c&&c.status2xx+c.status3xx+c.status4xx+c.status5xx+c.statusOther<=c.started&&
    c.finished+c.failed<=c.started?c:undefined;
}
export function projectIdeasImageReadinessReview(evidence){
  if(!imageRecord(evidence)||evidence.schema!==1||!isIdeasLoadedCase(evidence.caseId)||
    evidence.functional!=='FAIL'||evidence.network?.blockedExternal!==0||evidence.network?.blockedMutation!==0||
    !Array.isArray(evidence.checks)||evidence.checks.length>60)return undefined;
  const checks=evidence.checks.filter(c=>imageRecord(c)&&c.name==='viewport-images-decoded');
  if(checks.length!==1||checks[0].scope!=='ui'||checks[0].passed!==false||checks[0].observed!==null||
    checks[0].blockedExternal!==0||checks[0].blockedMutation!==0)return undefined;
  const r=evidence.imageReadinessReview;
  const countKeys=['targetCount','currentViewportCount','newViewportCount','retainedViewportCount','visibleFallbackCount'];
  if(!exactImageKeys(r,[...countKeys,'initial','final','decode','network'])||!countKeys.every(k=>boundedImageCount(r[k]))||
    r.targetCount===0||r.newViewportCount+r.retainedViewportCount!==r.currentViewportCount||
    r.retainedViewportCount>r.targetCount)return undefined;
  const initial=imageSnapshot(r.initial,r.targetCount),final=imageSnapshot(r.final,r.targetCount);
  const decode=imageCounts(r.decode,imageDecodeKeys);
  if(!initial||!final||final.completeDecoded===r.targetCount||!decode||
    decode.fulfilled+decode.rejected+decode.pending!==r.targetCount||!exactImageKeys(r.network,['all','fixtureAsset']))return undefined;
  const all=imageNetworkCohort(r.network.all),fixtureAsset=imageNetworkCohort(r.network.fixtureAsset);
  if(!all||!fixtureAsset||!imageNetworkKeys.every(k=>fixtureAsset[k]<=all[k]))return undefined;
  // Copy fixed, checked numeric fields only; do not pass through the input.
  return {targetCount:r.targetCount,initial,final,decode,currentViewportCount:r.currentViewportCount,
    newViewportCount:r.newViewportCount,retainedViewportCount:r.retainedViewportCount,
    visibleFallbackCount:r.visibleFallbackCount,network:{all,fixtureAsset}};
}
