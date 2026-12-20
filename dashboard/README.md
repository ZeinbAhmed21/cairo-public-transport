# Cairo Transit - Mobility Intelligence Studio

**Dashboard and final analytics:** Zeinab.

From the project root, install the requirements and launch the dashboard. It reads the packaged CSVs. Run the pipeline if you need to rebuild those files.

    python -m pip install -r requirements.txt
    python -m streamlit run dashboard/app.py

Design system: **Warm paper** (light print palette - cream ground, white cards, serif headings, dark terracotta/blue/green line colours). Every colour comes from the `TOKENS` dict in `app.py` and the Streamlit theme in `.streamlit/config.toml`, so the app, the tables and the report figures share one look.

Open the local address Streamlit prints. The dashboard uses Plotly WGS84 coordinates with zoom, pan, hover and selection filters. It uses no map tile provider or API key.

| Page | What to try |
| --- | --- |
| Overview | Compare eligible publication KPIs with the wider audit inventory. |
| Network map | Filter by mode, line, source, bilingual name, interchange, lifecycle or known membership. Toggle colors by line or mode. |
| Network analytics | Inspect line counts, opening dates, coverage and interchanges. |
| Cleaning & matching | Compare missingness, match distances, similarity and unresolved candidates. |
| Provenance | Find a station and trace field values, IDs and line memberships. |
| Validation | Inspect checks, warnings, frozen hashes and run status. |
| Figures | Read the six generated figures next to their findings, and download any of them. |
| Data explorer | Browse the final datasets with filters and CSV download, including the TfC GTFS routes and memberships linked to existing Bus stops. |

Every page can also be opened directly with `?page=`, for example `http://localhost:8501/?page=Figures`. Screenshots of all eight pages, plus two mobile views, are in `dashboard/screenshots/` and were captured from the current build.

[Actual screenshots](screenshots) · [Verification summary](../reports/final_verification_summary.md)
