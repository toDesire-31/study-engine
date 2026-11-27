// Runs the real functions from the built drill. Usage: node t.js <drill.html>
const fs=require('fs'),assert=require('assert');
const h=fs.readFileSync(process.argv[2],'utf8');
const grab=(a,b)=>{const i=h.indexOf(a);if(i<0)throw a;const j=h.indexOf(b,i);if(j<0)throw b;return h.slice(i,j);};
const src=[
 "let BOX={},CLOCK=0,CKEY='k',POOL=[];const saveBox=()=>{};const localStorage={setItem(){}};",
 grab('const isMissed=id=>','const timesSeen'),
 grab('const streak=id=>','// new = not answered yet'),
 grab('let TF3=null;','const statusCounts'),
 grab('const bump=(id,ok,variant)=>','// progress saved before the clock'),
 grab('const rowSync=c=>','const W=[3.5'),
 "return {BOX:()=>BOX,bump,status,streak,isMissed,tableProgress,markGuessed};"].join('\n');
const E=new Function(src)();
// same steps recordCur takes
const ans=(id,res,n=4,row)=>{const k0=E.streak(id),w0=E.isMissed(id);const full=row===undefined;
  const ok=full?Object.values(res).every(Boolean)&&Object.keys(res).length===n:res[row];
  E.bump(id,ok,!full);E.tableProgress(id,n,res,k0,w0);};
const all=v=>({0:v,1:v,2:v,3:v});
// 1. four right single-row questions then a second pass reaches solid
ans('a',{0:true},4,0);ans('a',{1:true},4,1);ans('a',{2:true},4,2);assert.equal(E.status('a'),'new');
ans('a',{3:true},4,3);assert.equal(E.status('a'),'once');
[0,1,2,3].forEach(r=>ans('a',{[r]:true},4,r));assert.equal(E.status('a'),'solid');
// 2. partial table = shaky miss; missed row fixed twice = solid, other rows keep progress
ans('b',all(true));ans('b',all(true));assert.equal(E.status('b'),'solid');
ans('b',{0:true,1:true,2:true,3:false});assert.equal(E.status('b'),'shaky');assert.equal(E.BOX().b.m,1);
ans('b',{3:true},4,3);assert.equal(E.status('b'),'once');
ans('b',{3:true},4,3);assert.equal(E.status('b'),'solid');
// 3. full table right twice from nothing
ans('c',all(true));assert.equal(E.status('c'),'once');ans('c',all(true));assert.equal(E.status('c'),'solid');
// 4. row miss on a solid table = shaky, and only that row restarts
ans('d',all(true));ans('d',all(true));ans('d',{2:false},4,2);assert.equal(E.status('d'),'shaky');assert.deepEqual(E.BOX().d.rk,[2,2,0,2]);
// 5. older progress is carried over
E.BOX().e={s:2,k:1,w:0,b:1,m:0};ans('e',all(true));assert.equal(E.status('e'),'solid');
// 6. guessing one row sends back only that row
ans('f',all(true));ans('f',all(true));E.markGuessed('f',1);assert.equal(E.status('f'),'shaky');assert.deepEqual(E.BOX().f.rk,[2,0,2,2]);
// 7. select-all: partial = miss, two full rights = solid
E.bump('g',false);assert.equal(E.status('g'),'shaky');E.bump('g',true);assert.equal(E.status('g'),'once');E.bump('g',true);assert.equal(E.status('g'),'solid');
// 8. MC unchanged
E.bump('h',true);E.bump('h',true);assert.equal(E.status('h'),'solid');
console.log('all 8 passed');
