# Matching review sign-off sheet

The experiment and counts in this sheet refer to the original three-source inventory, before dated CTA routes were published in the main network. [Current publication](../evidence/publication/date_processing_report.md)

**What you are signing.** 58 decisions in `reports/reviews/matching_review_decisions.csv`, one line in `config.yaml`
(`review.reviewer_name`). Until it is filled every row reads `PENDING - reviewer not assigned`. Signing means: you accept
all 58 as they stand, three approvals and 55 rejections, including the 15 that the project owner ruled on.

## Settled: the 15 that were held

**The ruling.** The project owner ruled on 24 December 2026 that a record labelled `train` is not evidence for a metro
station: where the modes differ, the two records describe different entities. All 15 pairs are rejected, and the
decisions file records that ruling against each of them.

### 11 pairs where one side is labelled a railway station

Nine are GeoNames, which has no metro category for Egypt and files Line 1 and Line 2 stations under its
railway-station code; two are OSM nodes. Name and distance agree, the mode does not.

| Station | Pair | Distance | Modes |
| --- | --- | --- | --- |
| محطة كلية الزراعة / كلية الزراعة | GeoNames 7916154 / OSM node_9164359294 | 9.4 m | train / subway |
| شبرا الخيمة / شبرا الخيمة | OSM node_272197931 / Wikipedia WIKI-T2-R020 | 11.1 m | train / subway |
| محطة مترو بولاق الدكرور / بولاق الدكرور | OSM node_2265685736 / Wikipedia WIKI-T3-R033 | 12.4 m | train / subway |
| محطة كلية الزراعة / كلية الزراعة | GeoNames 7916154 / OSM node_4978060958 | 12.8 m | train / subway |
| محطة قطار شبرا الخيمة / شبرا الخيمة | GeoNames 7916127 / Wikipedia WIKI-T2-R020 | 25.1 m | train / subway |
| محطة كلية الزراعة / كلية الزراعة | GeoNames 7916154 / Wikipedia WIKI-T2-R019 | 25.9 m | train / subway |
| منشية الصدر / منشية الصدر | GeoNames 352876 / OSM node_4979331196 | 26.5 m | train / subway |
| منشية الصدر / منشية الصدر | GeoNames 352876 / OSM node_5349031077 | 26.5 m | train / subway |
| منشية الصدر / منشية الصدر | GeoNames 352876 / Wikipedia WIKI-T1-R025 | 29.9 m | train / subway |
| السادات / السادات | GeoNames 7922584 / Wikipedia WIKI-T1-R019 | 32.3 m | train / subway |
| السادات / السادات | GeoNames 7922584 / OSM node_5349031083 | 42.3 m | train / subway |

### 4 pairs where the OSM node is a construction record

| Station | Pair | Distance | Modes |
| --- | --- | --- | --- |
| جيزة / الجيزة | OSM node_13481565286 / Wikipedia WIKI-T2-R004 | 115.6 m | subway / subway |
| الجيزة / جيزة | GeoNames 8357683 / OSM node_13481565286 | 136.5 m | subway / subway |
| الملك الصالح / الملك الصالح | OSM node_13481577267 / Wikipedia WIKI-T1-R016 | 172.0 m | subway / subway |
| الملك الصالح / الملك الصالح | GeoNames 8537461 / OSM node_13481577267 | 212.8 m | subway / subway |

### What the ruling changed

Nothing in the published dataset. All 15 pairs were already recorded as rejected in the decisions file, so the counts
stay exactly as they were: 934 candidates, 138 accepted, 143 pending and 653 rejected. The integration handover that
feeds publication carries 498 eligible entities, 5 lines and 111 links, and the published tables hold 2,739 stations,
249 lines/variants and 17,345 relationships. The two fixes an earlier draft of this sheet described, excluding label-
conflict sources from mode evidence and stabilising `cleaning_group_id`, are not needed for this release, because
nothing is merged.

## What you are accepting: 3 approvals and 40 rejections

- **3 approvals**, all plainly right: `جامعة الدول` / `جامعة الدول العربية` (same Gamaet El-Dowal station, 14 m),
  `سانت تيريزا` / `سانتا تريزا` (two spellings, 14 m), `هليوبوليس` / `ميدان هليوبوليس` (same Line 3 station, 16 m).
- **40 rejections**, every one a name shared by two different facilities: bus stops named after metro stations
  (`Métro Ataba` against `العتبة`, `Tawfikia Metro Station` against `التوفيقية`, `Bab Al Shaaria Sq.` against `باب الشعرية`,
  `Abdo Basha` against `عبده باشا`, `Al Geish Sq.` against `الجيش`, the Adly Mansour BRT stops against `عدلي منصور`,
  `Kobry Al Qobba Bus Station` against `كوبري القبة`, `موقف المنيب` against `المنيب`, `موقف أوتوبيسات المظلات` against
  `المظلات`); monorail stops against metro stations (`محطة مونوريل استاد القاهرة` against `الإستاد`, Wadi El-Nil); the
  Ramses railway terminal against the metro station beneath it; and Shubra El-Kheima rail against the metro terminus.

Merging any of those would attach bus or railway evidence to a metro station and inflate its source count.

## Not in this sheet

143 candidates are still undecided and stay in the queue: 128 osm_station_anchor_needs_confirmation, 7 mode_needs_confirmation, 4 multiple_candidates_same_source, 3 similar_name_requires_manual_review, 1 cluster_requires_direct_evidence.
128 of them are one pattern, an OSM point that is a platform or stop position with no station anchor.

## What signing changes

Nothing in the published numbers: 2,739 stations, 249 lines/variants, 17,345 relationships and 50 PASS / 0 FAIL / 3
WARNING across 53 checks stay as they are, because every decision here involves a record outside the published modes.
Signing fills the reviewer name into all 58 rows and replaces the pending label in the report. It is an attestation, not
a recomputation.
