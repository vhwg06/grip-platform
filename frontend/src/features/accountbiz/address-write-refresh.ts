export type AddressWriteRefreshResult<T> =
 | {status:'write-unconfirmed';error:unknown}
 | {status:'written';data:T}
 | {status:'written-refresh-failed';error:unknown};

/** An acknowledged write is not a failed write merely because its separate
 * canonical read is temporarily unavailable. Never repeat the write here. */
export async function addressWriteThenRefresh<T>(
 write:()=>Promise<unknown>,refresh:()=>Promise<T>,onWritten:()=>void
):Promise<AddressWriteRefreshResult<T>>{
 try{await write();}
 catch(error){return {status:'write-unconfirmed',error};}
 onWritten();
 try{return {status:'written',data:await refresh()};}
 catch(error){return {status:'written-refresh-failed',error};}
}
