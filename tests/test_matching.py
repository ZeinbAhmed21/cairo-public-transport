"""Matching rules: distance, name similarity, evidence and ambiguity."""
import math

import pandas as pd
import pytest

from src import matching
from src.cairo_conventions import CONFIG
from src.cleaning import MATCHING
from src.matching import (
    Entity,
    candidate_rows,
    decide,
    haversine_m,
    name_similarity_score,
    resolve_ambiguity,
)

# One degree of latitude on the 6,371 km sphere used by the matcher.
DEGREE_M = matching.EARTH_RADIUS_M * math.pi / 180


def point(distance_m, lat=30.05, lon=31.25):
    """A point exactly distance_m north of (lat, lon)."""
    return lat + distance_m / DEGREE_M, lon


def entity(name, source="OSM", lat=30.05, lon=31.25, modes=("subway",), lines=(), key=None):
    return Entity(
        entity_id=key or f"{source}:{name}",
        source=source,
        record_ids=[key or name],
        display_name_ar="",
        display_name_en=name,
        names_ar=[],
        names_en=[name.casefold()] if name else [],
        modes=set(modes),
        lines=set(lines),
        lat=lat,
        lon=lon,
        station_type="|".join(modes),
    )


def pool(*entities):
    return {item.entity_id: item for item in entities}


def test_haversine_matches_a_known_distance():
    # Cairo centre to the Giza pyramids, about 11.6 km apart.
    distance = haversine_m(30.0444, 31.2357, 29.9792, 31.1342)
    assert 11_000 < distance < 12_500


def test_name_similarity_is_one_for_identical_normalised_names():
    assert name_similarity_score("nasser", "nasser") == 1.0
    assert name_similarity_score("maadi", "el maadi") < MATCHING["name_similarity_min"]


def test_a_pair_at_exactly_300_m_is_rejected():
    """The brief fixes 300 m as the limit: at 300 m the match is not approved."""
    left = entity("Maadi", source="Wikipedia", lines=("Line 1",))
    right = entity("Maadi", lat=point(MATCHING["max_distance_m"])[0])
    status, reason = decide(MATCHING["max_distance_m"], 1.0, left, right)
    assert status == "rejected"
    assert reason == "distance_at_or_above_300m"


def test_a_pair_just_inside_300_m_is_accepted():
    left = entity("Maadi", source="Wikipedia", lines=("Line 1",))
    distance = haversine_m(30.05, 31.25, *point(299.9))
    status, _ = decide(distance, 1.0, left, entity("Maadi"))
    assert distance < MATCHING["max_distance_m"]
    assert status == "accepted"


def test_distance_alone_does_not_accept_a_pair():
    left = entity("Maadi", source="Wikipedia")
    right = entity("Helwan", lat=point(20)[0])
    status, reason = decide(20.0, name_similarity_score("maadi", "helwan"), left, right)
    assert status == "rejected"
    assert reason == "low_name_similarity"


def test_name_alone_does_not_accept_a_pair():
    left = entity("Maadi", source="Wikipedia")
    right = entity("Maadi", lat=point(340)[0])
    status, reason = decide(340.0, 1.0, left, right)
    assert status == "rejected"
    assert reason == "distance_at_or_above_300m"


def test_conflicting_line_evidence_goes_to_review():
    left = entity("Attaba", source="Wikipedia", lines=("Line 2",))
    right = entity("Attaba", lines=("Line 3",))
    status, reason = decide(40.0, 1.0, left, right)
    assert (status, reason) == ("needs_review", "conflicting_line_evidence")


def test_conflicting_station_type_goes_to_review():
    left = entity("El Geish", source="Wikipedia", modes=("subway",))
    right = entity("El Geish", modes=("bus",))
    status, reason = decide(25.0, 1.0, left, right)
    assert (status, reason) == ("needs_review", "conflicting_station_type")


def test_rail_and_metro_conflicts_are_held_for_review():
    left = entity("Saray El Qobba", source="GeoNames", modes=("train",))
    right = entity("Saray El Qobba", modes=("subway",))
    assert decide(20.0, 1.0, left, right) == ("needs_review", "conflicting_station_type")


def test_missing_coordinates_are_reviewed_not_assumed():
    left = entity("Maadi", source="Wikipedia")
    right = entity("Maadi", lat=None, lon=None)
    status, reason = decide(None, 1.0, left, right)
    assert (status, reason) == ("needs_review", "missing_coordinates_distance_not_assumed")


def test_missing_coordinates_appear_in_the_candidate_table():
    left = entity("Maadi", source="Wikipedia")
    right = entity("Maadi", lat=None, lon=None)
    rows = candidate_rows(pool(left, right))
    assert len(rows) == 1
    row = rows.iloc[0]
    assert row["distance_m"] == ""
    assert row["match_status"] == "needs_review"
    assert row["decision_reason"] == "missing_coordinates_distance_not_assumed"


def test_pairs_beyond_the_candidate_radius_are_not_listed():
    left = entity("Maadi", source="Wikipedia")
    right = entity("Maadi", lat=point(MATCHING["candidate_radius_m"] + 20)[0])
    rows = candidate_rows(pool(left, right))
    assert rows.empty


def test_a_pair_inside_the_window_is_recorded_even_with_a_weak_name():
    left = entity("Maadi", source="Wikipedia")
    right = entity("Zahraa", lat=point(30)[0])
    rows = candidate_rows(pool(left, right))
    assert len(rows) == 1
    assert rows.iloc[0]["match_status"] == "rejected"
    assert rows.iloc[0]["decision_reason"] == "low_name_similarity"


def test_the_best_of_two_candidates_wins_and_the_other_is_reviewed():
    station = entity("Maadi", source="Wikipedia", lat=30.05, lon=31.25)
    close = entity("Maadi", lat=point(15)[0])
    far = entity("Maadi", lat=point(120)[0], key="OSM:far")
    rows = resolve_ambiguity(candidate_rows(pool(station, close, far)))
    accepted = rows.loc[rows["match_status"].eq("accepted")]
    assert len(accepted) == 1

    def osm_side(row):
        return row["entity_id_a"] if row["source_a"] == "OSM" else row["entity_id_b"]

    assert osm_side(accepted.iloc[0]) == close.entity_id
    reviewed = rows.loc[rows["match_status"].eq("needs_review")]
    assert osm_side(reviewed.iloc[0]) == far.entity_id
    assert reviewed.iloc[0]["decision_reason"] == "multiple_candidates_same_source"


def test_thresholds_come_from_config():
    assert matching.MATCHING is CONFIG["matching"]
    assert MATCHING["max_distance_m"] == 300
    assert MATCHING["candidate_radius_m"] > MATCHING["max_distance_m"]
    assert 0 < MATCHING["name_similarity_min"] <= MATCHING["auto_accept_name_similarity"] <= 1


def test_a_three_source_group_needs_direct_evidence_for_every_pair():
    wiki = entity("Sadat", source="Wikipedia", lat=30.0444, lon=31.2355)
    osm = entity("Sadat", lat=30.0445, lon=31.2356)
    geo = entity("Sadat", source="GeoNames", lat=30.0446, lon=31.2357)
    rows = candidate_rows(pool(wiki, osm, geo))
    rows = resolve_ambiguity(rows)
    groups = matching.build_groups(rows, pool(wiki, osm, geo))
    assert sorted(len(members) for members in groups.values()) == [3]

    

def test_tied_nearby_competitors_are_both_held():
    wiki = entity("Maadi", source="Wikipedia")
    left = entity("Maadi", key="OSM:a", lat=point(15)[0])
    right = entity("Maadi", key="OSM:b", lat=point(22)[0])
    rows = resolve_ambiguity(candidate_rows(pool(wiki, left, right)))
    assert set(rows.match_status) == {"needs_review"}


def test_construction_lifecycle_cannot_auto_match():
    wiki = entity("Maadi", source="Wikipedia")
    osm = entity("Maadi", lat=point(15)[0])
    osm.lifecycle = "under_construction"
    assert decide(15, 1, wiki, osm) == ("needs_review", "construction_or_inactive_evidence")


def test_incomplete_triangle_never_merges_all_three():
    wiki = entity("Maadi", source="Wikipedia")
    osm = entity("Maadi", lat=point(15)[0])
    geo = entity("Maadi", source="GeoNames", lat=point(35)[0])
    entities = pool(wiki, osm, geo)
    rows = candidate_rows(entities)
    rows.loc[rows.source_a.eq("GeoNames") & rows.source_b.eq("Wikipedia"), "match_status"] = "needs_review"
    groups = matching.build_groups(rows, entities)
    assert sorted(map(len, groups.values())) == [1, 2]
    assert "cluster_requires_direct_evidence" in set(rows.decision_reason)


@pytest.mark.parametrize("distance,score,allowed", [(25, 0.9, True), (300, 1, False), (25, 0.7, False)])
def test_review_decisions_are_reproducible_and_cannot_override_hard_limits(tmp_path, distance, score, allowed):
    wiki = entity("Maadi", source="Wikipedia")
    osm = entity("Maadi", lat=point(20)[0])
    rows = candidate_rows(pool(wiki, osm))
    rows.loc[0, ["distance_m","name_similarity_score"]] = (distance,score)
    row = rows.iloc[0]
    decision = {k: row[k] for k in matching.REVIEW_KEYS}
    decision.update(match_id=matching.pair_id(decision), review_decision="approve",
                    distance_m=distance, name_similarity_score=score, previous_status="needs_review",
                    decision_reason="test review", evidence="test snapshot", reviewed_by="test",
                    review_method="snapshot_evidence")
    path = tmp_path / "decisions.csv"
    pd.DataFrame([decision], columns=matching.REVIEW_INPUT_COLUMNS).to_csv(path,index=False)
    if not allowed:
        with pytest.raises(ValueError, match="breaches"):
            matching.apply_review_decisions(rows,path)
        return
    once = matching.apply_review_decisions(rows,path)
    twice = matching.apply_review_decisions(rows,path)
    pd.testing.assert_frame_equal(once,twice)
    assert once.iloc[0].decision_origin == "snapshot_evidence"


def test_the_configured_limit_can_tighten_but_never_relax_the_brief():
    """The brief's 300 m is a ceiling: config may be stricter, never looser."""
    from src.cairo_conventions import BRIEF_MATCH_LIMIT_M, match_distance_limit

    assert BRIEF_MATCH_LIMIT_M == 300
    assert match_distance_limit(300) == 300
    assert match_distance_limit(500) == 300
    assert match_distance_limit(120) == 120
    assert match_distance_limit("") == 300
