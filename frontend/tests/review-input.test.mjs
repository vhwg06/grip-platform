import assert from 'node:assert/strict';
import test from 'node:test';
import {reviewInput} from '../src/features/accountbiz/review-input.ts';

const invalid=(rating,title,body,fields)=>{
 const result=reviewInput(rating,title,body);
 assert.equal(result.ok,false);
 assert.deepEqual(Object.keys(result.errors),fields);
 for(const field of fields)assert.ok(result.errors[field]);
 assert.equal(Object.hasOwn(result,'fields'),false);
};

test('stars are exactly integers from one through five',()=>{
 for(const stars of [1,2,3,4,5])assert.equal(reviewInput(stars,'','Body').ok,true);
 for(const stars of [0,6,-1,1.5,NaN,Infinity,'5'])invalid(stars,'','Body',['rating']);
});

test('title is optional and body must contain at least one scalar after Rust White_Space trim',()=>{
 assert.deepEqual(reviewInput(5,' \u0085\u00a0 ',' \tBody\n '),{ok:true,fields:{rating:5,title:'',body:'Body'}});
 for(const body of ['', ' \t\n', '\u0085\u2003\u3000'])invalid(5,'',body,['body']);
 assert.equal(reviewInput(1,'','x').ok,true);
});

test('supplementary scalars at both exact maximum lengths are accepted, not UTF-16-truncated',()=>{
 const title='😀'.repeat(140),body='😀'.repeat(4000);
 assert.deepEqual(reviewInput(5,title,body),{ok:true,fields:{rating:5,title,body}});
 invalid(5,title+'x',body,['title']);
 invalid(5,title,body+'x',['body']);
 invalid(5,title+'x',body+'x',['title','body']);
});

test('combining sequences are not normalized and count scalar by scalar',()=>{
 const unit='e\u0301',title=unit.repeat(70),body=unit.repeat(2000);
 assert.deepEqual(reviewInput(4,title,body),{ok:true,fields:{rating:4,title,body}});
 invalid(4,title+'\u0301',body,['title']);
 invalid(4,title,body+'\u0301',['body']);
});

test('reject embedded NUL and lone surrogates in each field before transport',()=>{
 for(const text of ['A\0B','\0','A\uD800','\uDFFF','\uD800\uD800']){
  invalid(3,text,'body',['title']);
  invalid(3,'',text,['body']);
 }
 assert.deepEqual(reviewInput(3,'\uD83D\uDE00','A\uD83D\uDE00'),{ok:true,fields:{rating:3,title:'😀',body:'A😀'}});
});

test('Rust trimming preserves FEFF and all interior whitespace and text exactly',()=>{
 const title='\uFEFFTitle\uFEFF', body='Line  one\n \u0085 line two\uFEFF';
 assert.deepEqual(reviewInput(2,' \u0085'+title+'\u3000','\u2003'+body+'\u0085'),{ok:true,fields:{rating:2,title,body}});
 assert.deepEqual(reviewInput(2,'','\uFEFF'),{ok:true,fields:{rating:2,title:'',body:'\uFEFF'}});
});

test('simultaneous invalid fields retain distinct errors with no normalized payload',()=>{
 invalid(0,'x'.repeat(141),'\u0085',['rating','title','body']);
});
