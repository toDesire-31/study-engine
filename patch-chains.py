# -*- coding: utf-8 -*-
"""2026-11-16: LAYER CHAINS in drill-template.html (one-off patch; backup = drill-template.html.bak-2026-11-16-chains)."""
D = "<local-path><local folder>"
P = D + "drill-template.html"
h = open(P, encoding="utf-8").read()
assert "LAYER CHAINS" not in h, "already patched"


def sub(old, new, n=1):
    global h
    c = h.count(old)
    assert c == n, "expected %d, found %d: %s" % (n, c, old[:90])
    h = h.replace(old, new)


# ---- CSS
sub(""".teach{margin-top:12px;""", """/* layer chains: the 4-row chain card (after a miss, and on every chain question) and the step-chain rows */
.chn{margin-top:12px;padding:12px 14px;border:1px solid var(--lineS);border-radius:3px;background:var(--bg,transparent)}
.chn-t{font-family:var(--mo);font-size:10.5px;letter-spacing:.12em;text-transform:uppercase;font-weight:600;display:block;margin-bottom:8px;color:var(--ink2)}
.chn-r{display:grid;grid-template-columns:24px 1fr;gap:10px;padding:7px 8px;font-size:14.5px;line-height:1.5;border-left:3px solid var(--line);margin-left:2px}
.chn-r+.chn-r{margin-top:3px}
.chn-n{font-family:var(--mo);font-size:12px;font-weight:700;color:var(--ink2);padding-top:2px}
.chn-r.hi{border-left-color:var(--bad);background:var(--badS)}
.chn-r.ok{border-left-color:var(--ok)}
.chn-r.now{border-left-color:var(--acc);background:var(--accS)}
.chn-r.dim{opacity:.45}
.chn-r .tag{margin-left:8px}
.chn-r .ow{display:block;font-size:13.5px;color:var(--ink2);margin-top:3px}
.teach{margin-top:12px;""")

# ---- chips
sub("""    order:'<span class="chip c-order">Put in order</span>',""",
    """    order:'<span class="chip c-order">Put in order</span>',
    step:'<span class="chip c-order">Build the chain</span>',""")

# ---- helpers + the format picker, before buildFromItem
sub("""function buildFromItem(it){
  if(it.ty==='num'){""", r"""/* LAYER CHAINS (his rule 2026-11-16). A chain is ONE item (ty 'chain', it.ch = {id,k,n,L,S,D,sib,tb}) with 4 layers
   and 3 links (1>2, 2>3, 3>4). k 'p' = pharm (Body > Drug > Effect > Nurse), 'n' = non-pharm (Problem > What you see
   > Priority action > It worked when). L = full text, S = short form, D[layer] = [[distractor, why not], ...].
   Progress is kept PER LINK in the same rk / rw arrays matching tables use (tableProgress, 3 "rows"), so the chain
   is solid only when every link is right twice running and shaky while any link's latest answer was wrong.
   The question FORMAT follows the weakest link:
     weak   (missed / never right)  step chain (new screen), put in order
     okay   (right once)            blanks (4 dropdowns), word-bank cloze, true/false on one link
     strong (right twice or more)   reverse multiple choice, broken link, select-all, class table, NCLEX item if written
   Exam mode uses the strong formats only (a step chain shows answers step by step); the pre-test uses blanks.
   No typing, no open recall. A regular question tagged to a chain (it.ch = [chain id, layer 1-4]) shows that
   chain's card after a miss with its layer marked; My misses adds a "By layer" breakdown. */
const CHAINS={}; ITEMS.forEach((it,i)=>{ if(it.ty==='chain'&&!it.ret) CHAINS[it.ch.id]=it.ch; });
const CH_LAB={p:['Body','Drug','Effect','Nurse'],n:['Problem','What you see','Priority action','It worked when']};
const chLab=ch=>CH_LAB[ch.k]||CH_LAB.p;
function chainLv(id){ const c=BOX[id]; if(!c||!c.s||!c.rk||c.rk.length!==3) return [0,0,0]; return c.rk.map((k,i)=>c.rw[i]?0:Math.min(2,k)); }
// the chain card: hi = the layer (0-3) that broke, -1 for none
function chainCard(ch,hi){ const LB=chLab(ch);
  return `<div class="chn"><span class="chn-t">The chain &middot; ${ch.n}</span>${ch.L.map((t,j)=>
    `<div class="chn-r${hi===j?' hi':''}"><span class="chn-n">${j+1}</span><span><b>${LB[j]}:</b> ${t}${hi===j?'<span class="tag">broke here</span>':''}</span></div>`).join('')}</div>`; }
// the step-chain rows: layer 1 given, each answered layer marked, the current one open, later ones dimmed
function stepRows(q,st){ const ch=q.ch, LB=chLab(ch), done=st?st.i:0;
  return `<div class="chn-r ok"><span class="chn-n">1</span><span><b>${LB[0]}:</b> ${ch.L[0]}</span></div>`+q.steps.map((s,i)=>{
    if(i<done){ const g=st.ok[i]; return `<div class="chn-r ${g?'ok':'hi'}"><span class="chn-n">${s.j+1}</span><span><b>${LB[s.j]}:</b> ${ch.L[s.j]}${g?'':`<span class="tag">your pick: ${esc(st.pk[i])}</span>${s.xw[st.pk[i]]?`<span class="ow"><b>Why not:</b> ${s.xw[st.pk[i]]}</span>`:''}`}</span></div>`; }
    return `<div class="chn-r ${i===done?'now':'dim'}"><span class="chn-n">${s.j+1}</span><span><b>${LB[s.j]}:</b> ${i===done?'?':''}</span></div>`; }).join(''); }
function buildChain(it){
  const ch=it.ch, LB=chLab(ch), T=ch.S, c=(BID&&BOX[BID])||{}, lv=chainLv(BID), lo=Math.min(...lv);
  const t=pick([0,1,2].filter(i=>lv[i]===lo)), nm=`<b>${ch.n}</b>`, tier=(S&&S.exam)?2:lo;
  let F = (S&&S.lc) ? ['blanks'] : tier===0 ? (c.s?['step','order']:['step']) : tier===1 ? ['blanks','cloze','tf']
        : ['rev','broken','sata'].concat(ch.tb?['fill']:[]).concat(ch.nx?['nclex']:[]);
  if(F.length>1) F=F.filter(f=>f!==c.lf);
  const f=pick(F), four=j=>shuffle(ch.D[j].slice()).slice(0,4), X=ds=>{ const o={}; ds.forEach(d=>{ o[d[0]]=d[1]; }); return o; };
  const fin=(q,lj)=>Object.assign(q,{chain:1,cf:f,lk:t,lj:lj,ch:ch,why:q.why||''});
  if(f==='step'){
    const steps=[1,2,3].map(j=>{ const ds=four(j), r=placeCorrect(T[j],ds.map(d=>d[0])); return {j:j,opts:r.opts,correct:r.idx,xw:X(ds)}; });
    return fin({ty:'step',q:`Build the chain for ${nm}, one layer at a time.`,steps:steps,opts:steps[0].opts,correct:[steps[0].correct],xw:steps[0].xw},1);
  }
  if(f==='order'){ const sh=shuffleNew([0,1,2,3],true);
    return fin({ty:'order',q:`Put the chain for ${nm} in order, cause first.`,opts:sh.map(i=>T[i]),orig:sh},t+1); }
  if(f==='blanks'){ const ds=[0,1,2,3].map(j=>pick(ch.D[j])), bank=T.concat(ds.map(d=>d[0])).filter((x,i,a)=>a.indexOf(x)===i);
    const oo=shuffleRows(bank,[0,1,2,3]);
    return fin({ty:'blanks',q:`${nm}. `+LB.map(l=>`${l}: ______`).join(' &rarr; '),opts:oo.map(k=>bank[k]),correct:[0,1,2,3].map(ci=>oo.indexOf(ci)),xw:X(ds)},t+1); }
  if(f==='cloze'){ const ds=four(t+1), r=placeCorrect(T[t+1],ds.map(d=>d[0]),'bank');
    return fin({ty:'cloze',q:`${nm}. ${LB[t]}: ${T[t]} &rarr; ${LB[t+1]}: ______`,opts:r.opts,correct:[r.idx],xw:X(ds)},t+1); }
  if(f==='tf'){ const truth=wantTF(), d=pick(ch.D[t+1]);
    return fin(makeTF(`${nm}. ${LB[t]}: ${T[t]} &rarr; ${LB[t+1]}: ${truth?T[t+1]:d[0]}`,truth,truth?'':`${d[1]} The real link ends in: <b>${T[t+1]}</b>.`),t+1); }
  if(f==='rev'){
    if(t>=1&&ch.sib&&ch.sib.length>=3){ const ds=shuffle(ch.sib.slice()).slice(0,4), r=placeCorrect(ch.n,ds.map(d=>d[0]));
      return fin({ty:'mc',q:`${LB[t+1]}: <b>${T[t+1]}</b>. Which ${ch.k==='p'?'drug':'topic'} is this?`,opts:r.opts,correct:[r.idx],xw:X(ds)},t+1); }
    const ds=four(t), r=placeCorrect(T[t],ds.map(d=>d[0]));
    return fin({ty:'mc',q:`${nm}. ${LB[t+1]}: <b>${T[t+1]}</b>. What comes right before it in the chain?`,opts:r.opts,correct:[r.idx],xw:X(ds)},t);
  }
  if(f==='broken'){ const j=pick([t,t+1]), d=pick(ch.D[j]), xw={};
    const opts=T.map((s,i)=>`<b>${LB[i]}:</b> ${i===j?d[0]:s}`); opts.forEach((o,i)=>{ if(i!==j) xw[o]='This layer is right.'; });
    return fin({ty:'mc',q:`One layer in this chain for ${nm} is wrong. Which one?`,opts:opts,correct:[j],xw:xw,why:`${d[1]} The right layer: <b>${T[j]}</b>.`},j); }
  if(f==='sata'){ const right=shuffle([1,2,3]).slice(0,pick([2,3])), ds=shuffle([1,2,3].map(j=>pick(ch.D[j])).concat([pick(ch.D[pick([1,2,3])])]).filter((d,i,a)=>a.findIndex(x=>x[0]===d[0])===i)).slice(0,5-right.length);
    const all=right.map(j=>T[j]).concat(ds.map(d=>d[0])), sh=shuffleNew(all.map((_,i)=>i));
    return fin({ty:'sata',q:`Which belong in the chain for ${nm}? Select all that apply.`,opts:sh.map(i=>all[i]),correct:sh.map((o,n)=>o<right.length?n:-1).filter(i=>i>=0),xw:X(ds)},2); }
  if(f==='fill'){ const rows=shuffle(ch.tb.slice()).slice(0,5), optList=rows.map(r=>r[1]).filter((x,i,a)=>a.indexOf(x)===i), oo=shuffle(optList);
    return fin({ty:'fill',q:`Match each to its ${LB[2].toLowerCase()}.`,rows:rows.map(r=>({p:r[0],correct:oo.indexOf(r[1])})),opts:oo},2); }
  return fin(buildFromItem(ch.nx),3);
}
function buildFromItem(it){
  if(it.ty==='chain') return buildChain(it);
  if(it.ty==='num'){""")

# a true/false made from a chain link is the real question for that link, not a practice version
sub("if(q.tag==='tf' && !(p.kind==='item' && p.data.ty==='tf')) q.variant=true;",
    "if(q.tag==='tf' && !(p.kind==='item' && (p.data.ty==='tf'||p.data.ty==='chain'))) q.variant=true;")

# ---- cross-out + single pick on a step
sub("const canX=q=>(q.ty==='mc'||q.ty==='sata')&&q.tag!=='tf'&&q.opts.length>2;",
    "const canX=q=>(q.ty==='mc'||q.ty==='sata'||q.ty==='step')&&q.tag!=='tf'&&q.opts.length>2;")
sub("else st.sel = q.ty==='mc' ? [i] :", "else st.sel = (q.ty==='mc'||q.ty==='step') ? [i] :")

# ---- render: the step-chain screen
sub("""  let stemHtml=`<p class="stem">${q.q}</p>`, body='';
  if(q.ty==='mc'||q.ty==='sata'){""", """  let stemHtml=`<p class="stem">${q.q}</p>`, body='';
  if(q.ty==='step'){
    // STEP CHAIN: layer 1 is given; pick layer 2, then 3, then 4. Each Check marks that step and opens the next.
    const st=cur.st||(cur.st={i:0,ok:[],pk:[]}), s=q.steps[Math.min(st.i,q.steps.length-1)], xs=cur.x||[];
    q.opts=s.opts; q.correct=[s.correct]; q.xw=s.xw;
    body=`<div class="chn" id="stp" style="margin:0 0 14px">${stepRows(q,st)}</div>`+(st.i<q.steps.length?`<div class="opts" id="stpo">${s.opts.map((o,i)=>`
      <label class="opt rad hasx${cur.sel.includes(i)?' on':''}${xs.includes(i)?' xd':''}" data-i="${i}"><input type="radio" name="o"${cur.sel.includes(i)?' checked':''}>
      <span class="bx"><svg viewBox="0 0 12 12" fill="none" stroke="currentColor" stroke-width="2.3" stroke-linecap="round" stroke-linejoin="round"><path d="M2 6.5l2.5 2.5L10 3.5"/></svg></span>
      <span>${esc(o)}</span>${XBTN(xs.includes(i))}</label>`).join('')}</div>`:'');
  } else if(q.ty==='mc'||q.ty==='sata'){""")

# ---- scoring
sub("""  } else if(q.ty==='num'){
    const v=parseNum(cur.typed);
    if(v===null) return null;""", """  } else if(q.ty==='step'){
    const st=cur.st; if(!st||st.i<q.steps.length) return null;
    ok=st.ok.every(x=>x);
  } else if(q.ty==='num'){
    const v=parseNum(cur.typed);
    if(v===null) return null;""")
sub("""  const sc=(q.ty==='sata'&&q.tag!=='tf'&&!ok)?sataCredit(q,cur.sel):(q.ty==='fill'&&!ok)?fillCredit(q,cur.fill||{}):null;""",
    """  const sc=(q.ty==='sata'&&q.tag!=='tf'&&!ok)?sataCredit(q,cur.sel):(q.ty==='fill'&&!ok)?fillCredit(q,cur.fill||{})
    :(q.ty==='step'&&!ok)?{hit:cur.st.ok.filter(x=>x).length,bad:0,n:q.steps.length,step:true,pc:cur.st.ok.filter(x=>x).length/q.steps.length}:null;""")

# ---- recording: per-link progress
sub("""    if(Object.keys(res).length) tableProgress(cur.p.id,pr.length,res,k0,w0); }
""", """    if(Object.keys(res).length) tableProgress(cur.p.id,pr.length,res,k0,w0); }
  // layer chains: progress per link (res = {link: right?}); c.lf = the format just used, c.lm = misses per layer
  if(cur.p.kind==='item'&&cur.p.data.ty==='chain'){ const res={}, bad=[];
    if(q.ty==='step') q.steps.forEach((s,i)=>{ res[s.j-1]=!!cur.st.ok[i]; if(!cur.st.ok[i]) bad.push(s.j); });
    else if(q.cf==='blanks') q.correct.forEach((cc,j)=>{ const g=cur.fill[j]===cc, l=Math.max(0,j-1); res[l]=(res[l]!==false)&&g; if(!g) bad.push(j); });
    else { res[q.lk||0]=ok; if(!ok) bad.push(q.lj===undefined?1:q.lj); }
    tableProgress(cur.p.id,3,res,k0,w0);
    const cc=BOX[cur.p.id]; cc.lf=q.cf; cur.badL=bad.length?bad[0]:-1;
    if(bad.length){ cc.lm=cc.lm||[0,0,0,0]; bad.forEach(j=>{ cc.lm[j]=(cc.lm[j]||0)+1; }); }
    saveBox(); }
""")
sub("""  const c=BOX[cur.p.id], e=S.log[S.log.length-1]; if(xs.length) e.x=xs;""",
    """  const c=BOX[cur.p.id], e=S.log[S.log.length-1]; if(xs.length) e.x=xs;
  if(q.chain){ if(q.xw) e.xw=q.xw; if(q.ty==='step') e.why=`<div class="chn">${stepRows(q,cur.st)}</div>`; }""")

# ---- check(): step by step, then the chain card
sub("""  const q=cur.q; let ansLine='';
  const r=scoreCur();""", """  const q=cur.q; let ansLine='';
  if(q.ty==='step'){ const st=cur.st||(cur.st={i:0,ok:[],pk:[]});
    if(st.i<q.steps.length){ if(!cur.sel||!cur.sel.length) return;
      const s=q.steps[st.i]; st.ok.push(cur.sel[0]===s.correct); st.pk.push(s.opts[cur.sel[0]]); st.i++; cur.sel=[]; cur.x=[];
      if(st.i<q.steps.length){ saveSession(true); render(); return; } } }
  const r=scoreCur();""")
sub("""  const teachHtml=cpc?`<details class="teach"><summary>Review the concept: ${esc(cpc.t)}</summary>${conceptBody(cpc)}</details>`:'';
  saveSession();
""", """  let teachHtml=cpc?`<details class="teach"><summary>Review the concept: ${esc(cpc.t)}</summary>${conceptBody(cpc)}</details>`:'';
  // the chain card: on every chain question (the broken layer marked), and after a miss on a question tagged to a chain
  { const d=cur.p.kind==='item'?cur.p.data:null;
    const tg=!d?null:d.ty==='chain'?[d.ch.id,ok?-1:cur.badL]:(!ok&&Array.isArray(d.ch))?[d.ch[0],d.ch[1]-1]:null;
    if(tg&&CHAINS[tg[0]]&&q.ty!=='step') teachHtml+=chainCard(CHAINS[tg[0]],tg[1]); }
  saveSession();
  if(q.ty==='step'){ const sp=main.querySelector('#stp'), so=main.querySelector('#stpo'); if(sp) sp.innerHTML=stepRows(q,cur.st); if(so) so.remove(); }
""")
sub("""${sc.fill?`You matched ${sc.hit} of ${sc.n} rows correctly`:""",
    """${sc.step?`You got ${sc.hit} of ${sc.n} layers right`:sc.fill?`You matched ${sc.hit} of ${sc.n} rows correctly`:""")

# ---- My misses: By layer
sub("""  main.innerHTML=`<section class="card pad">
    <h2>My misses</h2>""", """  // BY LAYER (layer chains): which layer the misses fall on, from chain questions and questions tagged to a chain
  const LY=[0,0,0,0]; POOL.forEach(p=>{ const c=BOX[p.id], dd=p.data; if(!c||p.kind!=='item') return;
    if(dd.ty==='chain') (c.lm||[]).forEach((n,j)=>{ LY[j]+=n||0; }); else if(Array.isArray(dd.ch)&&c.m) LY[dd.ch[1]-1]+=c.m; });
  const lyT=LY.reduce((a,b)=>a+b,0), lyTop=LY.indexOf(Math.max(...LY));
  const LYN=['Body / problem','Drug / what you see','Effect and why / priority action','Nurse / how you know it worked'];
  const lyHtml=lyT>=5?`<h3 style="margin-top:22px">By layer</h3>
    <p class="muted" style="font-size:13px;margin:-2px 0 6px"><b>${pct(LY[lyTop]/lyT)}</b> of these misses are layer ${lyTop+1}.</p>
    ${LY.map((n,j)=>`<div class="pbrow"><span class="lab">${j+1} &middot; ${LYN[j]}<span class="sub">${n} miss${n===1?'':'es'}</span></span>
      <div class="mini"><i class="${j===lyTop?'low':''}" style="width:${Math.max(2,n/lyT*100)}%"></i></div><span class="bn">${pct(n/lyT)}</span></div>`).join('')}`:'';
  main.innerHTML=`<section class="card pad">
    <h2>My misses</h2>""")
sub("""    ${grpHtml?`<h3 style="margin-top:22px">By ${CONCEPTS.length?'concept':'topic'}</h3>${grpHtml}`:''}""",
    """    ${lyHtml}
    ${grpHtml?`<h3 style="margin-top:22px">By ${CONCEPTS.length?'concept':'topic'}</h3>${grpHtml}`:''}""")

open(P, "w", encoding="utf-8").write(h)
print("template patched", len(h))
