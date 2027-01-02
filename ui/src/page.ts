/* The pricing page's client script, in TypeScript.
 *
 * Compiled to ui/dist/page.js by `npm run build` and inlined into the page by app/ui.py, so the
 * browser runs this file's output and nothing else. The payload shapes below are the ones
 * /api/analyze, /api/recipes and /api/scenarios return on this deployment, so a change on either
 * side breaks the typecheck instead of the page.
 */

interface CostLine { commodity: string; qty: number; price: number; cost: number }
interface CostBreakdown {
  lines: CostLine[];
  materials: number;
  labor: number;
  energy: number;
  packaging: number;
  overhead: number;
  total: number;
}
interface Recipe {
  id: string;
  name_ar: string;
  name_en: string;
  unit_ar: string;
  margin: number;
  volume: number;
  fixed_cost: number;
  packaging: number;
  labor_hours: number;
  energy_kwh: number;
  overhead_pct: number;
  inputs: Array<{ commodity: string; qty: number }>;
}
interface SensitivityRow { shift: number; cost: number; margin: number | null }
interface HistoryPoint { month: string; cost: number }
type Verdict = "feasible" | "thin" | "infeasible";

interface AnalyzePayload {
  month: string;
  recipe: Recipe;
  cost: CostBreakdown;
  price_batch: number;
  price_unit: number;
  cost_unit: number;
  breakeven_units: number | null;
  volume: number;
  fixed_cost: number;
  margin: number;
  headroom: number | null;
  verdict: Verdict;
  reason: string;
  sensitivity: SensitivityRow[];
  monthly_profit: number;
  months: string[];
  history: HistoryPoint[];
  detail?: string;
}

interface ScenarioRow {
  id: number | string;
  name: string;
  verdict: string;
  recipe_id: string;
  month: string;
  price_unit: number;
  breakeven_units: number | null;
}
interface ScenariosPayload { rows?: ScenarioRow[]; detail?: string }
interface RecipesPayload { rows: Array<{ id: string; name_ar: string; name_en: string }> }

interface State {
  recipe: string;
  month: string;
  margin: number;
  volume: number;
  fixed: number;
  wage: number;
  tariff: number;
  packaging: number;
}

const state: State = { recipe: "can", month: "", margin: 25, volume: 300000, fixed: 12000, wage: 3.5, tariff: 0.12, packaging: 8 };

function el<T extends HTMLElement>(id: string): T {
  const node = document.getElementById(id);
  if (node === null) throw new Error("the page is missing #" + id);
  return node as unknown as T;
}

function fmt(n: number | null | undefined, d?: number): string {
  const v = n === null || n === undefined ? 0 : n;
  return Number(v).toLocaleString("en-US", { minimumFractionDigits: d || 0, maximumFractionDigits: d || 0 });
}
function money(n: number | null | undefined, d?: number): string {
  return '<span dir="ltr">$ ' + fmt(n, d === undefined ? 2 : d) + "</span>";
}
function num(n: number | null | undefined, d?: number): string {
  return '<span dir="ltr">' + fmt(n, d === undefined ? 2 : d) + "</span>";
}
function pct(n: number | null | undefined): string {
  return '<span dir="ltr">' + fmt(n, 1) + "%</span>";
}
// A phone keyboard set to Arabic sends ٣٠٠٠٠٠, which Number() reads as NaN. Fold the digits back
// to ASCII before anything numeric looks at them.
function digits(v: unknown): string {
  return String(v === null || v === undefined ? "" : v)
    .replace(/[\u0660-\u0669]/g, function (c: string) { return String(c.charCodeAt(0) - 0x0660); })
    .replace(/[\u06F0-\u06F9]/g, function (c: string) { return String(c.charCodeAt(0) - 0x06f0); })
    .replace(/[\u066B]/g, ".").replace(/[\u066C]/g, "").replace(/[\u060C]/g, "");
}
function num0(v: unknown): number {
  const n = Number(digits(v));
  return isFinite(n) ? n : NaN;
}

function markStale(msg: string, id?: string): void {
  const n = el<HTMLElement>("stale");
  n.textContent = msg;
  n.hidden = false;
  el<HTMLElement>("result").classList.add("stale");
  el<HTMLButtonElement>("dl").disabled = true;
  if (id) el<HTMLElement>(id).setAttribute("aria-invalid", "true");
}
function clearStale(): void {
  el<HTMLElement>("stale").hidden = true;
  el<HTMLElement>("result").classList.remove("stale");
  el<HTMLButtonElement>("dl").disabled = false;
  ["margin", "volume", "fixed", "wage", "tariff", "packaging"].forEach(function (k) {
    el<HTMLElement>(k).removeAttribute("aria-invalid");
  });
}
const ESCAPES: Record<string, string> = { "&": "&amp;", "<": "&lt;", ">": "&gt;" };
function esc(s: unknown): string {
  return String(s === null || s === undefined ? "" : s).replace(/[&<>]/g, function (c: string) { return ESCAPES[c]; });
}
function toast(m: string): void {
  const t = document.querySelector("#toast div");
  if (t) t.textContent = m;
  el<HTMLElement>("toast").classList.add("on");
  setTimeout(function () { el<HTMLElement>("toast").classList.remove("on"); }, 2400);
}
const VLABEL: Record<string, string> = { feasible: "قابلة للتنفيذ", thin: "هامش ضيق", infeasible: "غير مجدية" };

function query(): string {
  const p = new URLSearchParams();
  p.set("recipe", state.recipe);
  p.set("month", state.month);
  p.set("margin", String(state.margin));
  p.set("volume", String(state.volume));
  p.set("fixed", String(state.fixed));
  p.set("wage", String(state.wage));
  p.set("tariff", String(state.tariff));
  p.set("packaging", String(state.packaging));
  return p.toString();
}

async function load(): Promise<void> {
  let r: Response;
  try {
    r = await fetch("/api/analyze?" + query());
  } catch (e) {
    markStale("مش قادر أوصل للسيرفر — الأرقام المعروضة من آخر إدخال صحيح.");
    return;
  }
  const d = (await r.json()) as AnalyzePayload;
  if (!r.ok || d.detail) {
    // The numbers on screen belong to the last accepted input. Say so instead of leaving them
    // looking like the answer to what was just typed.
    markStale("الإدخال ده مرفوض (" + (d.detail || "HTTP " + r.status) + "). الأرقام المعروضة من آخر إدخال صحيح.", badField());
    return;
  }
  clearStale();
  state.month = d.month;
  el<HTMLSelectElement>("month").value = d.month;
  el<HTMLElement>("batch").textContent = "الدفعة: " + d.recipe.unit_ar + " — " + d.recipe.name_en;
  const v = el<HTMLElement>("verdict");
  v.className = "verdict " + d.verdict;
  v.innerHTML = VLABEL[d.verdict] + "<span>" + esc(d.reason) + "</span>";

  el<HTMLElement>("kpis").innerHTML = [
    ["تكلفة الوحدة", money(d.cost_unit, 3), "الدفعة: " + money(d.cost.total)],
    ["سعر البيع للوحدة", money(d.price_unit, 3), "بهامش " + pct(d.margin)],
    ["سعر الدفعة", money(d.price_batch), "لكل " + esc(d.recipe.unit_ar.replace("لكل ", ""))],
    ["حجم التعادل شهرياً", num(Math.ceil(d.breakeven_units || 0), 0), "المخطط: " + num(d.volume, 0)],
    ["الربح الشهري", money(d.monthly_profit), "بعد التكاليف الثابتة"],
    ["متسع السعر", d.headroom === null ? "—" : pct(d.headroom), "قبل أن يهبط الهامش إلى 10%"],
  ]
    .map(function (row) {
      return '<div class="kpi"><div class="k">' + row[0] + '</div><div class="v">' + row[1] + '</div><div class="s">' + row[2] + "</div></div>";
    })
    .join("");

  const rows = d.cost.lines
    .map(function (l: CostLine) {
      return "<tr><td>" + esc(l.commodity) + "</td><td>" + num(l.qty, 3) + "</td><td>" + money(l.price, 2) + "</td><td>" + money(l.cost) + "</td></tr>";
    })
    .join("");
  el<HTMLElement>("cost").innerHTML =
    "<thead><tr><th>المدخل</th><th>الكمية</th><th>السعر المنشور</th><th>التكلفة</th></tr></thead><tbody>" +
    rows +
    "<tr><td>العمل</td><td>" + num(d.recipe.labor_hours, 1) + " ساعة</td><td>" + money(state.wage) + "</td><td>" + money(d.cost.labor) + "</td></tr>" +
    "<tr><td>الطاقة</td><td>" + num(d.recipe.energy_kwh, 0) + " kWh</td><td>" + money(state.tariff) + "</td><td>" + money(d.cost.energy) + "</td></tr>" +
    "<tr><td>التغليف</td><td>—</td><td>—</td><td>" + money(d.cost.packaging) + "</td></tr>" +
    "<tr><td>مصاريف غير مباشرة</td><td>" + pct(d.recipe.overhead_pct) + "</td><td>—</td><td>" + money(d.cost.overhead) + "</td></tr>" +
    "</tbody><tfoot><tr><td>إجمالي الدفعة</td><td></td><td></td><td>" + money(d.cost.total) + "</td></tr></tfoot>";

  el<HTMLElement>("sens").innerHTML =
    "<thead><tr><th>تغير أسعار المدخلات</th><th>تكلفة الدفعة</th><th>الهامش عند السعر الحالي</th></tr></thead><tbody>" +
    d.sensitivity
      .map(function (s: SensitivityRow) {
        return "<tr><td>" + (s.shift > 0 ? "+" : "") + num(s.shift, 0) + "%</td><td>" + money(s.cost) + "</td><td>" + (s.margin === null ? "—" : pct(s.margin)) + "</td></tr>";
      })
      .join("") +
    "</tbody>";

  drawChart(d.history);
  void loadScenarios();
}

function drawChart(h: HistoryPoint[]): void {
  if (!h || h.length < 2) {
    el<HTMLElement>("chart").innerHTML = '<p class="muted">لا بيانات كافية.</p>';
    return;
  }
  const w = 320, ht = 90, pad = 6;
  const vals = h.map(function (p: HistoryPoint) { return p.cost; });
  const min = Math.min.apply(null, vals);
  const max = Math.max.apply(null, vals);
  const span = max - min || 1;
  const pts = h
    .map(function (p: HistoryPoint, i: number) {
      const x = pad + (i * (w - 2 * pad)) / (h.length - 1);
      const y = ht - pad - ((p.cost - min) * (ht - 2 * pad)) / span;
      return x.toFixed(1) + "," + y.toFixed(1);
    })
    .join(" ");
  el<HTMLElement>("chart").innerHTML =
    '<svg class="chart" viewBox="0 0 ' + w + " " + ht + '" preserveAspectRatio="none">' +
    '<polyline fill="none" stroke="#0f6b57" stroke-width="2" points="' + pts + '"></polyline></svg>';
  const first = h[0];
  const last = h[h.length - 1];
  el<HTMLElement>("chartnote").innerHTML =
    "من " + esc(first.month) + " (" + money(first.cost) + ") إلى " + esc(last.month) + " (" + money(last.cost) + ") — أدنى " + money(min) + " وأعلى " + money(max) + " للدفعة.";
}

async function loadScenarios(): Promise<void> {
  const d = (await (await fetch("/api/scenarios")).json()) as ScenariosPayload;
  if (!d.rows || !d.rows.length) {
    el<HTMLElement>("scenarios").innerHTML = '<p class="muted">لا سيناريوهات محفوظة بعد.</p>';
    return;
  }
  el<HTMLElement>("scenarios").innerHTML = d.rows
    .map(function (r: ScenarioRow) {
      return (
        '<div class="sc"><div><div><b>' + esc(r.name) + '</b> <span class="tag ' + esc(r.verdict) + '">' + (VLABEL[r.verdict] || esc(r.verdict)) + "</span></div>" +
        '<div class="muted">' + esc(r.recipe_id) + " · " + esc(r.month) + " · سعر الوحدة " + money(r.price_unit, 3) + " · تعادل " + num(r.breakeven_units, 0) + "</div></div>" +
        '<button class="btn ghost small" data-del="' + esc(r.id) + '">حذف</button></div>'
      );
    })
    .join("");
  Array.prototype.forEach.call(document.querySelectorAll("[data-del]"), function (b: HTMLElement) {
    b.onclick = async function () {
      await fetch("/api/scenarios/" + (b as HTMLElement).dataset.del, { method: "DELETE" });
      toast("تم الحذف");
      void loadScenarios();
    };
  });
}

async function boot(): Promise<void> {
  const r = (await (await fetch("/api/recipes")).json()) as RecipesPayload;
  el<HTMLSelectElement>("recipe").innerHTML = r.rows
    .map(function (x) { return '<option value="' + esc(x.id) + '">' + esc(x.name_ar) + "</option>"; })
    .join("");
  const h = (await (await fetch("/api/analyze?recipe=" + encodeURIComponent(r.rows[0].id))).json()) as AnalyzePayload;
  el<HTMLSelectElement>("month").innerHTML = h.months
    .map(function (m: string) { return '<option value="' + esc(m) + '">' + esc(m.replace("M", "-")) + "</option>"; })
    .join("");
  state.month = h.months[h.months.length - 1];
  el<HTMLSelectElement>("month").value = state.month;
  applyRecipe(h.recipe);
  await load();
}

function applyRecipe(rec: Recipe): void {
  el<HTMLInputElement>("margin").value = String(rec.margin);
  el<HTMLInputElement>("volume").value = String(rec.volume);
  el<HTMLInputElement>("fixed").value = String(rec.fixed_cost);
  el<HTMLInputElement>("packaging").value = String(rec.packaging);
  state.margin = rec.margin;
  state.volume = rec.volume;
  state.fixed = rec.fixed_cost;
  state.packaging = rec.packaging;
}

function badField(): string {
  const bad = ["margin", "volume", "fixed", "wage", "tariff", "packaging"].filter(function (k) {
    const v = el<HTMLInputElement>(k).value;
    return v !== "" && !isFinite(num0(v));
  });
  if (bad.length) return bad[0];
  if (num0(el<HTMLInputElement>("volume").value) <= 0) return "volume";
  const m = num0(el<HTMLInputElement>("margin").value);
  if (m < 0 || m >= 95) return "margin";
  return "";
}

function bind(id: string, key: "margin" | "volume" | "fixed" | "wage" | "tariff" | "packaging", cast?: (v: string) => number): void {
  el<HTMLInputElement>(id).onchange = function (e: Event) {
    const input = e.target as HTMLInputElement;
    const raw = input.value;
    // Write the folded value back so the field and the number agree.
    if (digits(raw) !== raw) input.value = digits(raw);
    state[key] = cast ? cast(digits(raw)) : Number(digits(raw));
    void load();
  };
}
bind("margin", "margin", Number);
bind("volume", "volume", Number);
bind("fixed", "fixed", Number);
bind("wage", "wage", Number);
bind("tariff", "tariff", Number);
bind("packaging", "packaging", Number);
el<HTMLSelectElement>("month").onchange = function (e: Event) {
  state.month = (e.target as HTMLSelectElement).value;
  void load();
};
el<HTMLSelectElement>("recipe").onchange = async function (e: Event) {
  state.recipe = (e.target as HTMLSelectElement).value;
  const h = (await (await fetch("/api/analyze?recipe=" + encodeURIComponent(state.recipe) + "&month=" + encodeURIComponent(state.month))).json()) as AnalyzePayload;
  applyRecipe(h.recipe);
  void load();
};
el<HTMLButtonElement>("save").onclick = async function () {
  const name = el<HTMLInputElement>("sname").value.trim();
  if (!name) {
    toast("اكتب اسم السيناريو");
    return;
  }
  const body = {
    name: name,
    recipe_id: state.recipe,
    month: state.month,
    margin: state.margin,
    wage: state.wage,
    tariff: state.tariff,
    packaging: state.packaging,
    fixed_cost: state.fixed,
    volume: state.volume,
  };
  const res = await fetch("/api/scenarios", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) });
  if (res.ok) {
    el<HTMLInputElement>("sname").value = "";
    toast("تم الحفظ");
    void loadScenarios();
  } else {
    const e2 = (await res.json()) as { detail?: string };
    toast("خطأ: " + (e2.detail || "لم يُحفظ"));
  }
};
void boot();
