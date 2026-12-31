import {documentOf,type Doc,type RecordItem} from './domain.ts';
type FeatureRow=Doc&Pick<RecordItem,'id'|'revision'|'status'|'featured_rank'|'has_draft_changes'|'publish_at'|'unpublish_at'|'schedule_timezone'|'schedule_error'>;
export type EditorFeatureContext={path:string;visit:number;read:number;id:string;currentId:string;revision:number;editing:boolean;alive:boolean;waiting:boolean;blocked:boolean;source?:FeatureRow};
type SavedFeatureSnapshot={document:Doc;status:'published';rank:number|null;hasDraftChanges:boolean;publishAt:string|null;unpublishAt:string|null;scheduleTimezone:string|null;scheduleError:string|null};
export type EditorFeatureIntent={path:string;visit:number;read:number;id:string;revision:number;rank:number|null;saved:SavedFeatureSnapshot};
type EditorFeatureDecision={kind:'ignore'}|{kind:'read-required'}|{kind:'install';revision:number;rank:number|null};
function rankValid(rank:unknown):rank is number|null{
 return rank===null||typeof rank==='number'&&Number.isInteger(rank)&&rank>=0&&rank<=10000;
}
function savedSnapshot(row:FeatureRow):SavedFeatureSnapshot|undefined{
 if(row.status!=='published'||!rankValid(row.featured_rank)||typeof row.has_draft_changes!=='boolean'||!(row.publish_at===null||typeof row.publish_at==='string')||!(row.unpublish_at===null||typeof row.unpublish_at==='string')||!(row.schedule_timezone==null||typeof row.schedule_timezone==='string')||!(row.schedule_error===null||typeof row.schedule_error==='string'))return;
 try{return {document:documentOf(row),status:'published',rank:row.featured_rank,hasDraftChanges:row.has_draft_changes,publishAt:row.publish_at,unpublishAt:row.unpublish_at,scheduleTimezone:row.schedule_timezone??null,scheduleError:row.schedule_error};}catch{return;}
}
function sameSaved(a:SavedFeatureSnapshot,b:SavedFeatureSnapshot):boolean{
 return a.status===b.status&&a.hasDraftChanges===b.hasDraftChanges&&a.publishAt===b.publishAt&&a.unpublishAt===b.unpublishAt&&a.scheduleTimezone===b.scheduleTimezone&&a.scheduleError===b.scheduleError&&JSON.stringify(a.document)===JSON.stringify(b.document);
}
export function captureEditorFeatureIntent(now:EditorFeatureContext,rank:number|null):EditorFeatureIntent|undefined{
 if(now.blocked||!now.alive||now.waiting||!now.editing||!now.id||now.currentId!==now.id||now.source?.id!==now.id||now.source.revision!==now.revision||!Number.isSafeInteger(now.revision)||now.revision<1||!rankValid(rank))return;
 const saved=savedSnapshot(now.source);if(!saved)return;
 return {path:now.path,visit:now.visit,read:now.read,id:now.id,revision:now.revision,rank,saved};
}
export function editorFeatureCurrent(intent:EditorFeatureIntent,now:EditorFeatureContext):boolean{
 if(!now.alive||now.waiting||!now.editing||now.path!==intent.path||now.visit!==intent.visit||now.read!==intent.read||now.id!==intent.id||now.currentId!==intent.id||now.revision!==intent.revision||now.source?.id!==intent.id||now.source.revision!==intent.revision)return false;
 const saved=savedSnapshot(now.source);
 return !!saved&&saved.rank===intent.saved.rank&&sameSaved(intent.saved,saved);
}
/** An exact rank acknowledgement may reconcile the revision/placement only.
 * The local working form is intentionally not an input or returned patch. */
export function editorFeatureAcknowledgement(intent:EditorFeatureIntent,now:EditorFeatureContext,reply:FeatureRow|null|undefined):EditorFeatureDecision{
 if(!editorFeatureCurrent(intent,now))return {kind:'ignore'};
 if(!reply||reply.id!==intent.id||!Number.isSafeInteger(reply.revision)||reply.revision!==intent.revision+1||reply.featured_rank!==intent.rank)return {kind:'read-required'};
 const ack=savedSnapshot(reply);
 if(!ack||!sameSaved(intent.saved,ack))return {kind:'read-required'};
 return {kind:'install',revision:reply.revision,rank:reply.featured_rank};
}
