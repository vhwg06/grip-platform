type Intent={id:string;state:string;action:string;reason:string};
type Command={id:string;action:string;reason:string|null};
type Outcome={kind:'confirmed'}|{kind:'validation';message:string}|{kind:'stale'}|{kind:'uncertain'};
type Send=(command:Command)=>Promise<unknown>;

function targetState(intent:Intent):string|undefined{
 if(intent.state==='pending'&&intent.action==='approve')return 'published';
 if(intent.state==='pending'&&intent.action==='reject'&&intent.reason.trim())return 'rejected';
 if(intent.state==='published'&&intent.action==='hide'&&intent.reason.trim())return 'hidden';
}

/** Dispatch one explicit moderation command. No transport failure or conflict triggers another write. */
export async function moderateReviewOnce(intent:Intent,send:Send,statusOf:(error:unknown)=>number|undefined):Promise<Outcome>{
 const expected=targetState(intent);
 if(!intent.id||!expected)return {kind:'validation',message:'Kiểm tra thao tác và lý do kiểm duyệt.'};
 try{
  const result=await send({id:intent.id,action:intent.action,reason:intent.action==='approve'?null:intent.reason});
  if(result&&typeof result==='object'&&'id' in result&&'state' in result&&result.id===intent.id&&result.state===expected)return {kind:'confirmed'};
  return {kind:'uncertain'};
 }catch(error){
  const status=statusOf(error);
  // The moderation handler rejects invalid actions/reasons before mutation; conflicts mean the selected state is stale.
  if(status===400||status===422)return {kind:'validation',message:error instanceof Error?error.message:'Thao tác kiểm duyệt không hợp lệ.'};
  if(status===409)return {kind:'stale'};
  return {kind:'uncertain'};
 }
}
