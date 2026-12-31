import assert from 'node:assert/strict';
import test from 'node:test';
import {accountProfileInput,accountAddressInput} from '../src/features/accountbiz/account-field-validation.ts';

test('profile requires a nonblank name, keeps optional contact and trims only outer Unicode whitespace',()=>{
 assert.deepEqual(accountProfileInput('  Synthetic  ','  '),{ok:true,fields:{display_name:'Synthetic',phone:''}});
 assert.deepEqual(accountProfileInput('\u0085Synthetic  Name\u0085','  090 123 4567  '),{ok:true,fields:{display_name:'Synthetic  Name',phone:'090 123 4567'}});
 assert.deepEqual(accountProfileInput(' \u0085 ','0901234567'),{ok:false,message:'Vui lòng nhập họ tên.'});
});

test('profile accepts the exact backend scalar bounds rather than counting astral characters twice',()=>{
 const name='😀'.repeat(120),phone='é'.repeat(24);
 assert.deepEqual(accountProfileInput(name,phone),{ok:true,fields:{display_name:name,phone}});
 assert.equal(accountProfileInput(name+'a',phone).ok,false);
 assert.equal(accountProfileInput(name,phone+'a').ok,false);
 assert.equal(accountProfileInput('A\0B','').ok,false);
 assert.equal(accountProfileInput('A\uD800','').ok,false);
});

test('saved delivery fields preserve interior content and do not invent or rewrite ownership/default data',()=>{
 assert.deepEqual(accountAddressInput(' Home ',' Synthetic contact ',' Street  line\nSecond line '),{ok:true,fields:{label:'Home',contact:'Synthetic contact',address:'Street  line\nSecond line'}});
 for(const fields of [['','Contact','Street'],['Home',' ','Street'],['Home','Contact','  ']])assert.equal(accountAddressInput(...fields).ok,false);
});

test('saved delivery label/contact/street respect individual exact scalar limits',()=>{
 const values=['😀'.repeat(60),'é'.repeat(120),'😀'.repeat(300)];
 assert.equal(accountAddressInput(...values).ok,true);
 for(let i=0;i<3;i++){const invalid=[...values];invalid[i]+='a';assert.equal(accountAddressInput(...invalid).ok,false)}
 assert.equal(accountAddressInput('Home','Contact','A\0B').ok,false);
});
