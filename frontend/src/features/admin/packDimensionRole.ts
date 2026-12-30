type DefinitionRoleMeta={value_kind:string|null;target_kind:string|null};
/** The Pack role is a selling-unit identity, not arbitrary display data.
 * The server rechecks the actual definition, reference kind and activity. */
export function canUsePackDimensionRole(role:string,definition:DefinitionRoleMeta|undefined):boolean{
 return role!=='pack'||(definition?.value_kind==='master_reference'&&definition.target_kind==='pack');
}
