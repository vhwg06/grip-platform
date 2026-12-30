export type BusinessReadState<T> =
 | {status:'loading'}
 | {status:'ready';data:T}
 | {status:'error';message:string};

/** Each current business/route read owns its result. Starting a new read
 * publishes no previous data, and a failed read is not an empty success. */
export function createBusinessRequestLoader<T>(
 publish:(state:BusinessReadState<T>)=>void,
 describeError:(error:unknown)=>string
){
 let generation=0;
 function cancel(){generation++;}
 async function load(read:()=>Promise<T>){
  const stamp=++generation;
  publish({status:'loading'});
  try{
   const data=await read();
   if(stamp===generation)publish({status:'ready',data});
  }catch(error){
   if(stamp===generation)publish({status:'error',message:describeError(error)||'Chưa tải được yêu cầu doanh nghiệp.'});
  }
 }
 return {load,cancel};
}
