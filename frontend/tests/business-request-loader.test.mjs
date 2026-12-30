import assert from 'node:assert/strict';
import test from 'node:test';
import {createBusinessRequestLoader} from '../src/features/accountbiz/business-request-loader.ts';

function deferred(){
 let resolve,reject;
 const promise=new Promise((ok,fail)=>{resolve=ok;reject=fail});
 return {promise,resolve,reject};
}
function harness(describe=e=>e.message){
 const history=[];
 const loader=createBusinessRequestLoader(state=>history.push(state),describe);
 return {history,loader,last:()=>history.at(-1)};
}

test('new scope loading and failure publish no previous successful data',async()=>{
 const {loader,last}=harness();
 await loader.load(async()=>({rows:['previous'],detail:null}));
 assert.deepEqual(last(),{status:'ready',data:{rows:['previous'],detail:null}});
 const next=deferred();
 const pending=loader.load(()=>next.promise);
 assert.deepEqual(last(),{status:'loading'});
 next.reject(new Error('current unavailable'));
 await pending;
 assert.deepEqual(last(),{status:'error',message:'current unavailable'});
});

test('abandoned success cannot overwrite current failure',async()=>{
 const {loader,last}=harness();
 const old=deferred();
 const pending=loader.load(()=>old.promise);
 await loader.load(async()=>{throw Error('current unavailable')});
 old.resolve({rows:['previous'],detail:null});
 await pending;
 assert.deepEqual(last(),{status:'error',message:'current unavailable'});
});

test('abandoned failure cannot overwrite current success',async()=>{
 const {loader,last}=harness();
 const old=deferred();
 const pending=loader.load(()=>old.promise);
 const current={rows:[],detail:{id:'current'}};
 await loader.load(async()=>current);
 old.reject(new Error('old failure'));
 await pending;
 assert.deepEqual(last(),{status:'ready',data:current});
});

test('cancel suppresses pending result and later read still works',async()=>{
 const {loader,last,history}=harness();
 const old=deferred();
 const pending=loader.load(()=>old.promise);
 loader.cancel();
 old.resolve({rows:['abandoned'],detail:null});
 await pending;
 assert.deepEqual(history,[{status:'loading'}]);
 await loader.load(async()=>({rows:[],detail:null}));
 assert.deepEqual(last(),{status:'ready',data:{rows:[],detail:null}});
});

test('empty success is distinguishable from failure and retry recovers',async()=>{
 const {loader,last}=harness(()=> '');
 await loader.load(async()=>{throw Error('unavailable')});
 assert.deepEqual(last(),{status:'error',message:'Chưa tải được yêu cầu doanh nghiệp.'});
 await loader.load(async()=>({rows:[],detail:null}));
 assert.deepEqual(last(),{status:'ready',data:{rows:[],detail:null}});
});
