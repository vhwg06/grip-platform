import type {Reporter, Suite, FullConfig, TestCase, TestResult, FullResult, TestError} from '@playwright/test/reporter';
import {mkdirSync, writeFileSync} from 'node:fs';
import {resolve} from 'node:path';
import {diagnoseTestResult,diagnoseReportedError,mergeDiagnostics} from './pilot-diagnostics.mjs';

const safeTitle = (title: string) => title.replace(/[\u0000-\u001f\u007f]/g, ' ').slice(0, 240);
type Diagnostic = {category:string;phase:string;signal:string};
type RunnerResult = {title:string;status:string;expectedStatus:string;durationMs:number;reportedErrorCount:number;diagnostics:Diagnostic[]};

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
