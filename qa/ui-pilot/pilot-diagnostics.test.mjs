import test from 'node:test';
import assert from 'node:assert/strict';
import {mkdtempSync,mkdirSync,writeFileSync,rmSync,readFileSync} from 'node:fs';
import {join} from 'node:path';
import {tmpdir} from 'node:os';
import {fileURLToPath} from 'node:url';
import {spawnSync} from 'node:child_process';
import {diagnoseReportedError,diagnoseTestResult,mergeDiagnostics,validDiagnostic,projectIdeasImageReadinessReview,isIdeasLoadedCase} from './pilot-diagnostics.mjs';

const first=message=>diagnoseReportedError({message})[0];
const result=(status,errors=[],steps=[])=>({status,errors,steps,duration:0});
const has=(list,category,phase,signal)=>list.some(d=>d.category===category&&d.phase===phase&&d.signal===signal);

test('explicit browser sandbox or namespace denial is distinguished from other launch permission errors',()=>{
  assert.deepEqual(first('browserType.launch: browser closed\nNo usable sandbox!'),{
    category:'SANDBOX_POLICY_DENIED',phase:'browser-launch',signal:'error-message'
  });
  assert.equal(first('browserType.launch: Failed to move to new namespace: Operation not permitted').category,'SANDBOX_POLICY_DENIED');
  const ordinary=first('browserType.launch: EACCES while starting browser');
  assert.equal(ordinary.category,'BROWSER_LAUNCH_PERMISSION_DENIED');
  assert.equal(first('Operation not permitted').category,'OTHER_REPORTED_ERROR');
  assert.equal(first('browserType.launch: metadata mentions sandbox before unrelated permission denied').category,'BROWSER_LAUNCH_PERMISSION_DENIED');
});

test('explicit executable/dependency/launch messages retain different fixed categories',()=>{
  assert.equal(first("browserType.launch: Executable doesn't exist at synthetic-path").category,'BROWSER_EXECUTABLE_UNAVAILABLE');
  assert.equal(first('Host system is missing dependencies to run browsers').category,'BROWSER_DEPENDENCY_UNAVAILABLE');
  assert.equal(first('browserType.launch: Target closed').category,'BROWSER_LAUNCH_ERROR');
  assert.equal(first('browser.newContext: Target closed').category,'BROWSER_CONTEXT_ERROR');
  assert.equal(first('browserContext.newPage: Target closed').category,'PAGE_CREATION_OR_SETUP_ERROR');
});

test('failed fixture step phase is based on actual framework step/category, not guessed from duration',()=>{
  const observed=diagnoseTestResult(result('failed',[{message:'opaque failure'}],[
    {category:'hook',title:'Before Hooks',error:{message:'opaque failure'},steps:[
      {category:'fixture',title:'Fixture "browser"',error:{message:'opaque failure'},steps:[]}
    ]}
  ]));
  assert.equal(observed.reportedErrorCount,1);
  assert.ok(has(observed.diagnostics,'FIXTURE_BROWSER_SETUP_ERROR','fixture-init','failed-step'));
  const teardown=diagnoseTestResult(result('failed',[],[
    {category:'hook',title:'After Hooks',steps:[
      {category:'fixture',title:'Fixture "page"',error:{message:'opaque failure'}}
    ]}
  ]));
  assert.ok(has(teardown.diagnostics,'FIXTURE_TEARDOWN_ERROR','fixture-teardown','failed-step'));
  assert.ok(!teardown.diagnostics.some(d=>d.phase==='fixture-init'));
});

test('navigation and observed expect step are distinct from generic Playwright API step',()=>{
  assert.equal(first('page.goto: net::ERR_CONNECTION_REFUSED at synthetic-url').phase,'navigation');
  const steps=[{category:'expect',title:'arbitrary test title',error:{message:'opaque'}},
    {category:'pw:api',title:'arbitrary API call',error:{message:'opaque'}}];
  const {diagnostics}=diagnoseTestResult(result('failed',[],steps));
  assert.ok(has(diagnostics,'EXPECTATION_ERROR','assertion','failed-step'));
  assert.ok(has(diagnostics,'PLAYWRIGHT_API_STEP_ERROR','unknown','failed-step'));
});

test('zero duration and absent message are UNKNOWN, even when the test failed',()=>{
  assert.deepEqual(diagnoseTestResult(result('failed')),{
    reportedErrorCount:0,diagnostics:[{category:'NO_REPORTED_ERROR_DETAIL',phase:'unknown',signal:'result-status'}]
  });
  assert.equal(first('arbitrary unknown error').phase,'unknown');
  assert.equal(diagnoseReportedError({stack:'opaque only'})[0].category,'NO_REPORTED_ERROR_DETAIL');
  assert.equal(diagnoseTestResult(result('timedOut')).diagnostics[0].category,'TEST_TIMEOUT_REPORTED');
  assert.equal(diagnoseTestResult(result('interrupted')).diagnostics[0].category,'TEST_INTERRUPTED');
});

test('actual harness evidence-review error is not classified as an independent product assertion',()=>{
  assert.equal(first('Error: Pilot scoped functional/a11y evidence requires review: synthetic-case').category,'HARNESS_EVIDENCE_REVIEW');
  assert.equal(first('Error: Missing verified pilot commit/tree identity').category,'HARNESS_IDENTITY_ERROR');
  assert.equal(first('Error: Cannot find package synthetic-module').category,'HARNESS_MODULE_LOAD_ERROR');
});

test('only enum diagnostics survive nested messages, stacks, values or arbitrary step arguments',()=>{
  const marker='DUMMY_DO_NOT_EMIT_MARKER';
  const error={message:'browserType.launch: No usable sandbox! '+marker,stack:marker,value:marker,cause:{message:'opaque '+marker}};
  const {diagnostics}=diagnoseTestResult(result('failed',[error],[{category:'pw:api',title:marker,error,params:{synthetic:marker}}]));
  assert.ok(diagnostics.every(validDiagnostic));
  const serialized=JSON.stringify(diagnostics);
  assert.ok(!serialized.includes(marker));
  assert.ok(diagnostics.every(d=>Object.keys(d).sort().join(',')==='category,phase,signal'));
  assert.equal(validDiagnostic({...diagnostics[0],raw:marker}),false);
  assert.equal(validDiagnostic({...diagnostics[0],category:[diagnostics[0].category]}),false);
  assert.equal(validDiagnostic({category:'SANDBOX_POLICY_DENIED',phase:'unknown',signal:'error-message'}),false);
  assert.deepEqual(mergeDiagnostics(diagnostics,diagnostics),diagnostics);
});

test('passed and deliberately skipped statuses do not emit failure diagnostics',()=>{
  assert.deepEqual(diagnoseTestResult(result('passed')),{reportedErrorCount:0,diagnostics:[]});
  assert.deepEqual(diagnoseTestResult(result('skipped')),{reportedErrorCount:0,diagnostics:[]});
});


// Execute the actual public-artifact validator against an isolated synthetic
// summary only. No browser, app, network, CI run, real data, or upload.
const candidate='a'.repeat(40),tree='b'.repeat(40),figma='c'.repeat(40);
const validator=fileURLToPath(new URL('./validate-artifacts.mjs',import.meta.url));
const safeObserved={category:'BROWSER_LAUNCH_ERROR',phase:'browser-launch',signal:'error-message'};
const summary=()=>({
  candidateSha:candidate,candidateTree:tree,figmaTree:figma,outcome:'failed',planned:18,completed:1,
  runnerErrors:1,runnerDiagnostics:[safeObserved],counts:{failed:1},
  results:[{title:'browse-loaded-desktop',status:'failed',expectedStatus:'passed',durationMs:0,reportedErrorCount:1,diagnostics:[safeObserved]}],
  limitation:'Synthetic summary fixture; no product observation.',
});
function runValidator(value,entry){
  const fixture=mkdtempSync(join(tmpdir(),'grip-pilot-diag-test-'));
  try{
    const directory=join(fixture,'test-results','pilot');
    mkdirSync(directory,{recursive:true});
    writeFileSync(join(directory,'runner-summary.json'),JSON.stringify(value));
    if(entry)writeFileSync(join(directory,entry.caseId+'.evidence.json'),JSON.stringify(entry));
    return spawnSync(process.execPath,[validator],{cwd:fixture,encoding:'utf8',timeout:10000,maxBuffer:128*1024,
      env:{PILOT_CANDIDATE_SHA:candidate,PILOT_CANDIDATE_TREE:tree,PILOT_REF_TREE:figma}});
  }finally{rmSync(fixture,{recursive:true,force:true});}
}

test('actual artifact validator accepts the new bounded diagnosis on an otherwise scoped failed runner summary',()=>{
  const received=runValidator(summary());
  assert.equal(received.status,0,received.stderr);
  assert.match(received.stdout,/Validated bounded synthetic UI evidence/);
});

test('actual artifact validator rejects unknown enums and extra raw fields at all diagnostic levels',()=>{
  const marker='DUMMY_DIAGNOSTIC_MARKER';
  const invalid=[
    {...summary(),rawError:marker},
    {...summary(),runnerDiagnostics:[{...safeObserved,category:'UNKNOWN_UNAPPROVED_CATEGORY'}]},
    {...summary(),runnerDiagnostics:[{...safeObserved,phase:'invalid-phase'}]},
    {...summary(),runnerDiagnostics:[{...safeObserved,signal:'raw-error'}]},
    {...summary(),runnerDiagnostics:[{...safeObserved,raw:marker}]},
    {...summary(),results:[{...summary().results[0],rawError:marker}]},
    {...summary(),results:[{...summary().results[0],diagnostics:[{...safeObserved,message:marker}]}]},
    {...summary(),results:[{...summary().results[0],diagnostics:[{...safeObserved,category:[safeObserved.category]}]}]},
  ];
  for(const value of invalid){
    const received=runValidator(value);
    assert.equal(received.error,undefined);
    assert.equal(received.status,1);
    assert.ok(!received.stdout.includes(marker)&&!received.stderr.includes(marker));
  }
});

test('actual artifact validator keeps absent diagnosis and unobserved passing dispositions fail-closed',()=>{
  const missing={...summary(),results:[{...summary().results[0],diagnostics:[]}]};
  assert.equal(runValidator(missing).status,1);
  assert.equal(runValidator({...summary(),runnerDiagnostics:[]}).status,1);
  const unobservedPass={...summary(),counts:{passed:1},
    results:[{...summary().results[0],status:'passed',reportedErrorCount:0,diagnostics:[]}]};
  assert.equal(runValidator(unobservedPass).status,1);
});


test('actual artifact validator rejects same-total wrong disposition buckets and a contradictory passing outcome',()=>{
  const wrongBuckets=runValidator({...summary(),counts:{skipped:1}});
  assert.equal(wrongBuckets.status,1);
  assert.match(wrongBuckets.stderr,/Runner status buckets do not match actual result dispositions/);
  const ids=JSON.parse(readFileSync(new URL('./approved-cases.json',import.meta.url),'utf8')).cases.map(item=>item.id);
  const skipped=ids.map(title=>({title,status:'skipped',expectedStatus:'skipped',durationMs:0,reportedErrorCount:0,diagnostics:[]}));
  // Exactly 18 approved statuses and counts; only the outcome is inconsistent.
  const full={...summary(),outcome:'passed',completed:18,runnerErrors:0,runnerDiagnostics:[],counts:{skipped:18},results:skipped};
  const failedResult={...full,counts:{failed:1,skipped:17},results:[summary().results[0],...skipped.slice(1)]};
  for(const value of [failedResult,{...full,runnerErrors:1,runnerDiagnostics:[safeObserved]}]){
    const received=runValidator(value);
    assert.equal(received.status,1);
    assert.match(received.stderr,/Passing runner outcome contradicts observed failures/);
  }
});

const syntheticImageReview=()=>{
  const snapshot={completeDecoded:1,completeZero:0,incomplete:1,connected:2,detached:0,lazy:1,eager:1,other:0};
  const cohort={started:2,status2xx:1,status3xx:0,status4xx:0,status5xx:0,statusOther:0,finished:1,failed:0};
  return {schema:1,caseId:'public-ideas-loaded-desktop',functional:'FAIL',network:{blockedExternal:0,blockedMutation:0},
    checks:[{name:'viewport-images-decoded',passed:false,observed:null,scope:'ui',blockedExternal:0,blockedMutation:0}],
    imageReadinessReview:{targetCount:2,initial:{...snapshot},final:{...snapshot},decode:{fulfilled:1,rejected:0,pending:1},
      currentViewportCount:2,newViewportCount:1,retainedViewportCount:1,visibleFallbackCount:1,
      network:{all:{...cohort},fixtureAsset:{started:1,status2xx:0,status3xx:0,status4xx:0,status5xx:0,statusOther:0,finished:0,failed:0}}}};
};
test('Ideas image readiness projector returns only reconciled, copied numeric cohorts for the two failed cases',()=>{
  for(const caseId of ['public-ideas-loaded-desktop','public-ideas-loaded-mobile']){
    const e=syntheticImageReview();e.caseId=caseId;e.privatePayload='local synthetic private marker';
    const projected=projectIdeasImageReadinessReview(e);
    assert.equal(isIdeasLoadedCase(caseId),true);
    assert.deepEqual(projected,e.imageReadinessReview);assert.notEqual(projected,e.imageReadinessReview);
    assert.notEqual(projected.network.all,e.imageReadinessReview.network.all);
    assert.equal(JSON.stringify(projected).includes('private marker'),false);
  }
});
test('Ideas image readiness review is rejected on unrelated, passed, repeated or guard-altered observations',()=>{
  const bad=[
    e=>e.caseId='public-ideas-empty-desktop',
    e=>e.schema=2,
    e=>e.functional='PASS_SCOPED',
    e=>e.checks[0].passed=true,
    e=>e.checks[0].observed=true,
    e=>e.checks[0].scope='direct-api',
    e=>e.checks.push({...e.checks[0]}),
    e=>e.checks=[],
    e=>delete e.checks,
    e=>e.checks[0].blockedExternal=1,
    e=>e.checks[0].blockedMutation=1,
    e=>e.network.blockedExternal=1,
    e=>e.network.blockedMutation=1,
    e=>delete e.imageReadinessReview,
    e=>e.imageReadinessReview=null,
  ];
  for(const mutate of bad){const e=syntheticImageReview();mutate(e);assert.equal(projectIdeasImageReadinessReview(e),undefined);}
  assert.equal(isIdeasLoadedCase('public-ideas-loaded-desktop-extra'),false);
});
test('Ideas image readiness review fails closed on unknown keys, private strings, nonintegers, bounds and cohort mismatches',()=>{
  const bad=[
    r=>r.url='https://example.invalid/synthetic',
    r=>r.initial.alt='synthetic private marker',
    r=>r.network.all.rawError='synthetic request failure',
    r=>r.network.fixtureAsset.identifier='synthetic-id',
    r=>delete r.final.detached,
    r=>r.targetCount=0,
    r=>r.targetCount=10000,
    r=>r.initial.lazy='1',
    r=>r.currentViewportCount=1.25,
    r=>r.visibleFallbackCount=-1,
    r=>r.decode.pending=10000,
    r=>r.decode.pending=Infinity,
    r=>r.initial.incomplete=0,
    r=>r.final.detached=1,
    r=>r.final.lazy=2,
    r=>{r.final.completeDecoded=2;r.final.incomplete=0;},
    r=>r.decode.rejected=1,
    r=>r.currentViewportCount=1,
    r=>{r.currentViewportCount=3;r.retainedViewportCount=3;r.newViewportCount=0;},
    r=>r.network.all.status4xx=2,
    r=>r.network.all.failed=2,
    r=>r.network.fixtureAsset.status2xx=2,
    r=>r.network.fixtureAsset.started=3,
  ];
  for(const mutate of bad){const e=syntheticImageReview();mutate(e.imageReadinessReview);assert.equal(projectIdeasImageReadinessReview(e),undefined);}
});

function scopedImageEvidence(caseId='public-ideas-loaded-desktop'){
  const planned=JSON.parse(readFileSync(new URL('./approved-cases.json',import.meta.url),'utf8')).cases.find(item=>item.id===caseId);
  return {...syntheticImageReview(),caseId,candidateSha:candidate,candidateTree:tree,referenceTree:figma,
    lane:planned.lane,nodeId:planned.node,srs:planned.srs,fixture:planned.fixture,
    visual:'FIXTURE_BLOCKED',accessibility:'UNTESTED',viewport:planned.viewport,
    capture:null,reference:null,comparison:null,axe:[],blockReason:'REFERENCE_OR_CAPTURE_UNAVAILABLE',
    browser:{name:'chromium',version:'synthetic'}};
}
function scopedImageRunner(caseId){
  const diagnosis={category:'HARNESS_EVIDENCE_REVIEW',phase:'harness',signal:'error-message'};
  return {...summary(),runnerErrors:0,runnerDiagnostics:[],
    results:[{title:caseId,status:'failed',expectedStatus:'passed',durationMs:0,reportedErrorCount:1,diagnostics:[diagnosis]}]};
}
test('actual artifact validator accepts bounded Ideas failure cohorts without changing the scoped failed check',()=>{
  for(const caseId of ['public-ideas-loaded-desktop','public-ideas-loaded-mobile']){
    const entry=scopedImageEvidence(caseId),received=runValidator(scopedImageRunner(caseId),entry);
    assert.equal(received.status,0,received.stderr);
    assert.match(received.stdout,/Validated bounded synthetic UI evidence/);
  }
});
test('actual artifact validator rejects unknown or unsafe Ideas cohorts without printing private marker',()=>{
  const marker='DUMMY_IMAGE_READINESS_PRIVATE_MARKER';
  const invalid=[
    e=>e.imageReadinessReview.network.all.url=marker,
    e=>e.imageReadinessReview.initial.completeDecoded=marker,
    e=>e.imageReadinessReview.decode.pending=2,
    e=>e.imageReadinessReview.targetCount=10000,
    e=>e.checks.push({...e.checks[0]}),
    e=>e.network.blockedExternal=1,
    e=>{e.checks[0].passed=true;e.functional='PASS_SCOPED';},
  ];
  for(const mutate of invalid){
    const entry=scopedImageEvidence();mutate(entry);const received=runValidator(scopedImageRunner(entry.caseId),entry);
    assert.equal(received.error,undefined);assert.equal(received.status,1);
    assert.ok(!received.stdout.includes(marker)&&!received.stderr.includes(marker));
  }
});
