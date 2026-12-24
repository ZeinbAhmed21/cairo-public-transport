# تشغيل المشروع وهيكله

ابدأ من [README](../README.md) للتقرير الرسمي، أو [دليل التسليم والمناقشة](submission_checklist.md) للمراجعة الأخيرة. الأوامر بتتكتب من جذر المشروع على Python 3.10.

## التشغيل

على Windows شغّل `.\start.ps1` أو افتح `start.cmd`. السكريبت بيجهّز `.venv` لأول مرة. استخدم `start.cmd -Offline` لإعادة البناء، و`start.cmd -Offline -VerifyOnly` لفحص البصمات، و`start.cmd -Offline -Dashboard` لفتح الداشبورد بعد تثبيت المتطلبات. طريقة التشغيل اليدوي:

```text
python -m src.phase1 --verify-only
python -m src.pipeline
python -m pytest -q
python -m streamlit run dashboard/app.py
```

على macOS أو Linux أنشئ البيئة بـ `python3 -m venv .venv` وشغّل `.venv/bin/python -m pip install -r requirements.txt`، وبعدها استخدم مفسّر البيئة مع الأوامر اللي فوق. لو فحص النشر فشل، افتح [نتائج التحقق](../reports/evidence/publication/validation_results.csv) وفلتر على `FAIL`. اللوج الرئيسي في [logs/pipeline.log](../logs/pipeline.log) بتوقيت UTC.

## الخريطة

| المكان | مسؤوليته |
| --- | --- |
| [قراءة المصادر](../src/sources) | اللقطات في `data/raw` بتدخل المرحلة دي وتطلع الجداول المستخرجة في [data/interim/sources](../data/interim/sources). |
| [التنظيف والمطابقة](../src/stages/cleaning) | الجداول المستخرجة بتطلع جداول مطابقة وتصنيف في [data/interim/cleaning](../data/interim/cleaning) مع [ملف جودة الحقول](../reports/evidence/cleaning/field_profile.csv). |
| [الدمج والتجهيز](../src/stages/integration) | مجموعات المطابقة بتتحول لأكواد محطات وخطوط وعلاقات، وبعدها بتتجهّز الجداول في [data/interim/transformation_input](../data/interim/transformation_input). [أعداد الدمج](../reports/evidence/integration/pair_counts.csv) هي المصدر اللي بتقرأ منه الرسومات والواجهة. |
| [النشر والتحقق](../src/stages/publication) | المرحلة بتضيف التواريخ ومسارات الباص، وتتحقق من الجداول، وتنشر [data/final](../data/final) والرسومات. [الصفوف المستبعدة من النشر](../data/rejected/publication_scope_exclusions.csv) بتتسجل مع أسبابها. |
| [src/common](../src/common) | الإعدادات المشتركة، معالجة النصوص، والمسافات وبصمات الملفات |
| [data](../data) | `raw` للّقطات الأصلية، `interim` لمخرجات المراحل، `rejected` لأسباب الاستبعاد، و`final` للتسليم |
| [reports](../reports/README.md) | التقارير الأساسية عند مدخل المجلد. الأدلة التفصيلية حسب المرحلة جوه `evidence`، وقرارات المراجعة في `reviews` |
| [dashboard](../dashboard) · [tests](../tests) · [notebooks](../notebooks) | الواجهة والاختبارات والاستكشاف |

الـpipeline بيبدأ من [src/pipeline.py](../src/pipeline.py). ملفات الـCSV الوسيطة بتستخدم UTF-8، وبتحفظ معرّفات المصادر كنص. الإحداثيات بنظام WGS84، والخانة الفارغة معناها إن المصدر ما أثبتش القيمة. جدول الربط النهائي مفتاحه `station_id + line_id`. تاريخ المحطة هو أقدم افتتاح له دليل، والتاريخ الجزئي بيستخدم أول يوم مع عمود بيحفظ دقة المصدر. [قاموس البيانات](../data/final/data_dictionary.csv) · [سياسة القيم الناقصة](../reports/evidence/cleaning/missing_value_policy.md)

## الداشبورد

شغّل أمر Streamlit وافتح العنوان اللي بيطبعه، عادةً `http://localhost:8501`. صفحات **Network map** و**Network analytics** بتعرض الخطوط والمحطات، و**Provenance** بتتتبّع المصادر، و**Validation** و**Figures** بيعرضوا نتائج الفحص والرسومات. صفحة **Data explorer** بتفلتر وتصدّر الجداول بـCSV. مثلاً `?page=Figures` بيفتح الرسومات مباشرة. الواجهة بتقرأ المخرجات المحلية.

## جمع مصدر جديد

الجمع منفصل عن التشغيل الأوفلاين، واللقطة الأصلية بتفضل محفوظة. دليل أوامر GeoNames وOverpass وشروط كاش Wikipedia موجود في [تقييم المصادر](../reports/source_evaluation.md).
