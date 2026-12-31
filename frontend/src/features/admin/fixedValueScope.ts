/** The Fixed GET returns rows, not a server revision; bind successful reads
 * to the local parent revision and editor visit that requested them. */
export type FixedScope={id:string;visit:number;read:number;revision:number};
export type FixedContext=FixedScope&{alive:boolean;readOnly:boolean};
export type FixedValue=string|boolean|{amount:number;unit:'mm'|'cm'};
export type FixedIntent={scope:FixedScope;definitionId:string;value:FixedValue};
export type FixedAck={definition_id:string;revision:number};
export function fixedSameVisit(scope:FixedScope,now:FixedContext):boolean{
 return now.alive&&scope.id===now.id&&scope.visit===now.visit;
}
export function fixedReadCurrent(scope:FixedScope,now:FixedContext):boolean{
 return fixedSameVisit(scope,now)&&scope.read===now.read&&scope.revision===now.revision;
}
export function fixedWriteCurrent(scope:FixedScope,now:FixedContext):boolean{
 return !now.readOnly&&fixedReadCurrent(scope,now);
}
export function fixedIntent(scope:FixedScope,definitionId:string,value:FixedValue):FixedIntent{
 return {scope:{...scope},definitionId,value:typeof value==='object'?{...value}:value};
}
export function fixedAckCurrent(intent:FixedIntent,now:FixedContext,ack:FixedAck|null|undefined):boolean{
 return fixedWriteCurrent(intent.scope,now)&&ack?.definition_id===intent.definitionId&&ack.revision===intent.scope.revision+1;
}
export function fixedPostAckReadCurrent(intent:FixedIntent,now:FixedContext):boolean{
 return fixedSameVisit(intent.scope,now)&&!now.readOnly&&now.read===intent.scope.read&&now.revision===intent.scope.revision+1;
}
