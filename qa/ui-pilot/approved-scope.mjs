import assert from 'node:assert/strict';
import {lstatSync, readFileSync} from 'node:fs';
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
