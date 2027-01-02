import assert from 'node:assert/strict';
import {existsSync, lstatSync, readdirSync, readFileSync, appendFileSync} from 'node:fs';
import {join, resolve} from 'node:path';
import {createHash} from 'node:crypto';
import {loadApproved} from './approved-scope.mjs';
import {validDiagnostic,projectIdeasImageReadinessReview} from './pilot-diagnostics.mjs';

// The public-repository artifact lane is fail-closed. Never include raw report,
// tracing, logs, storage state, environment, or arbitrary files.
const directory = resolve('test-results/pilot');
const MAX_TOTAL = 96 * 1024 * 1024;
const MAX_PNG = 8 * 1024 * 1024;
const MAX_JSON = 64 * 1024;
const idPattern = '[a-z0-9][a-z0-9-]{0,95}';
const pngPattern = new RegExp('^(' + idPattern + ')\\.(actual|reference|diff)\\.png$');
const evidencePattern = new RegExp('^(' + idPattern + ')\\.evidence\\.json$');
const hash40 = /^[a-f0-9]{40}$/;
const hash64 = /^[a-f0-9]{64}$/;
const resultStatuses = new Set(['passed','failed','timedOut','skipped','interrupted']);
const functionalStatuses = new Set(['PASS_SCOPED','FAIL','UNTESTED','FIXTURE_BLOCKED']);
const visualStatuses = new Set(['PARTIAL','UNTESTED','FIXTURE_BLOCKED']);
const {byId:approved}=loadApproved();
let manifestNodes;
function referenceFor(nodeId) {
  if (!manifestNodes) {
    const manifest=JSON.parse(readFileSync(resolve('../../figma/meta/manifest.json'),'utf8'));
    manifestNodes=new Map(manifest.nodes.map(node=>[node.id,node]));
  }
  return manifestNodes.get(nodeId);
}

const ensure = (condition, message) => assert.ok(condition, message);
function keys(value, allowed) {
  ensure(value !== null && typeof value === 'object' && !Array.isArray(value), 'Invalid evidence object');
  ensure(Object.keys(value).every(key => allowed.includes(key)), 'Unapproved evidence property');
}
function safeString(value, max = 300) {
  ensure(typeof value === 'string' && value.length <= max && !/[\u0000-\u001f\u007f]/.test(value), 'Invalid evidence text');
}
function primitive(value) {
  if (value === null || typeof value === 'boolean') return;
  if (typeof value === 'number') return ensure(Number.isFinite(value), 'Invalid evidence number');
  safeString(value);
}
function fields(value, allowed) {
  if (value == null) return;
  keys(value, allowed);
  for (const item of Object.values(value)) primitive(item);
}
function identity(value) {
  ensure(hash40.test(value.candidateSha ?? '') && value.candidateSha === process.env.PILOT_CANDIDATE_SHA, 'Candidate SHA mismatch');
  ensure(hash40.test(value.candidateTree ?? '') && value.candidateTree === process.env.PILOT_CANDIDATE_TREE, 'Candidate tree mismatch');
}
function evidence(value, caseId) {
  keys(value, ['schema','caseId','lane','candidateSha','candidateTree','referenceTree','nodeId','srs','fixture','functional','visual','accessibility','viewport','capture','reference','comparison','checks','axe','network','blockReason','browser','imageReadinessReview']);
  identity(value);
  const planned=approved.get(caseId);
  ensure(planned && value.caseId === caseId, 'Unapproved evidence case ID');
  ensure(value.schema === 1 && value.lane===planned.lane && value.nodeId===planned.node && value.srs===planned.srs && value.fixture===planned.fixture, 'Evidence case/lane/node/SRS/fixture mismatch');
  ensure(value.viewport && value.viewport.width===planned.viewport.width && value.viewport.height===planned.viewport.height && value.viewport.deviceScaleFactor===planned.viewport.deviceScaleFactor, 'Evidence viewport mismatch');
  if (value.browser != null) {
    keys(value.browser, ['name','version']);
    ensure(value.browser.name === 'chromium', 'Unexpected pilot browser');
    safeString(value.browser.version, 80);
  }
  ensure(value.referenceTree === process.env.PILOT_REF_TREE && hash40.test(value.referenceTree ?? ''), 'Figma tree mismatch');
  for (const key of ['schema','lane','nodeId','fixture','blockReason']) if (value[key] != null) primitive(value[key]);
  if (Array.isArray(value.srs)) {
    ensure(value.srs.length <= 20, 'Too many SRS references');
    for (const item of value.srs) safeString(item);
  } else if (value.srs != null) safeString(value.srs);
  ensure(functionalStatuses.has(value.functional) && functionalStatuses.has(value.accessibility) && visualStatuses.has(value.visual), 'Invalid scoped evidence status');
  if (planned.blocked) {
    ensure(value.functional==='FIXTURE_BLOCKED' && value.visual==='FIXTURE_BLOCKED' && value.accessibility==='FIXTURE_BLOCKED' && value.blockReason===planned.blocked, 'Blocked-only case cannot be accepted');
    ensure(value.capture===null && value.reference===null && value.comparison===null && value.browser==null && value.checks?.length===0 && value.axe?.length===0 && value.network?.blockedExternal===0 && value.network?.blockedMutation===0, 'Blocked-only case cannot contain runtime interaction');
  }
  fields(value.viewport, ['width','height','deviceScaleFactor']);
  if (value.capture != null) {
    keys(value.capture, ['scope','width','height','box','sha256']);
    ensure(planned.scope==='page'?value.capture.scope==='page':['panel','page-fallback'].includes(value.capture.scope), 'Capture scope differs from approved case');
    ensure(Number.isInteger(value.capture.width) && value.capture.width>0 && Number.isInteger(value.capture.height) && value.capture.height>0 && hash64.test(value.capture.sha256 ?? ''), 'Invalid capture dimensions/digest');
    fields(value.capture.box, ['x','y','width','height']);
  }
  if (value.reference != null) {
    keys(value.reference, ['path','sha256','renderSha256','width','height','format']);
    ensure(typeof value.reference.path==='string', 'Missing native reference path');
    {
      safeString(value.reference.path, 600);
      const original=referenceFor(planned.node);
      ensure(original?.status==='exported' && original.format==='SVG' && original.bounds.width===planned.native.width && original.bounds.height===planned.native.height && value.reference.path==='figma/'+original.outputPath, 'Reference path differs from approved Figma node');
      ensure(value.reference.path.startsWith('figma/') && value.reference.path.endsWith('.svg') && !value.reference.path.split('/').includes('..'), 'Invalid reference path');
    }
    for (const key of ['sha256','renderSha256']) ensure(hash64.test(value.reference[key] ?? ''), 'Invalid reference digest');
    ensure(value.reference.width===planned.native.width && value.reference.height===planned.native.height && value.reference.format==='SVG_DERIVED_PNG', 'Native reference dimensions/format mismatch');
  }
  fields(value.comparison, ['changedPixels','totalPixels','ratio','threshold','dimensionsMatch','autoWithinThreshold']);
  if (value.comparison != null) {
    const c=value.comparison;
    ensure(value.capture && value.reference && value.capture.scope===planned.scope, 'Comparison is not the approved capture scope');
    const total=Math.max(value.capture.width,value.reference.width)*Math.max(value.capture.height,value.reference.height);
    const dimensionsMatch=value.capture.width===value.reference.width && value.capture.height===value.reference.height;
    ensure(Number.isInteger(c.changedPixels) && c.changedPixels>=0 && c.changedPixels<=total && c.totalPixels===total && c.ratio===c.changedPixels/total && c.threshold===0.1 && c.dimensionsMatch===dimensionsMatch && c.autoWithinThreshold===(dimensionsMatch && c.ratio<=0.001), 'Inconsistent diagnostic comparison');
  }
  if (value.visual==='PARTIAL') ensure(value.capture && value.reference && value.comparison, 'Visual partial needs actual comparison evidence');
  if (value.checks != null) {
    ensure(Array.isArray(value.checks) && value.checks.length <= 60, 'Invalid check count');
    for (const check of value.checks) {
      keys(check, ['name','passed','observed','scope','blockedExternal','blockedMutation']);
      safeString(check.name);
      ensure(typeof check.passed === 'boolean' && ['ui','direct-api'].includes(check.scope), 'Invalid check status or observation scope');
      for (const key of ['blockedExternal','blockedMutation']) ensure(Number.isInteger(check[key]) && check[key]>=0, 'Invalid per-check guard count');
      ensure(check.observed == null || typeof check.observed === 'boolean' || (typeof check.observed === 'number' && Number.isFinite(check.observed)), 'Invalid check observation');
    }
  }
  if (value.axe != null) {
    ensure(Array.isArray(value.axe) && value.axe.length <= 80, 'Invalid axe finding count');
    for (const finding of value.axe) fields(finding, ['id','impact','nodeCount']);
  }
  fields(value.network, ['blockedExternal','blockedMutation']);
  ensure(Array.isArray(value.checks) && Array.isArray(value.axe) && value.network, 'Missing scoped observations');
  for (const key of ['blockedExternal','blockedMutation']) {
    ensure(Number.isInteger(value.network[key]) && value.network[key]>=0, 'Invalid final guard count');
    let previous=0;
    for (const check of value.checks) {
      ensure(check[key]>=previous && check[key]<=value.network[key], 'Guard counts do not reconcile with check order');
      previous=check[key];
    }
  }
  if (Object.hasOwn(value,'imageReadinessReview')) ensure(projectIdeasImageReadinessReview(value)!==undefined, 'Invalid bounded Ideas image-readiness failure review');
  const independentFailure=value.checks.some(check=>!check.passed && (check.scope==='direct-api' || (check.blockedExternal===0 && check.blockedMutation===0)));
  const guardAffected=value.network.blockedExternal>0 || value.network.blockedMutation>0;
  ensure((value.functional==='FAIL')===independentFailure, 'Independent functional failures cannot be suppressed or invented');
  if (guardAffected && !independentFailure) ensure(value.functional==='UNTESTED', 'Guard-altered UI observations are not independent verdicts');
  if (value.functional==='PASS_SCOPED') ensure(value.browser && value.checks.length>0 && value.checks.every(check=>check.passed===true) && !guardAffected, 'Functional scoped pass missing independent observed checks');
  if (value.visual==='PARTIAL') ensure(!guardAffected, 'Guard-altered screenshot comparison is not an independent visual observation');
  if (value.accessibility==='PASS_SCOPED') ensure(value.browser && value.axe.length===0, 'Accessibility scoped pass cannot contain violation evidence');
  if (value.accessibility==='FAIL') ensure(value.browser && value.axe.length>0, 'Accessibility fail requires observed scan findings');
}
function diagnosticList(value) {
  ensure(Array.isArray(value) && value.length<=24 && value.every(validDiagnostic), 'Invalid enumerated runner diagnostics');
  ensure(new Set(value.map(item=>item.category+'|'+item.signal)).size===value.length, 'Repeated runner diagnostic');
}
function runnerSummary(value) {
  keys(value, ['candidateSha','candidateTree','figmaTree','outcome','planned','completed','runnerErrors','runnerDiagnostics','counts','results','limitation']);
  identity(value);
  ensure(value.figmaTree === process.env.PILOT_REF_TREE && hash40.test(value.figmaTree ?? ''), 'Runner Figma tree mismatch');
  ensure(['passed','failed','timedout','interrupted'].includes(value.outcome), 'Invalid runner outcome');
  for (const key of ['planned','completed','runnerErrors']) ensure(Number.isInteger(value[key]) && value[key] >= 0, 'Invalid runner count');
  diagnosticList(value.runnerDiagnostics);
  ensure((value.runnerErrors>0)===(value.runnerDiagnostics.length>0), 'Runner error count lacks observed diagnostic');
  ensure(value.planned === approved.size && value.completed <= value.planned, 'Pilot discovery outside approved exact case inventory');
  if (value.outcome==='passed') ensure(value.completed===value.planned, 'Passing runner did not complete all approved cases');
  keys(value.counts, [...resultStatuses]);
  for (const count of Object.values(value.counts)) ensure(Number.isInteger(count) && count >= 0, 'Invalid status count');
  ensure(Object.values(value.counts).reduce((sum,count) => sum + count, 0) === value.completed, 'Runner counts do not reconcile');
  ensure(Array.isArray(value.results) && value.results.length === value.completed, 'Invalid runner result count');
  const seen=new Set(), actualCounts={};
  for (const result of value.results) {
    keys(result, ['title','status','expectedStatus','durationMs','reportedErrorCount','diagnostics']);
    safeString(result.title);
    const planned=approved.get(result.title);
    ensure(planned && !seen.has(result.title), 'Unapproved or repeated runner case');
    seen.add(result.title);
    if (planned.blocked) ensure(result.status==='skipped' || result.status==='interrupted', 'Blocked-only case cannot pass or execute');
    ensure(resultStatuses.has(result.status) && resultStatuses.has(result.expectedStatus), 'Invalid test status');
    actualCounts[result.status]=(actualCounts[result.status]??0)+1;
    ensure(Number.isFinite(result.durationMs) && result.durationMs >= 0, 'Invalid test duration');
    ensure(Number.isInteger(result.reportedErrorCount) && result.reportedErrorCount>=0, 'Invalid reported test error count');
    diagnosticList(result.diagnostics);
    ensure((['failed','timedOut','interrupted'].includes(result.status))===(result.diagnostics.length>0), 'Test disposition lacks matching bounded diagnostics');
  }
  ensure(Object.keys(value.counts).length===Object.keys(actualCounts).length && Object.entries(actualCounts).every(([status,count])=>value.counts[status]===count), 'Runner status buckets do not match actual result dispositions');
  if (value.outcome==='passed') ensure(value.runnerErrors===0 && !actualCounts.failed && !actualCounts.timedOut && !actualCounts.interrupted, 'Passing runner outcome contradicts observed failures');
  safeString(value.limitation);
  return value.results;
}
function report(hasEvidence) {
  if (process.env.GITHUB_OUTPUT) appendFileSync(process.env.GITHUB_OUTPUT, 'has_evidence=' + String(hasEvidence) + '\n');
  console.log(hasEvidence ? 'Validated bounded synthetic UI evidence.' : 'No UI evidence available; no artifact upload.');
}

if (!existsSync(directory)) {
  report(false);
} else {
  ensure(lstatSync(directory).isDirectory() && !lstatSync(directory).isSymbolicLink(), 'Invalid artifact directory');
  const names = readdirSync(directory);
  if (!names.length) report(false);
  else {
    ensure(names.length <= 81 && names.includes('runner-summary.json'), 'Missing runner summary or excessive output');
    let total = 0;
    const cases = new Map(), images = [];
    let runnerResults;
    for (const name of names) {
      const path = join(directory, name), file = lstatSync(path);
      const png = name.match(pngPattern), json = name.match(evidencePattern);
      ensure(file.isFile() && !file.isSymbolicLink() && (png || json || name === 'runner-summary.json'), 'Unapproved artifact file');
      total += file.size;
      ensure(file.size > 0 && total <= MAX_TOTAL, 'Evidence size limit exceeded');
      if (png) {
        ensure(file.size <= MAX_PNG, 'Screenshot size limit exceeded');
        const bytes = readFileSync(path);
        ensure(bytes.length >= 24 && bytes.subarray(0,8).equals(Buffer.from([137,80,78,71,13,10,26,10])) && bytes.toString('ascii',12,16) === 'IHDR', 'Invalid screenshot format');
        ensure(bytes.readUInt32BE(16) > 0 && bytes.readUInt32BE(16) <= 4096 && bytes.readUInt32BE(20) > 0 && bytes.readUInt32BE(20) <= 10000, 'Screenshot dimensions exceeded limit');
        images.push({id:png[1],kind:png[2],width:bytes.readUInt32BE(16),height:bytes.readUInt32BE(20),sha256:createHash('sha256').update(bytes).digest('hex')});
      } else {
        ensure(file.size <= MAX_JSON, 'Evidence JSON size limit exceeded');
        let value;
        try { value = JSON.parse(readFileSync(path, 'utf8')); } catch { throw Error('Invalid evidence JSON'); }
        if (json) { evidence(value, json[1]); cases.set(json[1], value); }
        else runnerResults=runnerSummary(value);
      }
    }
    ensure(cases.size <= approved.size && images.every(image => cases.has(image.id)), 'Unmatched screenshots or excessive case count');
    for (const image of images) {
      const entry = cases.get(image.id);
      if (image.kind === 'actual') ensure(entry.capture?.sha256 === image.sha256 && entry.capture.width===image.width && entry.capture.height===image.height, 'Actual screenshot hash/dimensions mismatch');
      if (image.kind === 'reference') ensure(entry.reference?.renderSha256 === image.sha256 && entry.reference.width===image.width && entry.reference.height===image.height, 'Reference screenshot hash/dimensions mismatch');
      if (image.kind === 'diff') ensure(entry.comparison && image.width===Math.max(entry.capture.width,entry.reference.width) && image.height===Math.max(entry.capture.height,entry.reference.height), 'Diagnostic diff dimensions mismatch');
    }
    for (const [id,entry] of cases) {
      const kinds=images.filter(image=>image.id===id).map(image=>image.kind);
      ensure((entry.capture!=null)===kinds.includes('actual') && (entry.reference!=null)===kinds.includes('reference') && (entry.comparison!=null)===kinds.includes('diff'), 'Evidence metadata has no matching screenshot');
    }
    ensure(Array.isArray(runnerResults), 'Missing validated runner results');
    for (const result of runnerResults) if (result.status==='passed') {
      const entry=cases.get(result.title);
      ensure(entry?.functional==='PASS_SCOPED' && entry.accessibility!=='FAIL', 'Passing test lacks matching scoped observation');
    }
    report(true);
  }
}
