import assert from 'node:assert/strict';
import {existsSync, lstatSync, readdirSync, readFileSync, appendFileSync} from 'node:fs';
import {join, resolve} from 'node:path';
import {createHash} from 'node:crypto';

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
const evidenceStatuses = new Set(['PASS_SCOPED','FAIL','PARTIAL','UNTESTED','FIXTURE_BLOCKED']);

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
  keys(value, ['schema','caseId','lane','candidateSha','candidateTree','referenceTree','nodeId','srs','fixture','functional','visual','accessibility','viewport','capture','reference','comparison','checks','axe','network','blockReason','browser']);
  identity(value);
  ensure(value.caseId === caseId, 'Evidence case ID mismatch');
  ensure(value.schema === 1 && ['storefront','account','content-admin'].includes(value.lane), 'Invalid evidence schema or lane');
  if (value.nodeId != null) ensure(typeof value.nodeId === 'string' && /^\d+:\d+$/.test(value.nodeId), 'Invalid Figma node identity');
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
  for (const key of ['functional','visual','accessibility']) ensure(evidenceStatuses.has(value[key]), 'Invalid evidence status');
  fields(value.viewport, ['width','height','deviceScaleFactor']);
  if (value.capture != null) {
    keys(value.capture, ['scope','width','height','box','sha256']);
    ensure(['page','panel','page-fallback'].includes(value.capture.scope), 'Invalid capture scope');
    for (const key of ['width','height']) if (value.capture[key] != null) primitive(value.capture[key]);
    if (value.capture.sha256 != null) ensure(hash64.test(value.capture.sha256), 'Invalid capture digest');
    fields(value.capture.box, ['x','y','width','height']);
  }
  if (value.reference != null) {
    keys(value.reference, ['path','sha256','renderSha256','width','height','format']);
    if (value.reference.path != null) {
      safeString(value.reference.path, 600);
      ensure(value.reference.path.startsWith('figma/') && value.reference.path.endsWith('.svg') && !value.reference.path.split('/').includes('..'), 'Invalid reference path');
    }
    for (const key of ['sha256','renderSha256']) if (value.reference[key] != null) ensure(hash64.test(value.reference[key]), 'Invalid reference digest');
    for (const key of ['width','height','format']) if (value.reference[key] != null) primitive(value.reference[key]);
  }
  fields(value.comparison, ['changedPixels','totalPixels','ratio','threshold','dimensionsMatch','autoWithinThreshold']);
  if (value.checks != null) {
    ensure(Array.isArray(value.checks) && value.checks.length <= 60, 'Invalid check count');
    for (const check of value.checks) {
      keys(check, ['name','passed','observed']);
      safeString(check.name);
      ensure(typeof check.passed === 'boolean', 'Invalid check status');
      ensure(check.observed == null || typeof check.observed === 'boolean' || (typeof check.observed === 'number' && Number.isFinite(check.observed)), 'Invalid check observation');
    }
  }
  if (value.axe != null) {
    ensure(Array.isArray(value.axe) && value.axe.length <= 80, 'Invalid axe finding count');
    for (const finding of value.axe) fields(finding, ['id','impact','nodeCount']);
  }
  fields(value.network, ['blockedExternal','blockedMutation']);
}
function runnerSummary(value) {
  keys(value, ['candidateSha','candidateTree','figmaTree','outcome','planned','completed','runnerErrors','counts','results','limitation']);
  identity(value);
  ensure(value.figmaTree === process.env.PILOT_REF_TREE && hash40.test(value.figmaTree ?? ''), 'Runner Figma tree mismatch');
  ensure(['passed','failed','timedout','interrupted'].includes(value.outcome), 'Invalid runner outcome');
  for (const key of ['planned','completed','runnerErrors']) ensure(Number.isInteger(value[key]) && value[key] >= 0, 'Invalid runner count');
  ensure(value.planned >= 12 && value.planned <= 20 && value.completed <= value.planned, 'Pilot discovery outside approved test scope');
  keys(value.counts, [...resultStatuses]);
  for (const count of Object.values(value.counts)) ensure(Number.isInteger(count) && count >= 0, 'Invalid status count');
  ensure(Object.values(value.counts).reduce((sum,count) => sum + count, 0) === value.completed, 'Runner counts do not reconcile');
  ensure(Array.isArray(value.results) && value.results.length === value.completed, 'Invalid runner result count');
  for (const result of value.results) {
    keys(result, ['title','status','expectedStatus','durationMs']);
    safeString(result.title);
    ensure(resultStatuses.has(result.status) && resultStatuses.has(result.expectedStatus), 'Invalid test status');
    ensure(Number.isFinite(result.durationMs) && result.durationMs >= 0, 'Invalid test duration');
  }
  safeString(value.limitation);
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
        images.push({id:png[1],kind:png[2],sha256:createHash('sha256').update(bytes).digest('hex')});
      } else {
        ensure(file.size <= MAX_JSON, 'Evidence JSON size limit exceeded');
        let value;
        try { value = JSON.parse(readFileSync(path, 'utf8')); } catch { throw Error('Invalid evidence JSON'); }
        if (json) { evidence(value, json[1]); cases.set(json[1], value); }
        else runnerSummary(value);
      }
    }
    ensure(cases.size <= 20 && images.every(image => cases.has(image.id)), 'Unmatched screenshots or excessive case count');
    for (const image of images) {
      const entry = cases.get(image.id);
      if (image.kind === 'actual') ensure(entry.capture?.sha256 === image.sha256, 'Actual screenshot hash mismatch');
      if (image.kind === 'reference') ensure(entry.reference?.renderSha256 === image.sha256, 'Reference screenshot hash mismatch');
    }
    report(true);
  }
}
