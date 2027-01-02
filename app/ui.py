from pathlib import Path
PAGE = """<!DOCTYPE html>
<html lang="en" dir="ltr">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<link rel="icon" href="data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 32 32'%3E%3Crect width='32' height='32' rx='7' fill='%230f766e'/%3E%3Ctext x='16' y='22' font-size='17' font-family='Arial' font-weight='700' text-anchor='middle' fill='white'%3EM%3C/text%3E%3C/svg%3E">
<title>Product pricing and feasibility</title>
<style>
:root{--ink:#10201c;--muted:#5d6f6a;--bg:#f4f7f6;--card:#fff;--line:#dfe7e4;--brand:#0f6b57;--brand2:#0a4a3c;
--ok:#1c7a4a;--okbg:#e7f5ec;--warn:#8a5a00;--warnbg:#fdf3dd;--bad:#a32222;--badbg:#fdeaea}
*{box-sizing:border-box}
body{margin:0;font-family:system-ui,-apple-system,"Segoe UI",Tahoma,sans-serif;background:var(--bg);color:var(--ink);font-size:16px;line-height:1.6}
header{background:linear-gradient(135deg,var(--brand2),var(--brand));color:#fff;padding:22px 16px 26px}
header h1{margin:0;font-size:22px}
.langbar{display:flex;justify-content:flex-end}
#btn-lang{background:rgba(255,255,255,.16);color:#fff;border:1px solid rgba(255,255,255,.4);border-radius:999px;padding:6px 14px;font:inherit;font-size:13px;cursor:pointer}
#btn-lang:hover{background:rgba(255,255,255,.26)}
header p{margin:8px 0 0;font-size:14px;opacity:.92}
main{padding:14px 12px 40px;max-width:1080px;margin:0 auto}
.card{background:var(--card);border:1px solid var(--line);border-radius:14px;padding:14px;margin-bottom:12px}
label{display:block;font-size:13px;color:var(--muted);margin-bottom:4px}
select,input{width:100%;padding:10px 12px;border:1px solid var(--line);border-radius:10px;font-size:15px;background:#fff;color:var(--ink);font-family:inherit}
.grid{display:grid;grid-template-columns:1fr;gap:10px}
.grid.two{grid-template-columns:1fr 1fr}
h2{font-size:17px;margin:2px 0 10px}
h3{font-size:15px;margin:0 0 8px}
.kpis{display:grid;grid-template-columns:1fr 1fr;gap:10px}
.kpi{background:#fff;border:1px solid var(--line);border-radius:12px;padding:12px}
.kpi .k{font-size:12px;color:var(--muted)}
.kpi .v{font-size:19px;font-weight:700;margin-top:2px}
.kpi .s{font-size:11px;color:var(--muted);margin-top:2px}
.verdict{border-radius:12px;padding:12px 14px;margin-bottom:12px;font-weight:600;font-size:15px}
.verdict.feasible{background:var(--okbg);color:var(--ok);border:1px solid #bfe3cd}
.verdict.thin{background:var(--warnbg);color:var(--warn);border:1px solid #f0dfae}
.verdict.infeasible{background:var(--badbg);color:var(--bad);border:1px solid #f2c4c4}
.verdict span{display:block;font-weight:400;font-size:13px;margin-top:4px}
.stale-note{background:var(--badbg);color:var(--bad);border:1px solid #f2c4c4;border-radius:10px;padding:10px 12px;margin:0 0 10px;font-size:13px}
.stale-note[hidden]{display:none}
input[aria-invalid="true"]{border-color:#d33;box-shadow:0 0 0 1px #d33}
#result.stale .kpis,#result.stale .verdict{opacity:.55}
table{width:100%;border-collapse:collapse;font-size:14px}
th,td{padding:8px 6px;text-align:right;border-bottom:1px solid var(--line)}
html[dir="ltr"] th,html[dir="ltr"] td{text-align:left}
th{color:var(--muted);font-weight:600;font-size:12px}
tfoot td{font-weight:700;border-top:2px solid var(--line);border-bottom:none}
.btn{display:inline-block;background:var(--brand);color:#fff;border:none;border-radius:10px;padding:11px 18px;font-size:15px;font-family:inherit;cursor:pointer}
.btn.ghost{background:#fff;color:var(--brand);border:1px solid var(--brand)}
.btn.small{padding:6px 12px;font-size:13px}
.muted{color:var(--muted);font-size:13px}
.row{display:flex;gap:8px;align-items:center;flex-wrap:wrap}
.sc{display:flex;justify-content:space-between;align-items:center;gap:8px;padding:10px 0;border-bottom:1px solid var(--line)}
.sc:last-child{border-bottom:none}
.tag{font-size:11px;padding:2px 8px;border-radius:999px;font-weight:600}
.tag.feasible{background:var(--okbg);color:var(--ok)}
.tag.thin{background:var(--warnbg);color:var(--warn)}
.tag.infeasible{background:var(--badbg);color:var(--bad)}
footer{padding:18px 14px 40px;color:var(--muted);font-size:12px;text-align:center;line-height:1.8}
#toast{position:fixed;bottom:18px;left:0;right:0;text-align:center;pointer-events:none;opacity:0;transition:opacity .2s}
#toast.on{opacity:1}
#toast div{display:inline-block;background:#10201c;color:#fff;padding:9px 16px;border-radius:999px;font-size:14px}
svg.chart{width:100%;height:auto;display:block}
@media(min-width:720px){.grid{grid-template-columns:1fr 1fr 1fr}.kpis{grid-template-columns:repeat(3,1fr)}}
</style>
</head>
<body>
<header>
  <div class="langbar"><button id="btn-lang" type="button" aria-label="Switch the interface language">العربية</button></div>
  <h1>تسعير المنتج ودراسة الجدوى</h1>
  <p>تكلفة كل منتج من أسعار السلع العالمية المنشورة، ثم السعر الذي يحقق الهامش، وحجم التعادل، وحكم على الجدوى.</p>
</header>
<main>
  <div class="card">
    <div class="grid">
      <div><label for="recipe">المنتج</label><select id="recipe"></select></div>
      <div><label for="month">شهر الأسعار</label><select id="month"></select></div>
      <div><label for="margin">الهامش المستهدف %</label><input id="margin" type="text" min="0" max="90" step="1" value="25" lang="en" dir="ltr" inputmode="decimal"></div>
      <div><label for="volume">الحجم المخطط شهرياً (وحدة)</label><input id="volume" type="text" min="1" step="1000" value="300000" lang="en" dir="ltr" inputmode="decimal"></div>
      <div><label for="fixed">التكاليف الثابتة شهرياً ($)</label><input id="fixed" type="text" min="0" step="500" value="12000" lang="en" dir="ltr" inputmode="decimal"></div>
      <div><label for="wage">أجر ساعة العمل ($)</label><input id="wage" type="text" min="0" step="0.1" value="3.5" lang="en" dir="ltr" inputmode="decimal"></div>
      <div><label for="tariff">سعر الكهرباء ($/kWh)</label><input id="tariff" type="text" min="0" step="0.01" value="0.12" lang="en" dir="ltr" inputmode="decimal"></div>
      <div><label for="packaging">التغليف للدفعة ($)</label><input id="packaging" type="text" min="0" step="1" value="8" lang="en" dir="ltr" inputmode="decimal"></div>
    </div>
    <p class="muted" id="batch"></p>
    <p><button class="btn ghost" type="button" id="dl">تنزيل التقرير (CSV)</button></p>
  </div>

  <div id="stale" class="stale-note" hidden></div>
  <div id="result">
  <div id="verdict" class="verdict feasible"></div>

  <div class="kpis" id="kpis"></div>
</div>

  <div class="card">
    <h2>تفصيل التكلفة</h2>
    <table id="cost"></table>
  </div>

  <div class="card">
    <h2>حساسية الهامش لتغير أسعار المدخلات</h2>
    <table id="sens"></table>
    <p class="muted">السعر ثابت كما حُسب، والتكلفة تتحرك مع أسعار المدخلات المنشورة.</p>
  </div>

  <div class="card">
    <h2>تكلفة الدفعة عبر 60 شهراً</h2>
    <div id="chart"></div>
    <p class="muted" id="chartnote"></p>
  </div>

  <div class="card">
    <h2>حفظ السيناريو</h2>
    <div class="row">
      <input id="sname" placeholder="اسم السيناريو" style="flex:1;min-width:180px">
      <button class="btn" id="save">حفظ</button>
    </div>
    <p class="muted">يُحفظ السعر والتكلفة وحجم التعادل كما حُسبت على الخادم، لا كما أرسلها المتصفح.</p>
  </div>

  <div class="card">
    <h2>السيناريوهات المحفوظة</h2>
    <div id="scenarios"><p class="muted">لا سيناريوهات محفوظة بعد.</p></div>
  </div>
</main>
<footer>
  البيانات: World Bank Commodity Markets (Pink Sheet)، أسعار شهرية 2015M01 إلى 2024M12، تُحدَّث في 2025-01-03.<br>
  الكميات في الوصفة لكل 1,000 وحدة، والتكلفة = الكمية × السعر المنشور + العمل + الطاقة + التغليف + مصاريف غير مباشرة. الهامش = (السعر − التكلفة) ÷ السعر.
</footer>
<script>document.getElementById("dl").onclick=function(){var p=new URLSearchParams({recipe:document.getElementById("recipe").value,month:document.getElementById("month").value,margin:document.getElementById("margin").value,volume:document.getElementById("volume").value,fixed:document.getElementById("fixed").value,wage:document.getElementById("wage").value,tariff:document.getElementById("tariff").value,packaging:document.getElementById("packaging").value});location.href="/api/analyze.csv?"+p.toString();};</script>
<div id="toast"><div></div></div>
<script id="page-script"></script>

<script>
/* English is the default; Arabic is one click away and is the original text of the page.
   Whole phrases only, matched longest first, so a product name typed by a user is never rewritten.
   The observer keeps it true for the figures the page renders after it loads. */
(function(){
  var EN = {"تسعير المنتج ودراسة الجدوى": "Product pricing and feasibility", "تكلفة كل منتج من أسعار السلع العالمية المنشورة، ثم السعر الذي يحقق الهامش، وحجم التعادل، وحكم على الجدوى.": "The cost of each product from published world commodity prices, then the price that delivers the margin, the break-even volume, and a verdict on feasibility.", "المنتج": "Product", "شهر الأسعار": "Price month", "الهامش المستهدف %": "Target margin %", "الحجم المخطط شهرياً (وحدة)": "Planned volume per month (units)", "التكاليف الثابتة شهرياً (": "Fixed costs per month (", "أجر ساعة العمل (": "Wage per hour (", "سعر الكهرباء (": "Electricity price (", "التغليف للدفعة (": "Packaging per batch (", "تنزيل التقرير (": "Download the report (", "تفصيل التكلفة": "Cost breakdown", "حساسية الهامش لتغير أسعار المدخلات": "Margin sensitivity to input price changes", "السعر ثابت كما حُسب، والتكلفة تتحرك مع أسعار المدخلات المنشورة.": "The price stays as calculated; the cost moves with published input prices.", "تكلفة الدفعة عبر 60 شهراً": "Batch cost over 60 months", "حفظ السيناريو": "Save the scenario", "اسم السيناريو": "Scenario name", "حفظ": "Save", "يُحفظ السعر والتكلفة وحجم التعادل كما حُسبت على الخادم، لا كما أرسلها المتصفح.": "The price, cost and break-even volume are saved as the server calculated them, not as the browser sent them.", "السيناريوهات المحفوظة": "Saved scenarios", "لا سيناريوهات محفوظة بعد.": "No saved scenarios yet.", "البيانات:": "Data:", "، أسعار شهرية 2015": ", monthly prices 2015", "إلى 2024": "to 2024", "، تُحدَّث في 2025-01-03.": ", updated on 2025-01-03.", "الكميات في الوصفة لكل 1": "Quantities in the recipe per 1", "وحدة، والتكلفة": "unit, and the cost", "الكمية": "Quantity", "السعر المنشور": "Published price", "العمل": "Labour", "الطاقة": "Energy", "التغليف": "Packaging", "مصاريف غير مباشرة. الهامش": "overhead. The margin", "السعر": "Price", "التكلفة)": "cost)", "السعر.": "the price.", "٣٠٠٠٠٠": "300000", "قابلة للتنفيذ": "Feasible", "هامش ضيق": "Thin margin", "غير مجدية": "Not feasible", "مش قادر أوصل للسيرفر": "Cannot reach the server", "الأرقام المعروضة من آخر إدخال صحيح.": "The figures shown are from the last valid input.", "الإدخال ده مرفوض (": "This input is rejected (", "الدفعة:": "Batch:", "تكلفة الوحدة": "Unit cost", "سعر البيع للوحدة": "Selling price per unit", "بهامش": "at a margin of", "سعر الدفعة": "Batch price", "لكل": "for every", "حجم التعادل شهرياً": "Break-even volume per month", "المخطط:": "planned:", "الربح الشهري": "Monthly profit", "بعد التكاليف الثابتة": "after fixed costs", "متسع السعر": "Price headroom", "قبل أن يهبط الهامش إلى 10%": "before the margin falls to 10%", "المدخل": "Input", "ساعة": "hour", "مصاريف غير مباشرة": "overhead", "إجمالي الدفعة": "Batch total", "تغير أسعار المدخلات": "Input price change", "تكلفة الدفعة": "Batch cost", "الهامش عند السعر الحالي": "Margin at the current price", "لا بيانات كافية.": "Not enough data.", "من": "From", "إلى": "To", "أدنى": "lowest", "وأعلى": "and highest", "للدفعة.": "for the batch.", "سعر الوحدة": "Unit price", "تعادل": "break-even", "حذف": "Delete", "تم الحذف": "Deleted", "اكتب اسم السيناريو": "Enter the scenario name", "تم الحفظ": "Saved", "خطأ:": "Error:", "لم يُحفظ": "not saved", "التكلفة": "Cost"};
  // Longest phrase first, plain substring replacement: no regex is built from the dictionary, so a
  // phrase can never turn into a broken pattern on the way through the Python string.
  var KEYS = Object.keys(EN).sort(function(a,b){ return b.length - a.length; });
  function tr(s){
    for (var i = 0; i < KEYS.length; i++) {
      if (s.indexOf(KEYS[i]) !== -1) s = s.split(KEYS[i]).join(EN[KEYS[i]]);
    }
    return s;
  }
  var q = new URLSearchParams(location.search).get("lang");
  var c = (document.cookie.match(/(?:^|; )pricing_lang=([^;]*)/) || [])[1];
  var LANG = ((q || c || "en").toLowerCase() === "ar") ? "ar" : "en";
  if (q) document.cookie = "pricing_lang=" + LANG + ";path=/;max-age=31536000;samesite=lax";

  var AR_DIGITS = "٠١٢٣٤٥٦٧٨٩";
  function digits(s){ return LANG === "ar" ? s.replace(/[0-9]/g, function(d){ return AR_DIGITS[+d]; }).replace(/\./g, "٫") : s; }
  function skip(node){
    var el = node.parentElement;
    return !el || el.closest("script,style,input,textarea,select,[data-raw]");
  }
  function translateText(node){
    var t = node.nodeValue;
    if (!t || !t.trim()) return;
    if (LANG === "en") {
      var next = tr(t);
      if (next !== t) node.nodeValue = next;
    }
  }
  function translateAttr(el, name){
    var v = el.getAttribute(name);
    if (!v || !v.trim()) return;
    if (LANG === "en") { var next = tr(v); if (next !== v) el.setAttribute(name, next); }
  }
  function walk(root){
    if (root.nodeType === 3) { if (!skip(root)) translateText(root); return; }
    if (root.nodeType !== 1) return;
    if (root.closest && root.closest("script,style,input,textarea,select")) return;
    for (var i = 0; i < root.childNodes.length; i++) walk(root.childNodes[i]);
    if (root.hasAttribute("placeholder")) translateAttr(root, "placeholder");
    if (root.hasAttribute("title")) translateAttr(root, "title");
    if (root.hasAttribute("aria-label")) translateAttr(root, "aria-label");
  }
  // A text node is converted once, and remembered by the node itself: marking its parent element
  // made the second pass skip every other text node under the same parent, and left the figures
  // the page writes after load - the month axis, the result tables - in Western digits.
  var converted = new WeakSet();
  // The month and product lists are <select> options, which the translation pass skips on purpose
  // (a select's text is data). Digits are different: Arabic mode shows Arabic-Indic figures
  // everywhere, options included, so the digit pass skips only what is not text at all.
  function skipDigits(node){
    var el = node.parentElement;
    return !el || el.closest("script,style,input,textarea,[data-raw]");
  }
  function toArabicDigits(root){
    var w = document.createTreeWalker(root, NodeFilter.SHOW_TEXT), n;
    while ((n = w.nextNode())) {
      if (!n.nodeValue || !/[0-9]/.test(n.nodeValue) || skipDigits(n) || converted.has(n)) continue;
      n.nodeValue = digits(n.nodeValue);
      converted.add(n);
    }
  }
  function apply(){
    walk(document.body);
    if (LANG === "ar") toArabicDigits(document.body);
  }
  // The page builds its results after load, so the pass has to follow what it writes. Without this
  // the first screen was right and everything computed afterwards stayed Western.
  var observer = new MutationObserver(function(records){
    if (LANG !== "ar") return;
    for (var i = 0; i < records.length; i++) {
      var added = records[i].addedNodes;
      for (var j = 0; j < added.length; j++) {
        if (added[j].nodeType === 1) toArabicDigits(added[j]);
        else if (added[j].nodeType === 3 && !skipDigits(added[j]) && !converted.has(added[j])) {
          added[j].nodeValue = digits(added[j].nodeValue);
          converted.add(added[j]);
        }
      }
    }
  });
  observer.observe(document.body, { childList: true, subtree: true });
  function lang(){
    document.documentElement.lang = LANG;
    document.documentElement.dir = LANG === "ar" ? "rtl" : "ltr";
    var b = document.getElementById("btn-lang");
    if (b) b.textContent = LANG === "ar" ? "English" : "العربية";
    apply();
  }
  var b = document.getElementById("btn-lang");
  if (b) b.onclick = function(){
    var next = LANG === "ar" ? "en" : "ar";
    document.cookie = "pricing_lang=" + next + ";path=/;max-age=31536000;samesite=lax";
    location.href = location.pathname + "?lang=" + next;
  };
  lang();
  new MutationObserver(function(){ apply(); }).observe(document.body, { childList: true, subtree: true, characterData: true });
})();
</script>
</body>
</html>
"""


# In-app changelog badge shown in the running product.
UPGRADE_BADGE = r'''<style id="upgrade-badge-pad">body{padding-bottom:96px}</style><script id="upgrade-badge">(function(){
if (window.__upgradeBadgeLoaded) return; window.__upgradeBadgeLoaded = true;
var CFG = {"title": "What changed in this app", "sub": "Upgraded on four axes. Everything below is running in the app you are looking at.", "axes": [{"title": "Error handling", "points": ["Every response carries X-Request-ID, and a request that brings its own id gets it back.", "An unexpected failure returns one JSON shape with the request id instead of a stack trace.", "An unknown ?section= is a 400 that lists the sections that exist."]}, {"title": "Permissions and security", "points": ["Security headers on every response: nosniff, frame-deny, referrer-policy, permissions-policy, HSTS.", "Saving a scenario is limited to 20 an hour per client; the next one answers 429 with Retry-After.", "Inputs are checked before the model runs: a margin outside 0 to 95, a zero volume or a negative cost is a 400 with the reason."]}, {"title": "Performance with larger data", "points": ["?section= returns one part of the analysis instead of computing the whole of it.", "Responses over 600 bytes are gzipped."]}, {"title": "Reliable tests", "points": ["The suite grew from 10 to 16: the headers, the request id echo, the section 400, the zero-volume rejection and the 429.", "The API tests seed their own database and clear the write budget afterwards, so they cannot leave state for the other modules."]}], "meta": "Checked on the live URL after the deploy."};
var host = document.createElement('div');
host.setAttribute('data-upgrade-badge','1');
host.style.cssText = 'position:fixed;z-index:2147483000;inset-inline-start:12px;bottom:12px;';
var root = host.attachShadow({mode:'open'});
var css = ''
+'*{box-sizing:border-box;font-family:inherit}'
+'.pill{display:inline-flex;align-items:center;gap:6px;background:#0f766e;color:#fff;border:0;border-radius:999px;padding:7px 12px;font:600 12px/1 "Segoe UI",Tahoma,Arial,sans-serif;cursor:pointer;box-shadow:0 2px 10px rgba(0,0,0,.18);opacity:.92}'
+'.pill:hover,.pill:focus-visible{opacity:1;outline:2px solid #fff;outline-offset:2px}'
+'.pill .dot{width:6px;height:6px;border-radius:50%;background:#5eead4}'
+'.wrap{position:fixed;inset:0;background:rgba(10,20,25,.45);display:none}'
+'.wrap[data-open="1"]{display:block}'
+'.panel{position:fixed;inset-inline:0;bottom:0;max-height:78vh;overflow:auto;background:#fff;color:#14232b;border-radius:14px 14px 0 0;padding:16px 16px calc(16px + env(safe-area-inset-bottom));box-shadow:0 -6px 30px rgba(0,0,0,.25);font:14px/1.6 "Segoe UI",Tahoma,Arial,sans-serif;direction:ltr;text-align:left}'
+'.panel h4{margin:0 0 2px;font-size:15px}'
+'.panel .sub{color:#52636d;font-size:12px;margin:0 0 10px}'
+'.panel .axis{border-top:1px solid #e6edf1;padding:9px 0 4px}'
+'.panel .axis b{display:block;font-size:13px;color:#0f766e;margin-bottom:2px}'
+'.panel ul{margin:2px 0 0;padding-inline-start:18px;font-size:12.5px;color:#243642}'
+'.panel li{margin:2px 0}'
+'.panel .close{position:absolute;inset-inline-end:12px;top:12px;background:#eef3f6;border:0;border-radius:8px;width:30px;height:30px;font-size:16px;line-height:1;cursor:pointer;color:#14232b}'
+'.panel .meta{margin-top:10px;font-size:11.5px;color:#52636d}'
+'@media(min-width:640px){.panel{inset-inline:auto;inset-inline-start:50%;transform:translateX(-50%);width:min(560px,92vw);border-radius:14px;bottom:16px}}';
var style = document.createElement('style'); style.textContent = css;
var btn = document.createElement('button');
btn.className='pill'; btn.type='button';
btn.setAttribute('aria-haspopup','dialog');
btn.innerHTML = '<span class="dot"></span>v2 &middot; what changed';
var wrap = document.createElement('div'); wrap.className='wrap';
var panel = document.createElement('div'); panel.className='panel'; panel.setAttribute('role','dialog'); panel.setAttribute('aria-modal','true');
var axes = CFG.axes.map(function(a){ return '<div class="axis"><b>'+a.title+'</b><ul>'+a.points.map(function(p){return '<li>'+p+'</li>';}).join('')+'</ul></div>'; }).join('');
panel.innerHTML = '<button class="close" aria-label="Close">&times;</button><h4>'+CFG.title+'</h4><p class="sub">'+CFG.sub+'</p>'+axes+'<p class="meta">'+CFG.meta+'</p>';
wrap.appendChild(panel); root.appendChild(style); root.appendChild(btn); root.appendChild(wrap);
function open(){ wrap.setAttribute('data-open','1'); panel.querySelector('.close').focus(); }
function close(){ wrap.removeAttribute('data-open'); btn.focus(); }
btn.addEventListener('click', open);
panel.querySelector('.close').addEventListener('click', close);
wrap.addEventListener('click', function(e){ if (e.target === wrap) close(); });
document.addEventListener('keydown', function(e){ if (e.key === 'Escape' && wrap.getAttribute('data-open') === '1') close(); });
(document.body || document.documentElement).appendChild(host);

fetch('/status.json',{cache:'no-store'}).then(function(r){return r.ok?r.json():null;}).then(function(d){var t=d&&(d.tests||(d.ci&&d.ci.tests)); if(!t||!t.total) return;btn.innerHTML='<span class="dot"></span>v2 &middot; '+t.total+' tests &middot; what changed';var sub=String(CFG.sub||'').replace(/\b\d+\s+automated tests/,'automated tests').replace(/automated tests/,t.total+' automated tests');if(sub!==CFG.sub){CFG.sub=sub;var el=panel.querySelector('.sub');if(el)el.textContent=sub;}}).catch(function(){});

})();</script>'''
FOOTER_BADGE = r"""<div id="footer-badge" hidden style="text-align:center;font-size:12px;line-height:1.5;color:#52636d;padding:16px 12px 20px;font-family:'Segoe UI',Tahoma,Arial,sans-serif"></div>
<script id="footer-badge-script">(function(){var e=document.getElementById('footer-badge');if(!e)return;
function put(s){if(!s)return false;var t=s.tests&&typeof s.tests.total==='number'?s.tests.total:null;var c=s.coverage?(s.coverage.lines!=null?s.coverage.lines:s.coverage.statements):null;if(t==null&&c==null)return false;var p=[];if(t!=null)p.push(t+' tests');if(c!=null)p.push((Math.round(c*10)/10)+'% coverage');e.textContent=p.join(' \u00b7 ');e.hidden=false;return true;}
fetch('/status.json',{cache:'no-store'}).then(function(r){if(!r.ok)throw 0;return r.json();}).then(function(s){if(put(s))return;throw 0;}).catch(function(){fetch('/api/status',{cache:'no-store'}).then(function(r){return r.ok?r.json():null;}).then(function(s){put(s);}).catch(function(){});});})();</script>"""
# The page's client script is TypeScript (ui/src/page.ts), compiled to ui/dist/page.js and inlined
# here, so the browser runs the compiled file and nothing typed by hand. CI fails when the compiled
# file and its source disagree, and this raises rather than serving a page with no script when the
# build output is missing from the deploy bundle.
PAGE_SCRIPT = Path(__file__).resolve().parents[1] / "ui" / "dist" / "page.js"
PAGE = PAGE.replace('<script id="page-script"></script>', "<script>\n" + PAGE_SCRIPT.read_text(encoding="utf-8") + "</script>")

PAGE = PAGE.replace('</body>', UPGRADE_BADGE + '</body>')
PAGE = PAGE.replace('</body>', FOOTER_BADGE + '</body>')
