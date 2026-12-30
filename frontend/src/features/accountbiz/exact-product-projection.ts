/** Saved and Review references identify the exact ProductModel ID, not a matching slug alias. */
export function exactProductProjection<T extends {id:string}>(requestedId:string,projection:T):T|undefined{
 return requestedId&&projection.id===requestedId?projection:undefined;
}
