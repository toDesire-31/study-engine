/* Study App themes. Inlined into app-shell.html by build-app.py (placeholder __THEMES__).
   Each theme gives ~13 base colors; every other token (box tints, status tints, text-on-fill colors) is derived,
   and text colors are auto-fitted to >= 4.5:1 against the surfaces they sit on. Paper is explicit (the original look). */
var NSTheme=(function(){
  function rgb(h){h=h.replace('#','');if(h.length===3)h=h.replace(/./g,'$&$&');return [parseInt(h.substr(0,2),16),parseInt(h.substr(2,2),16),parseInt(h.substr(4,2),16)];}
  function hex(a){return '#'+a.map(function(v){v=Math.max(0,Math.min(255,Math.round(v)));return (v<16?'0':'')+v.toString(16)}).join('').toUpperCase();}
  function mix(a,b,t){var x=rgb(a),y=rgb(b);return hex([x[0]+(y[0]-x[0])*t,x[1]+(y[1]-x[1])*t,x[2]+(y[2]-x[2])*t]);}
  function lum(h){var c=rgb(h).map(function(v){v/=255;return v<=.03928?v/12.92:Math.pow((v+.055)/1.055,2.4)});return .2126*c[0]+.7152*c[1]+.0722*c[2];}
  function cr(a,b){var l1=lum(a),l2=lum(b);if(l1<l2){var t=l1;l1=l2;l2=t;}return (l1+.05)/(l2+.05);}
  function minCr(c,bgs){return Math.min.apply(null,bgs.map(function(b){return cr(c,b)}));}
  /* nudge fg toward black (light theme) or white (dark theme) until it clears min on every bg */
  function fit(fg,bgs,min,dark){var c=fg,i=0;while(minCr(c,bgs)<min&&i++<40)c=mix(c,dark?'#FFFFFF':'#000000',.06);return c;}
  function onFill(fill){return cr('#FFFFFF',fill)>=cr('#000000',fill)?'#FFFFFF':'#000000';}

  var LBOX={pri:'#B3261E',pt:'#1E7B45',fib:'#1F5FB0',key:'#7A5800',keyB:'#B8860B',mn:'#6E45B0',trap:'#C2410C',out:'#0E6E73',miss:'#8E3A7A'};
  var DBOX={pri:'#FF9189',pt:'#6FD39A',fib:'#7DB3FF',key:'#E6C15A',keyB:'#E6C15A',mn:'#B79CF2',trap:'#FF9A6B',out:'#5FD0D6',miss:'#E79BD0'};
  var FONTS={
    fraunces:{dp:'Fraunces',q:['Fraunces:wght@600;700'],fb:'ui-serif,Georgia,serif'},
    lora:{dp:'Lora',q:['Lora:wght@600;700'],fb:'ui-serif,Georgia,serif'},
    grotesk:{dp:'Space Grotesk',q:['Space+Grotesk:wght@500;700'],fb:'system-ui,sans-serif'},
    inter:{dp:'Inter',bd:'Inter',q:['Inter:wght@400;500;600;700'],fb:'system-ui,sans-serif'},
    atkinson:{dp:'Atkinson Hyperlegible',bd:'Atkinson Hyperlegible',q:['Atkinson+Hyperlegible:wght@400;700'],fb:'system-ui,sans-serif'},
    classic:{dp:'Spectral',bd:'IBM Plex Sans',q:['Spectral:wght@600;700','IBM+Plex+Sans:wght@400;500;600'],fb:'ui-serif,Georgia,serif',fbB:'system-ui,sans-serif'},
    lexend:{dp:'Lexend',bd:'Lexend',q:['Lexend:wght@400;500;600;700'],fb:'system-ui,sans-serif'},
    nunito:{dp:'Nunito',bd:'Nunito',q:['Nunito:wght@400;600;700;800'],fb:'system-ui,sans-serif'},
    merriweather:{dp:'Merriweather',bd:'Merriweather',q:['Merriweather:wght@400;700'],fb:'ui-serif,Georgia,serif'},
    literata:{dp:'Literata',bd:'Literata',q:['Literata:wght@400;600;700'],fb:'ui-serif,Georgia,serif'},
    grotesk2:{dp:'Space Grotesk',bd:'Space Grotesk',q:['Space+Grotesk:wght@400;500;700'],fb:'system-ui,sans-serif'}
  };
  /* Font + text size are their own choices (his ask 11/26: "Readable" as a theme made no sense). They work with any theme. */
  var FONT_CHOICES=[
    {id:'theme',name:'Theme default',note:'Matches the theme'},
    {id:'classic',name:'Classic',note:'Spectral + IBM Plex'},
    {id:'atkinson',name:'Atkinson Hyperlegible',note:'Built for easy reading'},
    {id:'lexend',name:'Lexend',note:'Wide, calm letters'},
    {id:'inter',name:'Inter',note:'Clean and modern'},
    {id:'nunito',name:'Nunito',note:'Soft and rounded'},
    {id:'grotesk2',name:'Space Grotesk',note:'Techy and sharp'},
    {id:'merriweather',name:'Merriweather',note:'Sturdy serif'},
    {id:'literata',name:'Literata',note:'Book-style serif'}
  ];
  var SIZES=[{id:'s',name:'Small',z:.94},{id:'m',name:'Default',z:1},{id:'l',name:'Large',z:1.12},{id:'xl',name:'Extra large',z:1.25}];
  function resolve(themeId,fontId,sizeId){
    var t=byId(themeId),r={},k;for(k in t)r[k]=t[k];
    if(fontId&&fontId!=='theme'&&FONTS[fontId])r.font=FONTS[fontId];
    r.fontId=FONTS[fontId]?fontId:'theme';
    var z=1;SIZES.forEach(function(x){if(x.id===sizeId){z=x.z;r.sizeId=x.id;}});if(!r.sizeId)r.sizeId='m';r.zoom=z;
    return r;
  }
  function T(id,name,dark,b,font){b.id=id;b.name=name;b.dark=dark;b.font=font?FONTS[font]:null;return b;}
  var THEMES=[
    T('paper','Paper',false,{bg:'#FFFFFF',surface:'#FFFFFF',s2:'#F4F4F4',ink:'#000000',ink2:'#333333',ink3:'#666666',line:'#E0E0E0',lineS:'#B0B0B0',acc:'#1F5FB0',ok:'#1E7B45',bad:'#B3261E',warn:'#8A5A00',gold:'#B8860B'}),
    T('ivory','Ivory',false,{bg:'#FBF7EE',surface:'#FFFDF8',s2:'#F2ECDD',ink:'#1F1A12',ink2:'#3E372B',ink3:'#6A6253',line:'#E4DCC8',lineS:'#C2B79C',acc:'#2F5D8A',ok:'#2E7D4F',bad:'#B3261E',warn:'#8A5A00',gold:'#B8860B'},'fraunces'),
    T('sage','Sage',false,{bg:'#F3F7F2',surface:'#FBFDFA',s2:'#E5EDE3',ink:'#14261A',ink2:'#2F4636',ink3:'#587060',line:'#D3DFD0',lineS:'#A9BDA8',acc:'#2E6B4A',ok:'#1E7B45',bad:'#B3261E',warn:'#8A5A00',gold:'#B8860B'}),
    T('ocean','Ocean',false,{bg:'#EEF6FA',surface:'#FAFDFE',s2:'#DDEBF2',ink:'#0B2540',ink2:'#23405C',ink3:'#4F6D86',line:'#CBDDE8',lineS:'#9DB9CB',acc:'#0B6FA4',ok:'#1E7B45',bad:'#B3261E',warn:'#8A5A00',gold:'#B8860B'}),
    T('lavender','Lavender',false,{bg:'#F5F2FB',surface:'#FDFCFF',s2:'#E9E3F5',ink:'#231A3A',ink2:'#413658',ink3:'#6B6285',line:'#DDD5EE',lineS:'#B5A9D1',acc:'#6B45C7',ok:'#1E7B45',bad:'#B3261E',warn:'#8A5A00',gold:'#B8860B'}),
    T('rose','Rose',false,{bg:'#FDF3F4',surface:'#FFFBFB',s2:'#F7E1E4',ink:'#3A151D',ink2:'#5A2D37',ink3:'#85565F',line:'#F0D2D7',lineS:'#D5A9B1',acc:'#B03A5B',ok:'#1E7B45',bad:'#B3261E',warn:'#8A5A00',gold:'#B8860B'},'lora'),
    T('sand','Sand',false,{bg:'#F6F1E7',surface:'#FCFAF4',s2:'#EBE3D2',ink:'#2B2418',ink2:'#4A4030',ink3:'#72675A',line:'#E1D7C1',lineS:'#BDB099',acc:'#A0522D',ok:'#2E7D4F',bad:'#B3261E',warn:'#8A5A00',gold:'#B8860B'}),
    T('scrubs','Scrubs',false,{bg:'#EAF7F6',surface:'#F8FEFD',s2:'#D5EEEC',ink:'#08302F',ink2:'#1F4C4B',ink3:'#4A7372',line:'#C2E2E0',lineS:'#92C2BF',acc:'#0F8B8D',ok:'#1E7B45',bad:'#B3261E',warn:'#8A5A00',gold:'#B8860B'}),
    T('sepia','Sepia',false,{bg:'#F4ECD8',surface:'#FAF4E4',s2:'#E8DDC2',ink:'#3B2F1E',ink2:'#5A4A33',ink3:'#7D6B4F',line:'#DDD0B1',lineS:'#BBA982',acc:'#8B4A1C',ok:'#3F7A3A',bad:'#A8321F',warn:'#8A5A00',gold:'#B8860B'}),
    T('slate','Slate',true,{bg:'#1B2028',surface:'#232A34',s2:'#2C3541',ink:'#ECEFF4',ink2:'#C5CCD6',ink3:'#98A3B3',line:'#36404D',lineS:'#566273',acc:'#7FB2FF',ok:'#6FD39A',bad:'#FF8F86',warn:'#E6B450',gold:'#E6C15A'}),
    T('midnight','Midnight',true,{bg:'#0C1426',surface:'#131D36',s2:'#1B2745',ink:'#E8EEFF',ink2:'#BFCBE8',ink3:'#8E9DC2',line:'#26345A',lineS:'#3F507E',acc:'#7AA8FF',ok:'#6FD39A',bad:'#FF8F86',warn:'#E6B450',gold:'#E6C15A'},'grotesk'),
    T('forest','Forest',true,{bg:'#0F1C15',surface:'#16271D',s2:'#1E3326',ink:'#E6F2E9',ink2:'#BCD3C2',ink3:'#8CA895',line:'#2A4233',lineS:'#43614D',acc:'#6FD08C',ok:'#6FD39A',bad:'#FF8F86',warn:'#E6B450',gold:'#E6C15A'}),
    T('espresso','Espresso',true,{bg:'#1C1511',surface:'#261D17',s2:'#32261E',ink:'#F3E9DF',ink2:'#D3C2B3',ink3:'#A8957F',line:'#3E2F25',lineS:'#5E4A3B',acc:'#E0A36B',ok:'#7FCB92',bad:'#FF9086',warn:'#E6B450',gold:'#E6C15A'}),
    T('plum','Plum',true,{bg:'#1A1222',surface:'#241A2F',s2:'#2F2340',ink:'#F2E9FA',ink2:'#D0C2E0',ink3:'#A394BA',line:'#3A2C4E',lineS:'#594770',acc:'#C79BFF',ok:'#6FD39A',bad:'#FF8F9A',warn:'#E6B450',gold:'#E6C15A'}),
    T('graphite','Graphite',true,{bg:'#000000',surface:'#0E0E0E',s2:'#1A1A1A',ink:'#F2F2F2',ink2:'#C8C8C8',ink3:'#9A9A9A',line:'#262626',lineS:'#4A4A4A',acc:'#6AA9FF',ok:'#6FD39A',bad:'#FF8F86',warn:'#E6B450',gold:'#E6C15A'},'inter'),
    T('contrast','High contrast',true,{bg:'#000000',surface:'#000000',s2:'#161616',ink:'#FFFFFF',ink2:'#FFFFFF',ink3:'#E2E2E2',line:'#8A8A8A',lineS:'#FFFFFF',acc:'#FFD400',ok:'#5CFF9A',bad:'#FF8A80',warn:'#FFC247',gold:'#FFD400'})
  ];
  var PAPER_EXTRA={okM:'#86C79A',okS:'#DDF3E4',badS:'#FBE8E6',warnS:'#FAF0DA',accS:'#E5EDFA',goldS:'#FFF4CC',goldD:'#7A5800',onink:'#FFFFFF',inkH:'#222222',hl:'#FFE07A',onok:'#FFFFFF',onbad:'#FFFFFF',
    sh:'0 1px 2px rgba(0,0,0,.06),0 6px 20px rgba(0,0,0,.06)',
    pri:'#B3261E',priS:'#FDF4F3',pt:'#1E7B45',ptS:'#F2FAF5',fib:'#1F5FB0',fibS:'#F3F7FD',key:'#7A5800',keyB:'#B8860B',keyS:'#FFF8DD',mn:'#6E45B0',mnS:'#F6F2FC',trap:'#C2410C',trapS:'#FDF3EE',out:'#0E6E73',outS:'#EFF8F8',miss:'#8E3A7A',missS:'#FAF1F7'};

  function vars(t){
    var d=t.dark,v={},k;
    ['bg','surface','s2','ink','ink2','ink3','line','lineS'].forEach(function(n){v[n]=t[n]});
    var bgs=[t.bg,t.surface,t.s2];
    if(t.id==='paper'){v.acc=t.acc;v.ok=t.ok;v.bad=t.bad;v.warn=t.warn;v.gold=t.gold;for(k in PAPER_EXTRA)v[k]=PAPER_EXTRA[k];return v;}
    v.ink2=fit(t.ink2,bgs,7,d);v.ink3=fit(t.ink3,bgs,4.6,d);
    var wash=d?.16:.08;
    function tint(c){return mix(t.surface,c,wash);}
    function col(c,min){var s=tint(c);return fit(c,bgs.concat([s]),min||4.5,d);}
    v.acc=fit(t.acc,bgs,4.5,d);v.accS=mix(t.surface,v.acc,d?.2:.1);
    v.ok=col(t.ok);v.okS=tint(v.ok);v.okM=mix(t.bg,v.ok,.55);
    v.bad=col(t.bad);v.badS=tint(v.bad);
    v.warn=col(t.warn);v.warnS=tint(v.warn);
    v.gold=t.gold;v.goldS=mix(t.surface,t.gold,d?.2:.22);v.goldD=fit(d?'#F0D080':'#7A5800',bgs.concat([v.goldS]),4.5,d);
    v.onink=t.bg;v.inkH=mix(t.ink,t.bg,.18);
    v.hl=d?mix(t.bg,'#E6B800',.4):mix(t.surface,'#FFD84D',.75);
    v.onok=onFill(v.ok);v.onbad=onFill(v.bad);
    v.sh=d?'0 1px 2px rgba(0,0,0,.5),0 6px 20px rgba(0,0,0,.35)':'0 1px 2px rgba(0,0,0,.06),0 6px 20px rgba(0,0,0,.06)';
    var B=d?DBOX:LBOX;
    ['pri','pt','fib','mn','trap','out','miss'].forEach(function(n){v[n]=col(B[n]);v[n+'S']=tint(v[n]);});
    v.key=col(B.key);v.keyB=B.keyB;v.keyS=tint(B.keyB);v.key=fit(v.key,bgs.concat([v.keyS]),4.5,d);
    return v;
  }
  function decl(v,t){
    var s='',k;for(k in v)s+='--'+k+':'+v[k]+';';
    s+='color-scheme:'+(t.dark?'dark':'light')+';';return s;
  }
  function fontCss(t){
    var f=t.font,s='';
    if(f){
      s+='--dp:"'+f.dp+'",'+f.fb+';';
      if(f.bd)s+='--bd:"'+f.bd+'",'+(f.fbB||f.fb)+';';
    }
    return s;
  }
  /* overrides for hard-coded colors inside drills/guides. Selectors get an "html " prefix so they beat the pages' own rules. */
  var OV=[
    ['.xo[aria-pressed="true"],.seg button.on,.btn.primary,.calcbtn[aria-expanded="true"],.calc button.eq,.chip-w.on,.oitem.on .onum,.eqn.done,.tabs a.on,.wo-bar button.on,.bx','color:var(--onink)'],
    ['.btn.danger','color:var(--onbad)'],
    ['.oitem.hit .onum','color:var(--onok)'],['.oitem.wrong .onum','color:var(--onbad)'],
    ['.c-cloze','background:var(--mnS);color:var(--mn);border-color:var(--mn)'],
    ['.c-fill,.c-blanks','background:var(--trapS);color:var(--trap);border-color:var(--trap)'],
    ['.c-order','background:var(--missS);color:var(--miss);border-color:var(--miss)'],
    ['.c-tf','background:var(--outS);color:var(--out);border-color:var(--out)'],
    ['.c-num','background:var(--accS);color:var(--acc);border-color:var(--acc)'],
    ['.starbtn.on','background:var(--goldS);border-color:var(--gold);color:var(--goldD)'],
    ['span.opt.hlw.on','background:var(--hl)'],
    ['.wo-box','color:#555'],['.fig.wo-edit .wo-box','color:#B3261E']
  ];
  function zoomCSS(t,sel){return t.zoom&&t.zoom!==1?sel+'{zoom:'+t.zoom+'}':'';}
  function childCSS(t){
    if(t.id==='paper'){var p=fontCss(t);return (p?'html:root{'+p+'}':'')+zoomCSS(t,'html body');}
    var v=vars(t),s='html:root{'+decl(v,t)+fontCss(t)+'}'+zoomCSS(t,'html body');
    OV.forEach(function(o){s+=o[0].split(',').map(function(x){return 'html '+x}).join(',')+'{'+o[1]+'}';});
    s+='@media (hover:hover){html .btn.primary:hover{background:var(--inkH)}html .calcbtn[aria-expanded="true"]:hover,html .calc button.eq:hover{color:var(--onink)}}';
    if(t.dark)s+='html .zoom{background:#fff;border-radius:6px}html .fig img{border-radius:5px}html ::selection{background:var(--accS)}';
    return s;
  }
  function rootCSS(t){return 'html:root{'+decl(vars(t),t)+fontCss(t)+'}'+zoomCSS(t,'html #libv');}
  function previewFont(){var q=[];FONT_CHOICES.forEach(function(c){var f=FONTS[c.id];if(f)f.q.forEach(function(x){if(q.indexOf(x)<0)q.push(x)})});return 'https://fonts.googleapis.com/css2?'+q.map(function(x){return 'family='+x}).join('&')+'&display=swap';}
  function fontFamily(id,t){var f=FONTS[id]||(t&&t.font);return f?'"'+(f.bd||f.dp)+'",'+(f.fbB||f.fb):'"IBM Plex Sans",system-ui,sans-serif';}
  function byId(id){for(var i=0;i<THEMES.length;i++)if(THEMES[i].id===id)return THEMES[i];return THEMES[0];}
  /* font stylesheet for the SHELL (everything it needs) and for CHILDREN (alternates only; pages load Spectral/Plex themselves) */
  function shellFont(t){
    var q=[];
    var f=t.font;
    if(f&&f.dp&&!f.bd){q=f.q.slice();q.push('IBM+Plex+Sans:wght@400;500;600');}
    else if(f&&f.bd){q=f.q.slice();}
    else{q=['Spectral:wght@600;700','IBM+Plex+Sans:wght@400;500;600'];}
    q.push('IBM+Plex+Mono:wght@400;500;600');
    return 'https://fonts.googleapis.com/css2?'+q.map(function(x){return 'family='+x}).join('&')+'&display=swap';
  }
  function childFont(t){return t.font?'https://fonts.googleapis.com/css2?'+t.font.q.map(function(x){return 'family='+x}).join('&')+'&display=swap':null;}
  return {THEMES:THEMES,FONT_CHOICES:FONT_CHOICES,SIZES:SIZES,resolve:resolve,previewFont:previewFont,fontFamily:fontFamily,byId:byId,vars:vars,rootCSS:rootCSS,childCSS:childCSS,shellFont:shellFont,childFont:childFont,cr:cr,minCr:minCr};
})();
if(typeof module!=='undefined')module.exports=NSTheme;
