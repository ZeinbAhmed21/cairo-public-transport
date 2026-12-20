import pandas as pd
import pytest

from src.integration import CLEAN, build_entities, load_inputs, load_match_review, run


def test_integration_uses_cleaning_groups_and_preserves_interchange():
    tables, review, sources, pairs, checks = run()
    assert checks.passed.all()
    assert sources.crosswalk_rows.sum() == sources.input_rows.sum() == 4233
    assert pairs.accepted_pairs.sum() == review.decision.eq("accepted").sum()
    assert pairs.accepted_pairs.equals(pairs.both)
    assert (pairs.both + pairs.left_only + pairs.right_only).equals(pairs.outer_rows)
    trace = tables["station_source_crosswalk"]
    sadat = trace.loc[trace.source_record_id.isin(["WIKI-T1-R019", "WIKI-T2-R010"])]
    assert len(sadat) == 2 and sadat.station_id.nunique() == 1
    link_rows = tables["station_lines"]
    assert set(link_rows.loc[link_rows.station_id.eq(sadat.station_id.iloc[0]), "line_id"]) == {"Line 1", "Line 2"}
    bus = tables["lines"].set_index("line_id").loc["bus:ref:990"]
    assert bus.station_count == 0 and bus.coverage_status == "insufficient_source_links"


def test_inconsistent_accepted_pair_file_is_rejected(tmp_path, monkeypatch):
    import src.integration as integration
    original = CLEAN / "station_matches.csv"
    candidate_lines = original.read_text(encoding="utf-8-sig").splitlines()
    (tmp_path / original.name).write_text("\n".join(candidate_lines[:-1]) + "\n", encoding="utf-8")
    monkeypatch.setattr(integration, "CLEAN", tmp_path)
    _, records = load_inputs_from_original_mapping(tmp_path)
    _, components, groups, _ = build_entities(records)
    with pytest.raises(ValueError, match="accepted pair file disagree"):
        load_match_review(components, groups)


def test_match_distance_allows_csv_rounding_but_rejects_changed_evidence(tmp_path, monkeypatch):
    import src.integration as integration
    from src.cairo_conventions import CSV_ENCODING

    _, records = load_inputs()
    _, components, groups, _ = build_entities(records)
    matches = pd.read_csv(CLEAN / "station_matches.csv", encoding=CSV_ENCODING)
    path = tmp_path / "station_matches.csv"
    original = matches.loc[0, "distance_m"]
    # Keep the test below the documented acceptance boundary.
    matches.loc[0, "distance_m"] = original + 1e-10
    matches.to_csv(path, index=False, encoding=CSV_ENCODING)
    monkeypatch.setattr(integration, "CLEAN", tmp_path)
    load_match_review(components, groups)

    matches.loc[0, "distance_m"] = original + 0.01
    matches.to_csv(path, index=False, encoding=CSV_ENCODING)
    with pytest.raises(ValueError, match="accepted pair file disagree"):
        load_match_review(components, groups)


def load_inputs_from_original_mapping(tmp_path):
    mapping = CLEAN / "station_record_mapping.csv"
    (tmp_path / mapping.name).write_bytes(mapping.read_bytes())
    return load_inputs()
