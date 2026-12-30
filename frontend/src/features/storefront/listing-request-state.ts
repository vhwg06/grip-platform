/** Results and counts belong to the exact filter request that produced them. */
export function listingRequestState(currentKey:string,loadedKey:string,failedKey:string):'ready'|'pending'|'failed'{
 if(loadedKey===currentKey)return 'ready';
 if(failedKey===currentKey)return 'failed';
 return 'pending';
}
