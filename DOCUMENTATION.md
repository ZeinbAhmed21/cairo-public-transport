# توثيق مشروع محطات وخطوط النقل العام في القاهرة

ده دليل تشغيل ومراجعة آخر إصدار من مشروع Data Wrangling رقم 5. ملخص التكليف والنتائج موجود في [README](README.md)، ومطابقة البنود موجودة في [قائمة التسليم](FINAL_SUBMISSION_CHECKLIST.md) و[مراجعة التكليف](reports/PDF_REQUIREMENTS_REVIEW.md).

## تشغيل المشروع

فك ملف التسليم وافتح الطرفية في المجلد اللي فيه `README.md` و`requirements.txt`. الإصدار اتراجع باستخدام Python 3.10.

**Windows PowerShell**

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m src.phase1 --verify-only
.\.venv\Scripts\python.exe -m src.pipeline
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\python.exe -m streamlit run dashboard/app.py
```

**macOS وLinux**

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python -m src.phase1 --verify-only
.venv/bin/python -m src.pipeline
.venv/bin/python -m pytest -q
.venv/bin/python -m streamlit run dashboard/app.py
```

بعد تثبيت المكتبات، إعادة البناء تشتغل أوفلاين من الملفات المرفقة. أمر `--verify-only` يفحص المصادر الثلاثة الأساسية، والـpipeline يفحص كمان أرشيف GTFS الإضافي. شغّلي الداشبورد من نفس المجلد وافتحي العنوان المحلي اللي يظهر في الطرفية. لو ظهر `ModuleNotFoundError` اتأكدي إنك بتستخدمي Python من البيئة اللي ثبّتِ فيها المكتبات.

## هيكل التسليم

| المسار | المحتوى |
| --- | --- |
| [data/raw](data/raw) | نسخ المصادر الخام المؤرّخة وملفات البصمات الخاصة بيها |
| [data/interim](data/interim) | مخرجات قراءة المصادر والتنظيف والدمج ومدخلات التحويل |
| [data/rejected](data/rejected) | سجلات مستبعدة مع سبب الاستبعاد |
| [data/final](data/final) | جداول المشروع الأساسية، قاموس الأعمدة، التحليلات وملحق الأتوبيس |
| [reports](reports) | تقارير الجودة والمطابقة والتحقق والرسومات الستة بصيغتي PNG وSVG |
| [src](src) و[tests](tests) | كود المعالجة والاختبارات |
| [dashboard](dashboard) | واجهة Streamlit لعرض البيانات، والفلاتر وتنزيل CSV |
| [notebooks](notebooks) | دفاتر الاستكشاف والمراجعة |
| [team_work](team_work) | مساهمات الفريق والملفات المرتبطة بكل دور |
| [logs](logs) و[schedule.md](schedule.md) | سجل التشغيل بتوقيت UTC وخطة الجدولة وإعادة المحاولة |

ملفات `reports/history` الباقية مدخلات ثابتة لإعادة إنتاج مقارنة الإصدارات وتتبع تغيّر معرّفات المحطات. بياناتها لا تدخل في تحديد المطابقات الحالية.

## مسار البيانات والنتيجة المتوقعة

1. المعالجة تبدأ بفحص بصمات GeoNames وOSM وWikipedia، وبعدها استخراج الجداول وتوحيد الحقول مع الاحتفاظ بمعرّفات المصادر.
2. التنظيف يراجع التكرار والمطابقات بالأسماء والمسافة والأدلة المتاحة. القبول يتطلب مسافة أقل من 300 متر. قرارات المراجعة المعتمدة محفوظة في [ملف قرارات المطابقة](reports/matching_review_decisions.csv).
3. الدمج يربط المحطات والخطوط بمفاتيح ثابتة، والتحويل يحافظ على دقة تاريخ الافتتاح حسب ما يتيحه المصدر. النشر يراجع المفاتيح والإحداثيات وأدلة العضوية قبل استبدال المخرجات النهائية.
4. الجدول الأساسي فيه **498 كيان محطة وموقف، و5 خطوط، و111 علاقة محطة–خط**. مراجعة الـ199 حالة القديمة خلصت بقبول حالة، واستبعاد 55 من الدمج، وتأجيل 143 لحين توفر دليل. [المراجعة التفصيلية](reports/pending_199_reassessment.csv)

## قراءة البيانات والتتبّع

- [stations.csv](data/final/stations.csv) فيه صف لكل محطة أو موقف، و[lines.csv](data/final/lines.csv) فيه صف لكل خط أساسي. مفتاح [station_lines.csv](data/final/station_lines.csv) هو الزوج `station_id` و`line_id`.
- تتبّع محطة يبدأ من `station_id`، ثم [جدول ربط سجلات المصادر](data/final/station_source_crosswalk.csv). استخدمي `source_record_id` وصاحب المصدر للوصول للسجل الخام، و[دليل عضوية المحطة في الخط](data/final/station_line_evidence.csv) لمعرفة مصدر كل ارتباط.
- [ملحق CTA](data/final/bus_gtfs) من Transport for Cairo يضم **244 معرّف مسار و17,234 علاقة موقف–مسار** من نسخة GTFS لفترة 2025. رابط [project_stop_routes.csv](data/final/bus_gtfs/project_stop_routes.csv) فيه **73 عضوية خط لـ11 موقف موجود في المشروع**. استخدمي `station_id` لربط الصفوف بجدول المشروع. [مصدر الملحق وطريقة التحقق](reports/BUS_GTFS_AND_MATCH_REVIEW.md)
- [قاموس الأعمدة](data/final/data_dictionary.csv) يوضح المفاتيح وأنواع البيانات. [ملحوظات الرسومات](reports/visualization_notes.md) تشرح مصدر كل شكل ووحدة العد.

## قبل المناقشة والتسليم

راجعي [نتيجة التحقق النهائية](reports/final_verification_summary.md) و[دليل المناقشة](reports/ORAL_DEFENSE_GUIDE.md). النتيجة المتوقعة هي **130 اختبار ناجح** و**45 فحص نشر ناجح، وصفر فشل، و3 تحذيرات موثّقة**. تغطية الأتوبيس التاريخية وحالات المطابقة المؤجلة لا تثبت التشغيل الحالي. اسم `team_XX` باقي لحين تأكيد رقم الفريق. التفاصيل الرسمية وسجل Git الأصلي في [تأكيدات الفريق](TEAM_CONFIRMATION_REQUIRED.md).
