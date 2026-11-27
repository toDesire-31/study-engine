var T=require('./app-themes.js'),out=[];
T.THEMES.forEach(function(t){var v=T.vars(t),c=T.cr,r=[];
 function chk(n,a,b){r.push([n,c(v[a],v[b])])}
 ['bg','surface','s2'].forEach(function(b){chk('ink/'+b,'ink',b);chk('ink2/'+b,'ink2',b);chk('ink3/'+b,'ink3',b);['acc','ok','bad','warn'].forEach(function(x){chk(x+'/'+b,x,b)})});
 ['pri','pt','fib','key','mn','trap','out','miss'].forEach(function(x){chk(x+'/'+x+'S',x,x+'S');chk(x+'/bg',x,'bg')});
 chk('ink/hl','ink','hl');chk('onink/ink','onink','ink');chk('onok/ok','onok','ok');chk('onbad/bad','onbad','bad');chk('goldD/goldS','goldD','goldS');chk('acc/accS','acc','accS');chk('ok/okS','ok','okS');chk('bad/badS','bad','badS');chk('warn/warnS','warn','warnS');chk('ink/accS','ink','accS');
 r.sort(function(a,b){return a[1]-b[1]});
 console.log(t.name.padEnd(14),(t.dark?'dark ':'light'),'body ink/bg '+c(v.ink,v.bg).toFixed(1),'| ink3/bg '+c(v.ink3,v.bg).toFixed(1),'| worst '+r[0][0]+' '+r[0][1].toFixed(2));
});
