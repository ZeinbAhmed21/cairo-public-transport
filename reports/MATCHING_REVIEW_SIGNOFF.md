# Matching review sign-off sheet

**What is being signed.** 58 decisions in `reports/matching_review_decisions.csv`. Every one was written by the
pipeline's snapshot-evidence pass and carries `reviewed_by = PENDING - reviewer not assigned`, because `config.yaml` has no
reviewer name yet. This sheet is an independent read of them, so whoever signs is not signing blind.

**How I checked.** Each pair was re-derived from `data/interim/cleaning/station_matches.csv`: both names, both normalized
names, distance, mode and feature role on each side. Each was then read against the brief's rules: 300 m is a hard
ceiling, two modes are two entities, an OSM platform is not a station anchor. The doubtful ones were read against what is
known about the stations themselves.

**The 58 in one line.** 3 approve, 55 reject. 40 of the rejects rest on evidence I agree with.
15 do not, and they are why this sheet exists.

## A. Same name, metres apart, rejected because one side is labelled a railway station (11)

### A1. The label is GeoNames's, not the station's (9)

| Station | Pair | Name similarity | Distance | Modes |
| --- | --- | --- | --- | --- |
| محطة كلية الزراعة / كلية الزراعة | GeoNames 7916154 / OSM node_9164359294 | 1.00 | 9.4 m | train / subway |
| محطة كلية الزراعة / كلية الزراعة | GeoNames 7916154 / OSM node_4978060958 | 1.00 | 12.8 m | train / subway |
| محطة قطار شبرا الخيمة / شبرا الخيمة | GeoNames 7916127 / Wikipedia WIKI-T2-R020 | 1.00 | 25.1 m | train / subway |
| محطة كلية الزراعة / كلية الزراعة | GeoNames 7916154 / Wikipedia WIKI-T2-R019 | 1.00 | 25.9 m | train / subway |
| منشية الصدر / منشية الصدر | GeoNames 352876 / OSM node_4979331196 | 1.00 | 26.5 m | train / subway |
| منشية الصدر / منشية الصدر | GeoNames 352876 / OSM node_5349031077 | 1.00 | 26.5 m | train / subway |
| منشية الصدر / منشية الصدر | GeoNames 352876 / Wikipedia WIKI-T1-R025 | 1.00 | 29.9 m | train / subway |
| السادات / السادات | GeoNames 7922584 / Wikipedia WIKI-T1-R019 | 1.00 | 32.3 m | train / subway |
| السادات / السادات | GeoNames 7922584 / OSM node_5349031083 | 1.00 | 42.3 m | train / subway |

These are all Line 1 or Line 2 metro stations. GeoNames has no metro feature code for Egypt, so it files them under its
railway-station code and the mode column says `train` where OSM and Wikipedia say `subway`. At 9 to 43 m with an identical
normalized name, the two records describe one place; what disagrees is the label, not the geography.

**Cost of rejecting them.** Train-mode records sit outside the published modes (`eligibility.target_modes`), so no station
is added or removed either way. What is lost is corroboration: those stations cannot cite GeoNames in `sources` and
`source_count`, which is the evidence a marker looks for when asking whether a station is real.

### A2. The label is OSM's, and one of them is arguable (2)

| Station | Pair | Name similarity | Distance | Modes |
| --- | --- | --- | --- | --- |
| شبرا الخيمة / شبرا الخيمة | OSM node_272197931 / Wikipedia WIKI-T2-R020 | 1.00 | 11.1 m | train / subway |
| محطة مترو بولاق الدكرور / بولاق الدكرور | OSM node_2265685736 / Wikipedia WIKI-T3-R033 | 1.00 | 12.4 m | train / subway |

`محطة مترو بولاق الدكرور` carries "metro" in its own name, so the `train` tag on that node is a tagging slip and the pair
looks right. Shubra El-Kheima is the genuine doubt: the railway terminus and the metro terminus stand next to each other,
11 m is inside a station forecourt, and I cannot tell from the record whether that node is the rail station or the metro
one.

### What settles A

One sentence from the reviewer: in this dataset, does a record labelled `train` that sits on a metro station count as
evidence for that station? If yes, all 11 flip to approve. If no, they stay rejected and the report should say why, so the
next reader does not re-derive it.

## B. Same mode, same name, rejected because the OSM record is a construction feature (4)

| Station | Pair | Name similarity | Distance | Modes |
| --- | --- | --- | --- | --- |
| جيزة / الجيزة | OSM node_13481565286 / Wikipedia WIKI-T2-R004 | 1.00 | 115.6 m | subway / subway |
| الجيزة / جيزة | GeoNames 8357683 / OSM node_13481565286 | 1.00 | 136.5 m | subway / subway |
| الملك الصالح / الملك الصالح | OSM node_13481577267 / Wikipedia WIKI-T1-R016 | 1.00 | 172.0 m | subway / subway |
| الملك الصالح / الملك الصالح | GeoNames 8537461 / OSM node_13481577267 | 1.00 | 212.8 m | subway / subway |

Giza and El-Malek El-Saleh. Both sides say `subway` and the names match, but the OSM node is tagged as a construction
record rather than a station anchor, so the pair is held apart. At 116 and 213 m the points are further apart than a
platform, which supports the caution, and both are places where a station and its construction footprint are not the same
point. I would not call these settled either way without someone who knows the two sites.

**What settles B.** Whether the OSM node is the station under construction or the station itself.

## C. The 40 rejects I agree with

Every one is a name shared by two different facilities, not two records of one facility:

- bus stops and bus stations named after a metro station: `Métro Ataba` against `العتبة`, `Tawfikia Metro Station`
  against `التوفيقية`, `Bab Al Shaaria Sq.` against `باب الشعرية`, `Abdo Basha` against `عبده باشا`, `Al Geish Sq.`
  against `الجيش`, the Adly Mansour BRT stops against `عدلي منصور`, `Kobry Al Qobba Bus Station` against `كوبري القبة`,
  `موقف المنيب` against `المنيب`, `موقف أوتوبيسات المظلات` against `المظلات`;
- a monorail stop and a metro station sharing a name: `محطة مونوريل استاد القاهرة` and `استاد القاهرة` against `الإستاد`,
  the Wadi El-Nil monorail stop against `وادي النيل`;
- the Ramses railway terminal against the metro station beneath it. The matcher reaches them through the `رمسيس` alias,
  which is correct: the metro station was renamed El-Shohada, and the railway station is still a different building;
- Shubra El-Kheima railway station against the metro terminus, 220 m apart, correctly kept apart.

Merging any of these would attach bus or railway evidence to a metro station and inflate its source count.

## D. The 3 approvals

| Station | Pair | Name similarity | Distance | Modes |
| --- | --- | --- | --- | --- |
| جامعة الدول / جامعة الدول العربية | OSM node_11923472283 / Wikipedia WIKI-T3-R032 | 0.86 | 13.9 m | subway / subway |
| سانت تيريزا / سانتا تريزا | OSM node_316634831 / Wikipedia WIKI-T2-R016 | 0.91 | 14.4 m | subway / subway |
| هليوبوليس / ميدان هليوبوليس | OSM node_7153613353 / Wikipedia WIKI-T3-R009 | 0.82 | 16.1 m | subway / subway |

All three are right: `جامعة الدول` and `جامعة الدول العربية` are the same Gamaet El-Dowal station; `سانت تيريزا` and
`سانتا تريزا` are two spellings of Santa Teresa; `هليوبوليس` and `ميدان هليوبوليس` are the same Line 3 station, 16 m
apart.

## E. Not in this sheet: 143 pairs still in the queue

The pipeline has not decided these, so they are not part of the sign-off.

| Reason | Pairs |
| --- | --- |
| osm_station_anchor_needs_confirmation | 128 |
| mode_needs_confirmation | 7 |
| multiple_candidates_same_source | 4 |
| similar_name_requires_manual_review | 3 |
| cluster_requires_direct_evidence | 1 |

128 of them are one pattern: an OSM point that is a platform or stop position with no station anchor. They stay queued
until someone confirms the anchor; the Cleaning & matching page lists them as such.

## F. What signing does and does not change

- Nothing in the published numbers. Every decision here involves a record outside the published modes, so the 498
  stations, 5 lines and 111 links are unaffected by any ruling on this sheet.
- If section A is flipped, the pipeline has to be re-run: those stations gain a source, `sources` and `source_count`
  change in `data/final/stations.csv`, and figure 6 plus the matching tables regenerate.
- The single switch is `config.yaml` -> `review.reviewer_name`. It is empty today, and filling it writes the reviewer's
  name into all 58 rows and into the report in place of the pending label. I have not filled it, and will not until
  the reviewer says so.
