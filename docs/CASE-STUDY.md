# Case study: Pricing and feasibility for a small manufacturer

**Live.** https://pricing-feasibility.vercel.app · **API docs.** https://pricing-feasibility.vercel.app/docs ·
**Code.** https://github.com/moamen-altanahy/pricing-feasibility

Numbers below come from `status.json` (19 December 2026) and from the costing code. Two figures in that file are
reported as they are, including one that contradicts itself.

## The problem

A small manufacturer prices a product by adding up what the materials cost last time, then guesses a margin. The
guess breaks the first time a commodity price moves: the batch that was profitable in March loses money in June,
and nobody notices until the bank balance does. What is needed is a cost that follows the published price of each
material, a price derived from the margin the owner wants, and an honest answer to "how far can prices move
before this stops working".

## What was built

A workbench: pick a product and a month, and it prices the bill of materials from the World Bank's monthly
commodity prices, adds labour, energy, packaging and overhead, derives the selling price from the target gross
margin, computes break-even units against planned volume, measures how far material prices can rise before the
margin falls to 10%, runs a -20%/0/+20% sensitivity, and recomputes the batch cost for each of the last 60 months
from that month's real prices. The verdict is feasible, thin or infeasible, with the reason. Scenarios are saved
with the numbers the server computed.

## How it is put together

FastAPI on Vercel, Postgres in production and SQLite in tests from one set of statements, the costing rules in a
module with no HTTP and no database, server-rendered Arabic RTL pages, and one hardening layer for the request
id, headers, write budget, logs and the error sink. Detail in `docs/ARCHITECTURE.md`; the reasoning in
`docs/DECISIONS.md`.

## The hard parts, and what was done about them

**A price with provenance.** Every material line shows the published price it was costed at, and a month with no
published price is reported as missing instead of being costed at zero. A zero would silently make a product look
cheaper than it is.

**Margin to price, not price to margin.** The user gives the margin and the app derives the price, because that is
the question a manufacturer asks. The sensitivity view exists because the inverse question still comes up.

**A saved scenario that cannot disagree with the app.** The server recomputes price and break-even before
storing, so the record holds the calculation, not the client's rendering of it.

**A status file that is honest about a bad run.** The committed `status.json` records 29 tests with 29 passed and
1 failed, and a load block of 200 requests with 200 errors. Both are reported here rather than rounded into a
clean claim: the file needs a new run before its numbers are worth quoting.

## Numbers, measured

| Measure | Number | Where it came from |
| --- | --- | --- |
| Tests | 29 recorded (29 passed, 1 failed — see above) | `status.json`, 19 December 2026 |
| Coverage | 88.7% statements, branches, functions and lines | the coverage summary of that run |
| Load run | 200 requests, 200 errors, p95 60.3 ms | the same file; the error count is the finding |
| Cost history | 60 months recomputed per product | `/api/analyze` and the cost-history view |

## What is deliberately not there

No demand model and no forecast of volume: the user supplies planned volume, and the app says what it implies.
A restore drill runs (scripts/restore-drill.py) and its report is committed at `docs/restore-drill.json`: 2 tables and 1920 rows matched after restoring a backup into a scratch database. Staging is not live yet: the branch and the Vercel project exist and the deploy is scheduled.

---

# دراسة حالة: تسعير المنتج ودراسة الجدوى لمصنع صغير

**النسخة الشغالة.** https://pricing-feasibility.vercel.app · **توثيق الـAPI.** https://pricing-feasibility.vercel.app/docs ·
**الكود.** https://github.com/moamen-altanahy/pricing-feasibility

الأرقام تحت من `status.json` (19 ديسمبر 2026) ومن كود التكاليف. وفي الملف رقمين مكتوبين زي ما هما، وواحد منهم
بيناقض نفسه.

## المشكلة

مصنع صغير بيسعّر منتجه بجمع تكلفة الخامات آخر مرة، وبعدين يخمّن هامش. التخمين بيقع أول ما سعر خامة يتحرك:
الدفعة اللي كانت مربحة في مارس بتخسر في يونيو، ومحدش بياخد باله غير لما الحساب البنكي يقول. المطلوب تكلفة
بتتبع السعر المنشور لكل خامة، وسعر مشتق من الهامش اللي صاحب المصنع عايزه، وإجابة أمينة على سؤال "الأسعار
تقدر تتحرك قد إيه قبل ما الحكاية تقف".

## إيه اللي اتبنى

منصة: تختار منتج وشهر، فبتسعّر قائمة المكونات من أسعار البنك الدولي الشهرية، وتضيف العمالة والطاقة والتغليف
والمصاريف العامة، وتشتق سعر البيع من الهامش المستهدف، وتحسب نقطة التعادل مقابل الكمية المخططة، وتقيس قد إيه
تقدر أسعار الخامات تطلع قبل ما الهامش ينزل لـ10%، وتعمل تحليل حساسية -20%/0/+20%، وتعيد حساب تكلفة الدفعة
لكل شهر من آخر 60 شهر بأسعار الشهر نفسه. والحكم: feasible أو thin أو infeasible، مع السبب. والسيناريوهات
بتتحفظ بالأرقام اللي السيرفر حسبها.

## إزاي مبني

FastAPI على Vercel، وPostgres في الإنتاج وSQLite في الاختبارات من نفس الجمل، وقواعد التكاليف في موديول مفيهوش
HTTP ولا داتابيز، وصفحات عربي RTL من السيرفر، وطبقة hardening واحدة للـrequest id والهيدرز وحد الكتابة
واللوجات ومستقبل الأخطاء. التفاصيل في `docs/ARCHITECTURE.md` والقرارات في `docs/DECISIONS.md`.

## أصعب الحاجات، وإيه اللي اتعمل فيها

**سعر له مصدر.** كل سطر خامة بيوضح السعر المنشور اللي اتسعّر بيه، والشهر اللي مفيهوش سعر منشور بيتقال إنه
ناقص مش بيتسعّر بصفر. الصفر كان هيخلي المنتج يبان أرخص من حقيقته في الهدوء.

**الهامش للسعر، مش السعر للهامش.** المستخدم بيدي الهامش والتطبيق بيشتق السعر، لأن ده السؤال اللي المصنع
بيسأله. وتحليل الحساسية موجود لأن السؤال المعكوس لسه بيظهر.

**سيناريو محفوظ مستحيل يختلف مع التطبيق.** السيرفر بيعيد حساب السعر ونقطة التعادل قبل التخزين، فالسجل بيحمل
الحساب مش رسم العميل.

**ملف حالة أمين عن تشغيل وحش.** `status.json` المرفوع بيسجل 29 اختبار و29 ناجح و1 فاشل، وتشغيل ضغط بـ200 طلب
و200 خطأ. الاتنين مكتوبين هنا زي ما هما مش مقرّبين: الملف محتاج تشغيل جديد قبل ما أرقامه تتقال.

## الأرقام، مقاسة

| المقياس | الرقم | مصدره |
| --- | --- | --- |
| الاختبارات | 29 مسجلة (29 ناجح و1 فاشل — شوف فوق) | `status.json`، 19 ديسمبر 2026 |
| التغطية | 88.7% في statements وbranches وfunctions وlines | ملخص التغطية لنفس التشغيل |
| تشغيل الضغط | 200 طلب، 200 خطأ، p95 = 60.3 مللي | نفس الملف؛ عدد الأخطاء هو الملاحظة |
| تاريخ التكلفة | 60 شهر بيتعاد حسابهم لكل منتج | `/api/analyze` وشاشة تاريخ التكلفة |

## اللي مش موجود بالقصد

مفيش موديل طلب ولا تنبؤ بالكمية: المستخدم بيدي الكمية المخططة والتطبيق بيقول معناها. مفيش اختبار استعادة
مسجل. ومفيش بيئة staging بقاعدة بيانات خاصة.
