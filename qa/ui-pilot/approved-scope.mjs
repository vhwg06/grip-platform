import assert from 'node:assert/strict';
import {createHash} from 'node:crypto';
import {lstatSync, readFileSync, readdirSync} from 'node:fs';
import {fileURLToPath} from 'node:url';
import {resolve} from 'node:path';

const root = fileURLToPath(new URL('.', import.meta.url));
const expectedSpec = 'tests/observable-states.spec.ts';
const expectedHelper = 'helpers/evidence.ts';
const routes = new Set(['#/catalog','#/products/moc','#/account/sign-in','#/saved','#/content','no-draft-route']);
const actions = new Set(['public-read','public-filter','public-filter-dialog-keyboard','public-read-resolve','guest-blank-form-keyboard','public-natural-empty-filter-keyboard-clear','explicit-fixture-blocked-no-access']);
const lanes = {'storefront':8,'account':4,'content-admin':6};
const ensure = (condition,message) => assert.ok(condition,message);

function parse(path, cap) {
  const meta = lstatSync(path);
  ensure(meta.isFile() && !meta.isSymbolicLink() && meta.size > 0 && meta.size <= cap, 'Invalid pilot scope metadata file');
  try { return JSON.parse(readFileSync(path,'utf8')); }
  catch { throw Error('Invalid pilot scope JSON'); }
}

export function loadApproved() {
  const inventory = parse(resolve(root,'approved-cases.json'), 64*1024);
  ensure(inventory.schema === 1 && /^[a-f0-9]{40}$/.test(inventory.authoringCheckpoint ?? ''), 'Unrecognized reviewed pilot inventory');
  ensure(Object.keys(inventory.reviewedFiles ?? {}).sort().join('|') === [expectedHelper,expectedSpec].sort().join('|'), 'Unexpected reviewed source set');
  for (const digest of Object.values(inventory.reviewedFiles)) ensure(/^[a-f0-9]{40}$/.test(digest), 'Invalid reviewed blob digest');
  ensure(Array.isArray(inventory.cases) && inventory.cases.length === 18, 'Approved pilot must have exactly 18 cases');
  const byId = new Map(), nodes = new Set(), counts = {};
  let blockers = 0;
  for (const entry of inventory.cases) {
    ensure(/^[a-z0-9][a-z0-9-]{0,95}$/.test(entry.id) && !byId.has(entry.id), 'Invalid or duplicate pilot case');
    ensure(/^\d+:\d+$/.test(entry.node) && !nodes.has(entry.node), 'Invalid or duplicate frame identity');
    ensure(Object.hasOwn(lanes,entry.lane) && routes.has(entry.route) && actions.has(entry.action), 'Unapproved pilot lane, route or action');
    ensure(['page','panel'].includes(entry.scope), 'Invalid approved capture scope');
    ensure(Number.isInteger(entry.native?.width) && entry.native.width>0 && Number.isInteger(entry.native?.height) && entry.native.height>0, 'Invalid approved native dimensions');
    ensure([390,720,1440].includes(entry.viewport?.width) && [844,900].includes(entry.viewport?.height) && entry.viewport.deviceScaleFactor===1, 'Invalid approved viewport');
    ensure(typeof entry.srs==='string' && typeof entry.fixture==='string', 'Missing approved fixture/SRS trace');
    const blocked = entry.action === 'explicit-fixture-blocked-no-access';
    if (blocked) {
      ensure(['#/saved','no-draft-route'].includes(entry.route) && typeof entry.blocked === 'string' && /^[A-Z0-9_]+$/.test(entry.blocked), 'Invalid blocked-only scope');
      blockers++;
    } else {
      ensure(!['#/saved','no-draft-route'].includes(entry.route) && entry.blocked===null, 'Unapproved private route');
    }
    byId.set(entry.id,entry);nodes.add(entry.node);counts[entry.lane]=(counts[entry.lane]??0)+1;
  }
  ensure(blockers===4 && Object.entries(lanes).every(([lane,count])=>counts[lane]===count), 'Approved pilot lane distribution changed');
  return {inventory,byId};
}

function sourceGate() {
  const {inventory} = loadApproved();
  // Reject any added test/helper before Playwright even imports test definitions.
  for (const [dir,file] of [['tests','observable-states.spec.ts'],['helpers','evidence.ts']]) {
    const path = resolve(root,dir), meta = lstatSync(path);
    ensure(meta.isDirectory() && !meta.isSymbolicLink() && readdirSync(path).join('|') === file, 'Unreviewed test/helper file');
  }
  for (const [file,digest] of Object.entries(inventory.reviewedFiles)) {
    const path = resolve(root,file), meta=lstatSync(path);
    ensure(meta.isFile() && !meta.isSymbolicLink() && meta.size <= 256*1024, 'Invalid reviewed source file');
    const bytes=readFileSync(path);
    const actual=createHash('sha1').update('blob '+bytes.length+'\0').update(bytes).digest('hex');
    ensure(actual===digest, 'Reviewed pilot source identity changed');
  }
  console.log('Reviewed pilot source identities match; no additional test/helper file.');
}

function discoveryGate(reportPath) {
  sourceGate();
  const {byId}=loadApproved();
  const report = parse(resolve(reportPath), 1024*1024);
  ensure(Array.isArray(report.errors) && report.errors.length===0, 'Playwright discovery reported errors');
  const projects=report.config?.projects;
  ensure(Array.isArray(projects) && projects.length===1 && projects[0].retries===0 && projects[0].repeatEach===1, 'Unexpected Playwright project or repetition');
  ensure(resolve(projects[0].testDir)===resolve(root,'tests'), 'Unexpected Playwright test directory');
  ensure(typeof report.config.rootDir==='string' && Array.isArray(report.suites), 'Invalid Playwright discovery shape');
  const seen=new Set();
  function visit(suite) {
    for (const spec of suite.specs ?? []) {
      ensure(byId.has(spec.title) && !seen.has(spec.title), 'Unapproved or repeated discovered test title');
      ensure(resolve(report.config.rootDir,spec.file)===resolve(root,expectedSpec), 'Unapproved discovered test source');
      ensure(Array.isArray(spec.tests) && spec.tests.length===1, 'Unexpected discovered test variants');
      const test=spec.tests[0];
      ensure(test.projectId===projects[0].id && test.expectedStatus==='passed' &&
        Array.isArray(test.results) && test.results.length===0 &&
        Array.isArray(test.annotations) && test.annotations.length===0, 'Unexpected static skip/fail, project or executed result during discovery');
      seen.add(spec.title);
    }
    for (const child of suite.suites ?? []) visit(child);
  }
  for (const suite of report.suites) visit(suite);
  ensure(seen.size===byId.size && [...byId.keys()].every(id=>seen.has(id)), 'Missing approved pilot case in discovery');
  console.log('Approved discovery: 18 exact test IDs, 8 storefront / 4 account / 6 content-admin. No browser or product execution.');
}

if (process.argv[1] && resolve(process.argv[1])===fileURLToPath(import.meta.url)) {
  if (process.argv[2]==='source' && process.argv.length===3) sourceGate();
  else if (process.argv[2]==='discovery' && process.argv.length===4) discoveryGate(process.argv[3]);
  else throw Error('Expected source or discovery scope verification');
}
