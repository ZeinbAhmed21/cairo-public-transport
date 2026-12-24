# Matching review sign-off sheet

The experiment and counts in this sheet refer to the original three-source inventory, before dated CTA routes were published in the main network. [Current publication](../evidence/publication/date_processing_report.md)

**What you are signing.** 58 decisions in `reports/reviews/matching_review_decisions.csv`, one line in `config.yaml`
(`review.reviewer_name`). Until it is filled every row reads `PENDING - reviewer not assigned`. Signing means: you accept
the 43 decisions below as they stand, and you have read the 15 I could not settle.

## Read these first: the 15 that are not settled

**11 pairs where one side is labelled a railway station, 9 to 43 m apart with the same name.** Nine are GeoNames, which has
no metro category for Egypt and files Line 1 and Line 2 stations under its railway-station code; two are OSM nodes.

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

I tried accepting them and measured it: the pipeline takes 4 of them and the published counts do not move (498 / 5 / 111
either way), but two things go wrong. The merged station's `transport_mode` flips on the two stations that accept the
record, because a `train` label becomes part of the mode evidence, which is exactly what must not happen. And
`cleaning_group_id` is a running number, so merging two groups renumbers 287 stations. Neither is acceptable this close to
submission, so they are held. What I need from you is one sentence: does a GeoNames `train` record on a metro station count
as evidence for that station? If yes, the pipeline needs the two small fixes first (exclude label-conflict sources from
mode evidence, make the group id stable) and then the count becomes 142 accepted, 649 rejected.

**4 pairs where both sides are subway and the OSM node is a construction record.** Unresolved, not decided:

| Station | Pair | Distance | Modes |
| --- | --- | --- | --- |
| جيزة / الجيزة | OSM node_13481565286 / Wikipedia WIKI-T2-R004 | 115.6 m | subway / subway |
| الجيزة / جيزة | GeoNames 8357683 / OSM node_13481565286 | 136.5 m | subway / subway |
| الملك الصالح / الملك الصالح | OSM node_13481577267 / Wikipedia WIKI-T1-R016 | 172.0 m | subway / subway |
| الملك الصالح / الملك الصالح | GeoNames 8537461 / OSM node_13481577267 | 212.8 m | subway / subway |

116 to 213 m apart at Giza and El-Malek El-Saleh. Nothing in the data says whether the OSM node is the station under
construction or the station itself, so they stay out of the published set and out of the sign-off.

## What you are accepting: the 43 I would sign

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

Nothing in the published numbers: 498 stations, 5 lines, 111 links, 45 PASS / 0 FAIL / 3 WARNING stay as they are, because
every decision here involves a record outside the published modes. Signing fills the reviewer name into all 58 rows and
replaces the pending label in the report. It is an attestation, not a recomputation.
