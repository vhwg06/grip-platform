import type {Reporter, Suite, FullConfig, TestCase, TestResult, FullResult, TestError} from '@playwright/test/reporter';
import {mkdirSync, writeFileSync, lstatSync, readFileSync, realpathSync} from 'node:fs';
import {resolve} from 'node:path';
import {diagnoseTestResult,diagnoseReportedError,mergeDiagnostics,isIdeasLoadedCase,projectIdeasImageReadinessReview} from './pilot-diagnostics.mjs';

const safeTitle = (title: string) => title.replace(/[\u0000-\u001f\u007f]/g, ' ').slice(0, 240);
type Diagnostic = {category:string;phase:string;signal:string};
type RunnerResult = {title:string;status:string;expectedStatus:string;durationMs:number;reportedErrorCount:number;diagnostics:Diagnostic[]};

// The old desktop Ideas pilot can fail its final functional/a11y evidence gate
// without exposing which bounded check failed. Worker stdout/stderr remain
// suppressed: emit only a projected, allowlisted summary from its saved evidence.
const ideasCase='public-ideas-loaded-desktop';
const ideasChecks=new Set([
  'catalog-read-http-200','catalog-read-http-200-json','catalog-page-has-items-and-total',
  'catalog-page-shopper-fields','catalog-model-identities-distinct','synthetic-default-reference-registered',
  'ideas-hub-heading','public-content-link-visible','viewport-images-decoded','document-horizontal-reflow',
]);
const ideasReasons=new Set([
  'CAPTURE_SIZE_LIMIT','ARTIFACT_BUDGET','UNSTABLE_CAPTURE','PANEL_BOUNDS_CHANGED',
  'EXTERNAL_ASSET_BLOCKED','REFERENCE_OR_CAPTURE_UNAVAILABLE','OUT_OF_SCOPE_REQUEST_BLOCKED',
  'PILOT_EXPECTED_STATE_NOT_REACHED','PUBLIC_CATALOG_SEED_UNAVAILABLE','PUBLISHED_CONTENT_FIXTURE_EMPTY',
]);
const axeRules=new Set([
  'aria-allowed-attr','aria-allowed-role','aria-braille-equivalent','aria-command-name','aria-conditional-attr',
  'aria-deprecated-role','aria-dialog-name','aria-hidden-body','aria-hidden-focus','aria-input-field-name',
  'aria-meter-name','aria-progressbar-name','aria-prohibited-attr','aria-required-attr','aria-required-children',
  'aria-required-parent','aria-roledescription','aria-roles','aria-text','aria-toggle-field-name','aria-tooltip-name',
  'aria-treeitem-name','aria-valid-attr','aria-valid-attr-value','autocomplete-valid','button-name','bypass',
  'color-contrast','definition-list','dlitem','document-title','duplicate-id-active','duplicate-id-aria',
  'form-field-multiple-labels','frame-title','heading-order','html-has-lang','html-lang-valid','html-xml-lang-mismatch',
  'image-alt','input-button-name','input-image-alt','label','landmark-one-main','link-in-text-block','link-name',
  'list','listitem','meta-refresh','meta-viewport','nested-interactive','no-autoplay-audio','object-alt',
  'presentation-role-conflict','region','role-img-alt','scrollable-region-focusable','select-name',
  'server-side-image-map','skip-link','summary-name','table-duplicate-name','target-size','td-headers-attr',
  'th-has-data-cells','valid-lang','video-caption',
]);
const record=(value:unknown):Record<string,unknown>=>value&&typeof value==='object'&&!Array.isArray(value)?value as Record<string,unknown>:{};
const count=(n:unknown)=>typeof n==='number'&&Number.isSafeInteger(n)&&n>=0?Math.min(n,9999):null;
const label=(value:unknown,allowed:Set<string>,fallback:string)=>typeof value==='string'&&allowed.has(value)?value:fallback;
function safeIdeasSummary(value:unknown,caseId:string){
  const e=record(value);
  // Reject stale, unrelated or unproven evidence instead of emitting its contents.
  if(!isIdeasLoadedCase(caseId)||e.schema!==1||e.caseId!==caseId||
    !['PILOT_CANDIDATE_SHA','PILOT_CANDIDATE_TREE','PILOT_REF_TREE'].every(k=>/^[0-9a-f]{40}$/.test(process.env[k]??''))||
    e.candidateSha!==process.env.PILOT_CANDIDATE_SHA||e.candidateTree!==process.env.PILOT_CANDIDATE_TREE||e.referenceTree!==process.env.PILOT_REF_TREE||
    !Array.isArray(e.checks)||!Array.isArray(e.axe))return undefined;
  const statuses=new Set(['PASS_SCOPED','FAIL','UNTESTED','FIXTURE_BLOCKED','PARTIAL']);
  const impacts=new Set(['minor','moderate','serious','critical']);
  const network=record(e.network);
  const imageReadinessReview=projectIdeasImageReadinessReview(e);
  return {
    caseId,
    functional:label(e.functional,statuses,'UNKNOWN'),accessibility:label(e.accessibility,statuses,'UNKNOWN'),visual:label(e.visual,statuses,'UNKNOWN'),
    blockReason:e.blockReason===null?null:label(e.blockReason,ideasReasons,'OTHER_BOUNDED_REASON'),
    network:{blockedExternal:count(network.blockedExternal),blockedMutation:count(network.blockedMutation)},
    checkCount:count(e.checks.length),
    checks:e.checks.slice(0,24).map(value=>{const c=record(value);return {
      id:label(c.name,ideasChecks,'OTHER_INTERNAL_CHECK'),passed:c.passed===true,
      scope:c.scope==='ui'||c.scope==='direct-api'?c.scope:'unknown',
      observed:typeof c.name==='string'&&ideasChecks.has(c.name)?(typeof c.observed==='boolean'?c.observed:count(c.observed)):null,
      blockedExternal:count(c.blockedExternal),blockedMutation:count(c.blockedMutation),
    };}),
    ...(imageReadinessReview?{imageReadinessReview}:{}),
    axeCount:count(e.axe.length),
    axe:e.axe.slice(0,24).map(value=>{const a=record(value);return {
      id:label(a.id,axeRules,'OTHER_AXE_RULE'),impact:a.impact===null?null:label(a.impact,impacts,'unknown'),nodeCount:count(a.nodeCount),
    };}),
  };
}
function reportIdeasReview(entry:RunnerResult){
  if(!isIdeasLoadedCase(entry.title)||entry.status!=='failed'||!entry.diagnostics.some(d=>d.category==='HARNESS_EVIDENCE_REVIEW'))return;
  const caseId=entry.title;
  try{
    const directory=resolve('test-results/pilot'),file=resolve(directory,caseId+'.evidence.json');
    const info=lstatSync(file);
    if(realpathSync(directory)!==directory||!info.isFile()||info.size>64*1024)throw Error('bounded evidence unavailable');
    const summary=safeIdeasSummary(JSON.parse(readFileSync(file,'utf8')),caseId);
    if(!summary)throw Error('bounded evidence unavailable');
    // Preserve the legacy desktop review; mobile only emits a review when
    // the shared projector proved the independent image failure cohorts.
    if(caseId!==ideasCase&&!Object.hasOwn(summary,'imageReadinessReview'))return;
    console.log('PILOT_IDEAS_EVIDENCE_REVIEW '+JSON.stringify(summary));
  }catch{
    if(caseId===ideasCase)console.log('PILOT_IDEAS_EVIDENCE_REVIEW_UNAVAILABLE public-ideas-loaded-desktop');
  }
}

export default class PilotReporter implements Reporter {
  private planned = 0;
  private runnerErrors = 0;
  private runnerDiagnostics: Diagnostic[] = [];
  private results: RunnerResult[] = [];

  // This reporter intentionally emits its own safe summaries; do not fall
  // back to a standard reporter that could print raw Playwright call logs.
  printsToStdio() { return true; }
  onStdOut() { /* omit raw worker output */ }
  onStdErr() { /* omit raw worker output */ }

  onBegin(_config: FullConfig, suite: Suite) {
    this.planned = suite.allTests().length;
    console.log('Browser regression planned tests: ' + this.planned);
  }

  onTestEnd(test: TestCase, result: TestResult) {
    const entry:RunnerResult = {
      title: safeTitle(test.title),
      status: result.status,
      expectedStatus: test.expectedStatus,
      durationMs: result.duration,
      ...diagnoseTestResult(result),
    };
    this.results.push(entry);
    const blockers = test.annotations.filter(annotation =>
      annotation.type === 'skip' && /^[A-Z0-9_]+$/.test(annotation.description ?? '')
    ).map(annotation => annotation.description);
    for (const blocker of blockers) console.log('Fixture blocker: ' + blocker);
    console.log(entry.status + ': ' + entry.title +
      (entry.diagnostics.length ? ' [diagnostics: ' + entry.diagnostics.map(d=>d.category+'@'+d.phase).join(',') + ']' : ''));
    reportIdeasReview(entry);
  }

  onError(error: TestError) {
    // Only fixed category/phase/signal enums survive. No raw error message,
    // stack, call log, request context, headers, credentials or error value.
    this.runnerErrors++;
    const diagnostics=diagnoseReportedError(error);
    this.runnerDiagnostics=mergeDiagnostics(this.runnerDiagnostics,diagnostics);
    console.log('Browser runner diagnostic: '+diagnostics.map(d=>d.category+'@'+d.phase).join(','));
  }

  onEnd(result: FullResult) {
    const counts: Record<string, number> = {};
    for (const item of this.results) counts[item.status] = (counts[item.status] ?? 0) + 1;
    const requireExecution = process.env.GRIP_BROWSER_FIXTURES === 'ready';
    const incomplete = this.results.length !== this.planned || (counts.skipped ?? 0) > 0;
    const outcome = requireExecution && incomplete ? 'failed' : result.status;
    const directory = resolve('test-results/pilot');
    mkdirSync(directory, {recursive:true});
    writeFileSync(resolve(directory, 'runner-summary.json'), JSON.stringify({
      candidateSha: process.env.PILOT_CANDIDATE_SHA,
      candidateTree: process.env.PILOT_CANDIDATE_TREE,
      figmaTree: process.env.PILOT_REF_TREE,
      outcome,
      planned: this.planned,
      completed: this.results.length,
      runnerErrors: this.runnerErrors,
      runnerDiagnostics: this.runnerDiagnostics,
      counts,
      results: this.results,
      limitation: 'Scoped browser pilot; skipped tests are not passes; visual comparison is separate evidence. Diagnostics are observed categories, not a confirmed root cause.',
    }, null, 2) + '\n');
    console.log('Browser regression result: ' + outcome + ' ' + JSON.stringify(counts));
    if (requireExecution && incomplete) {
      console.error('CI requires every discovered browser case to execute.');
      return {status: 'failed' as const};
    }
  }
}
