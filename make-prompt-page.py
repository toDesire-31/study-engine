import html, re
src = open(r"<local-path><local folder>", encoding="utf-8").read()
raw = html.escape(src.rstrip("\n"))
body = re.sub(r"\[([^\]\n]+)\]", r'<mark>[\1]</mark>', raw)
body = re.sub(r"^(=== .+ ===)$", r'<strong>\1</strong>', body, flags=re.M)
lines = src.rstrip("\n").count("\n") + 1
# short version for the free Claude plan (2026-11-16): one small drill per chat, same question rules
free = open(r"<local-path><local folder>", encoding="utf-8").read().rstrip("\n")
fbody = re.sub(r"\[([^\]\n]+)\]", r'<mark>[\1]</mark>', html.escape(free))
flines = free.count("\n") + 1
# behaviour spec (2026-11-17): moved out of the prompt; a plain chat pastes it after the prompt
spec = open(r"<local-path><local folder>", encoding="utf-8").read().rstrip("\n")
sbody = re.sub(r"^(=== .+ ===)$", r'<strong>\1</strong>', html.escape(spec), flags=re.M)
slines = spec.count("\n") + 1
# NGN module (2026-11-17): pasted after the prompt when "NGN questions" says yes
ngn = open(r"<local-path><local folder>", encoding="utf-8").read().rstrip("\n")
nbody = html.escape(ngn)
nlines = ngn.count("\n") + 1
page = r'''<title>Recall Drill Prompt</title>
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Spectral:wght@600;700&family=IBM+Plex+Mono:wght@400;600&family=IBM+Plex+Sans:wght@400;500;600&display=swap">
<style>
/* Layout: one reading column, the prompt as the page's main object; same white/black world as the drill itself (single light theme by choice) */
:root{
  color-scheme:light;
  --bg:#FFFFFF; --ink:#111111; --ink2:#3A3A3A; --ink3:#6B6B6B;
  --line:#E2E2E2; --panel:#F6F6F4; --gold:#B8860B; --goldS:#FFF4CC; --ok:#1E7B45;
  --dp:Spectral,ui-serif,Georgia,serif; --bd:"IBM Plex Sans",system-ui,sans-serif; --mo:"IBM Plex Mono",Consolas,ui-monospace,monospace;
}
*{box-sizing:border-box}
body{margin:0;background:var(--bg);color:var(--ink);font-family:var(--bd);font-size:16px;line-height:1.55;-webkit-font-smoothing:antialiased}
.wrap{max-width:820px;margin:0 auto;padding-inline:20px;padding-block:36px 72px;display:flex;flex-direction:column;gap:28px}
.eyebrow{font-family:var(--mo);font-size:11px;letter-spacing:.14em;text-transform:uppercase;color:var(--ink3)}
h1{font-family:var(--dp);font-size:clamp(30px,6vw,40px);font-weight:700;letter-spacing:-.015em;line-height:1.08;margin:6px 0 10px;text-wrap:balance}
h2{font-family:var(--dp);font-size:21px;margin:0 0 10px;text-wrap:balance}
.lead{font-size:17px;color:var(--ink2);max-width:62ch;margin:0}
header{border-bottom:2px solid var(--ink);padding-bottom:20px}
ol.steps{margin:0;padding-left:22px;display:flex;flex-direction:column;gap:8px;max-width:66ch;color:var(--ink2)}
ol.steps b{color:var(--ink)}
.promptbox{border:1px solid var(--line);border-left:4px solid var(--gold);border-radius:3px;background:var(--panel)}
.bar{display:flex;flex-wrap:wrap;gap:10px 16px;align-items:center;justify-content:space-between;padding:12px 16px;border-bottom:1px solid var(--line);background:var(--bg);position:sticky;top:env(safe-area-inset-top,0px);z-index:2}
.bar .meta{font-family:var(--mo);font-size:12px;color:var(--ink3)}
.btn{font-family:var(--bd);font-size:14px;font-weight:600;padding:10px 18px;border-radius:3px;border:1px solid var(--ink);background:var(--ink);color:#fff;cursor:pointer}
.btn:hover{background:#2a2a2a}
.btn:focus-visible{outline:2px solid var(--gold);outline-offset:2px}
.btn.done{background:var(--ok);border-color:var(--ok)}
pre{margin:0;padding:18px 16px 22px;font-family:var(--mo);font-size:13.5px;line-height:1.6;white-space:pre-wrap;overflow-wrap:anywhere;color:var(--ink)}
pre strong{font-weight:600;color:var(--ink)}
pre mark{background:var(--goldS);color:var(--ink);border-radius:2px;padding:0 2px}
.legend{font-size:13.5px;color:var(--ink3);margin:0}
.legend mark{background:var(--goldS);color:var(--ink);padding:0 3px;border-radius:2px;font-family:var(--mo);font-size:12.5px}
.note{border-top:1px solid var(--line);padding-top:22px}
.note ul{margin:0;padding-left:20px;display:flex;flex-direction:column;gap:6px;color:var(--ink2);max-width:66ch}
code{font-family:var(--mo);font-size:.9em;background:var(--panel);padding:1px 5px;border-radius:2px}
@media (prefers-reduced-motion:reduce){*{transition:none!important}}
</style>

<div class="wrap">
  <header>
    <div class="eyebrow">Nursing School &middot; Drill Engine</div>
    <h1>Recall Drill Prompt</h1>
    <p class="lead">Paste this into Claude to rebuild the recall drill from scratch, or to give a friend the same kind of drill for any exam.</p>
  </header>

  <section>
    <h2>How to use it</h2>
    <ol class="steps">
      <li><b>Copy the prompt</b> and fill in the lines under ABOUT MY EXAM (say yes to NGN questions for Med-Surg, specialty courses or NCLEX prep).</li>
      <li><b>Upload your course materials</b> in the same message: the study guide, slides, textbook chapters, in-class quizzes, iClicker questions, practice quizzes. Claude waits for them and will not start building without them.</li>
      <li><b>Send it to Claude.</b> In Claude Code the Drill Engine already knows how the drill behaves. In a normal chat, also paste the behaviour spec (below) after the prompt.</li>
    </ol>
  </section>

  <section class="promptbox" aria-label="The prompt">
    <div class="bar">
      <span class="meta">__LINES__ lines &middot; plain text</span>
      <button class="btn" id="copy" type="button">Copy prompt</button>
    </div>
    <pre id="prompt">__BODY__</pre>
  </section>
  <p class="legend">Highlighted parts like <mark>[e.g. ...]</mark> are the ones to replace with your own exam's details.</p>

  <section>
    <h2>NGN module</h2>
    <p class="lead" style="font-size:15.5px">Next Generation NCLEX questions: case studies, bow-ties, grids, highlights. Paste it after the prompt when you answer yes to NGN questions.</p>
  </section>
  <section class="promptbox" aria-label="The NGN module">
    <div class="bar">
      <span class="meta">__NLINES__ lines &middot; plain text</span>
      <button class="btn" id="copyn" type="button">Copy NGN module</button>
    </div>
    <pre id="promptn">__NBODY__</pre>
  </section>

  <section>
    <h2>Behaviour spec, for a plain chat</h2>
    <p class="lead" style="font-size:15.5px">How the drill behaves. Claude Code has it built in; a normal chat needs it pasted after the prompt.</p>
  </section>
  <section class="promptbox" aria-label="The behaviour spec">
    <div class="bar">
      <span class="meta">__SLINES__ lines &middot; plain text</span>
      <button class="btn" id="copys" type="button">Copy spec</button>
    </div>
    <pre id="prompts">__SBODY__</pre>
  </section>

  <section>
    <h2>Short version, for the free Claude plan</h2>
    <p class="lead" style="font-size:15.5px">Same question rules, one small drill per chat: 15 questions on one topic, then say &ldquo;more&rdquo;. Paste your notes for that topic with it.</p>
  </section>
  <section class="promptbox" aria-label="The short prompt">
    <div class="bar">
      <span class="meta">__FLINES__ lines &middot; plain text</span>
      <button class="btn" id="copyf" type="button">Copy short prompt</button>
    </div>
    <pre id="promptf">__FBODY__</pre>
  </section>

  <section class="note">
    <h2>If your drill files ever break</h2>
    <ul>
      <li>Every drill you published is its own copy, so the links keep working even if the folder on your computer is damaged.</li>
      <li>The Drill Engine folder is in OneDrive: right-click a file, then <b>Version history</b>, to restore an earlier copy.</li>
      <li>The prompts are also saved in that folder: <code>DRILL PROMPT.txt</code>, <code>DRILL BEHAVIOUR SPEC.txt</code> and <code>DRILL PROMPT - free Claude.txt</code>.</li>
    </ul>
  </section>
</div>

<script>
(function(){
  function wire(btnId,preId){
    var btn=document.getElementById(btnId), pre=document.getElementById(preId), label=btn.textContent;
    function selectIt(){ var r=document.createRange(); r.selectNodeContents(pre); var s=window.getSelection(); s.removeAllRanges(); s.addRange(r); }
    function done(msg){ btn.textContent=msg; btn.classList.add('done'); setTimeout(function(){ btn.textContent=label; btn.classList.remove('done'); },2200); }
    btn.addEventListener('click',function(){
      var text=pre.innerText;
      try{
        navigator.clipboard.writeText(text).then(function(){ done('Copied'); },function(){ selectIt(); done('Selected: press Ctrl+C'); });
      }catch(e){ selectIt(); done('Selected: press Ctrl+C'); }
    });
  }
  wire('copy','prompt'); wire('copyn','promptn'); wire('copys','prompts'); wire('copyf','promptf');
})();
</script>
'''
page = page.replace("__BODY__", body).replace("__LINES__", str(lines)).replace("__FBODY__", fbody).replace("__FLINES__", str(flines)).replace("__SBODY__", sbody).replace("__SLINES__", str(slines)).replace("__NBODY__", nbody).replace("__NLINES__", str(nlines))
open(r"<local-path><local folder>", "w", encoding="utf-8").write(page)
print("ok", lines, "lines")
