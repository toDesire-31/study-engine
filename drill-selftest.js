/* Drill self-test (2026-11-06). Paste into the page of a built drill served on localhost (never the published artifact):
   it answers real sessions through the real code. Wipes this drill's local progress. Result: window.__T. */
(async()=>{
const T={errs:[],res:{}}; window.__T=T;
window.addEventListener('error',e=>T.errs.push('onerror '+e.message));
window.addEventListener('unhandledrejection',e=>T.errs.push('reject '+e.reason));
const ce=console.error; console.error=(...a)=>{T.errs.push('console '+a.join(' ').slice(0,200)); ce(...a);};
BOX={}; CLOCK=0; START=-1; WIN=null; S=null; cur=null; THINK=false;
const ALL=UNITS.map(u=>u.id);
const wrongIdx=(n,c)=>{for(let i=0;i<n;i++) if(!c.includes(i)) return i; return 0;};
function answer(right){
  const q=cur.q; cur.thinkUntil=0;
  if(q.ty==='fill'){ cur.fill={}; q.rows.forEach((r,i)=>cur.fill[i]=(right||i>0)?r.correct:wrongIdx(q.opts.length,[r.correct])); }
  else if(q.ty==='blanks'){ cur.fill={}; q.correct.forEach((c,i)=>cur.fill[i]=right?c:wrongIdx(q.opts.length,[c])); }
  else if(q.ty==='order'){ const inv=[]; q.orig.forEach((o,d)=>inv[o]=d); cur.seq=right?inv:inv.slice().reverse(); }
  else if(q.ty==='num'){ const v=right?q.ans:q.ans*3+1; cur.typed=String(v); const i=main.querySelector('input[type=text],input[inputmode],.numans'); if(i) i.value=String(v); }
  else cur.sel=right?q.correct.slice():[wrongIdx(q.opts.length,q.correct)];
}
const done=()=>S.done||(S.len&&S.n>=S.len)||(S.queue&&!S.queue.length&&cur&&cur.answered);
function run(acc){ let g=0; const ids=[];
  while(g++<600){ if(!cur) break; if(!main.querySelector('#fb')){ cur.taught=true; S.lastTaught=cur.p.cp; render(); } answer(Math.random()<acc); const n0=S.n; check();
    // a chain STEP question / NGN case study is checked once per layer or part (up to 6): answer until it is graded
    for(let k=0;S.n===n0&&cur&&cur.q.ty==='step'&&k<8;k++){ answer(Math.random()<acc); check(); }
    if(S.n===n0){ T.errs.push('not graded '+cur.q.ty+' '+cur.p.id); cur.answered=true; S.n++; }
    ids.push(cur.p.id); const last=done(); next(); if(last) break; }
  return ids; }
const sess=(u,len,f,acc)=>{ const ok=startSession(u,len,f); if(!ok) return []; return run(acc); };
const age=d=>Object.values(BOX).forEach(c=>{ if(c&&c.at) c.at-=d*864e5; });
const overlap=(a,b)=>{const s=new Set(a); return b.filter(x=>s.has(x)).length;};
const unseen=()=>POOL.filter(p=>!timesSeen(p.id)).length;
try{
 // A: back-to-back mixed sessions, same day, unseen questions left
 let prev=null; const A=[];
 for(let i=0;i<6;i++){ const u0=unseen(); const ids=sess(ALL,20,null,.75); A.push({n:ids.length,rep:prev?overlap(prev,ids):0,unseenBefore:u0}); prev=ids; }
 T.res.A=A;
 // B: a session started and left empty must not erase the window
 const before=prev; startSession(ALL,20,null); S=null; cur=null; clearSession(); const b=sess(ALL,20,null,.75); T.res.B=overlap(before,b);
 // <local-path>mall topic runs out of unseen, still fills
 const one=[ALL[ALL.length-1]], sz=POOL.filter(p=>p.u===one[0]).length; const c1=sess(one,20,null,.8), c2=sess(one,20,null,.8), c3=sess(one,20,null,.8);
 T.res.C={size:sz,lens:[c1.length,c2.length,c3.length],rep12:overlap(c1,c2),rep23:overlap(c2,c3)};
 // D: next day, due items return, solid ones wait
 age(1); const d=plan(ALL,20,NOF); T.res.D=d.cnt; const dS=d.ids.filter(id=>status(id)==='solid').length; T.res.Dsolid=dS;
 sess(ALL,20,null,.8);
 // E: last pass, 20 weakest twice
 const e1=sess(ALL,20,normFilters({lastpass:true}),.6), e2=sess(ALL,20,normFilters({lastpass:true}),.6); T.res.E={n:[e1.length,e2.length],rep:overlap(e1,e2)};
 // F: other modes and screens
 T.res.missed=sess(ALL,10,normFilters({missed:true}),.7).length;
 cur=null; T.res.pre=startLevelCheck(); T.res.preN=run(.7).length;
 const ok=startFix(null); T.res.fix=ok?run(.8).length:'none';
 age(3); T.res.due=reviewInfo().due.length; const rv=startReview(); T.res.rev=rv?run(.8).length:'none';
 // endless: 30 answers then finish
 startSession(ALL,0,null); let g=0,e=[]; while(g++<30&&cur){ answer(true); check(); e.push(cur.p.id); next(); } T.res.endless={n:e.length,uniq:new Set(e).size}; summary();
 // exam
 startSession(ALL,20,normFilters({exam:true})); T.res.examQ=S.eq&&S.eq.length;
 S.eq.forEach(x=>{ const q=x.q; cur={q:q,p:POOL.find(p=>p.id===x.pid)}; answer(true); x.sel=cur.sel; x.fill=cur.fill; x.seq=cur.seq; x.typed=cur.typed; });
 const b2=document.createElement('button'); b2.dataset.armed='1'; submitExam(b2); T.res.examDone=S.n;
 for(const f of ['setup','showHistory','showPatterns','showMixups','showFix','showFixMisses','showMisses','showReview']){ if(typeof window[f]==='function'||eval('typeof '+f)==='function'){ try{ eval(f+'()'); T.res['ok_'+f]=main.innerHTML.length; }catch(x){ T.errs.push(f+': '+x.message); } } }
 T.res.counts=statusCounts(POOL);
}catch(x){ T.errs.push('THROW '+x.message+' @ '+(x.stack||'').split('\n').slice(1,4).join(' | ')); }
T.done=true;
})();
