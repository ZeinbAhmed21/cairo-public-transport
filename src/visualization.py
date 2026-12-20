"""Six reproducible pandas/Matplotlib figures for Project 5."""
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from .cairo_conventions import CONFIG
from .transformation import INPUT, SETTINGS, csv

# SOFT AURORA — Academic Edition palette (brief section 11).
COLORS = {
    "Line 1": "#D982AE", "Line 2": "#69A9DC", "Line 3": "#419F91",
    "monorail:name:minimetro": "#C59A4A", "monorail:name:خط مونوريل شرق النيل": "#9674CF",
}
INK, MUTED, BLUE, TEAL = "#292238", "#625873", "#69A9DC", "#419F91"
FIG_BG, AX_BG, GRID, SPINE = "#FCFAFF", "#FFFFFF", "#E8E0F0", "#E8E0F0"
FIGURES = {
    "01_stations_per_line": "Stations per eligible line",
    "02_geographic_scatter": "Geographic distribution by line",
    "03_match_distance": "Distance between accepted name matches",
    "04_missingness": "Missing values before and after cleaning",
    "05_numeric_distribution": "OSM latitude before and after cleaning",
    "06_merge_coverage": "Wikipedia–OSM merge coverage",
}


def canvas(name, kicker, shape=(10, 5.7)):
    fig, ax = plt.subplots(figsize=shape)
    fig.patch.set_facecolor(FIG_BG)
    ax.set_facecolor(AX_BG)
    ax.spines[["top", "right", "left"]].set_visible(False)
    ax.spines["bottom"].set_color(SPINE)
    ax.tick_params(colors=INK, length=0, pad=6)
    ax.grid(axis="x", color=GRID, alpha=.9)
    ax.set_axisbelow(True)
    ax.set_title(FIGURES[name], loc="left", color=INK, fontsize=20, weight="bold", pad=31)
    ax.text(0,1.015,kicker,transform=ax.transAxes,color=MUTED,fontsize=10)
    return fig, ax


def save(fig, folder, stem, footnote):
    fig.text(.07,.024,footnote,color=MUTED,fontsize=9,wrap=True)
    fig.tight_layout(rect=(.025,.07,.98,.95))
    for suffix in ("png","svg"):
        metadata = {"Date": None} if suffix == "svg" else {"Software": "Matplotlib"}
        fig.savefig(folder / f"{stem}.{suffix}", dpi=SETTINGS["figure_dpi"], metadata=metadata)
    plt.close(fig)


def figures(tables, folder, notes_path, source=INPUT):
    folder.mkdir(parents=True, exist_ok=True)
    plt.rcParams.update({"font.family":"DejaVu Sans","svg.hashsalt":"cairo-transit","axes.labelcolor":INK,
                         "axes.labelsize":10,"legend.fontsize":9,"legend.frameon":False})
    findings=[]
    by_line=tables["analytical_tables/station_counts_by_line.csv"].sort_values("station_count")
    a=tables["station_line_analytics.csv"]
    line_index=by_line.set_index("line_name")
    fig,ax=canvas("01_stations_per_line", f"{len(by_line)} eligible lines · {len(a)} station–line links")
    line_index.station_count.plot.barh(ax=ax,color=[COLORS.get(x,BLUE) for x in line_index.line_id],width=.61)
    ax.bar_label(ax.containers[0],padding=5,color=INK,weight="bold")
    ax.margins(x=.17);ax.set_xlabel("Distinct station entities");ax.set_ylabel("")
    save(fig,folder,"01_stations_per_line","Core three-source publication. CTA bus evidence is delivered in the GTFS supplement.")
    max_count = by_line.station_count.max()
    leaders = " and ".join(by_line.loc[by_line.station_count.eq(max_count), "line_name"].sort_values())
    findings.append((1,f"station_counts_by_line.csv; distinct station IDs per line across {len(by_line)} eligible lines",
                     f"Largest eligible count: {max_count} ({leaders}). The {len(a)} links cover "
                     f"{a.station_id.nunique()} distinct entities. CTA memberships are documented in the GTFS supplement."))

    fig,ax=canvas("02_geographic_scatter", f"{a.station_id.nunique()} linked entities · observed station points only", (10,6.3))
    for line,group in a.groupby("line_id",sort=True):
        group.plot.scatter(x="longitude",y="latitude",ax=ax,s=27,alpha=.83,c=COLORS.get(line,BLUE),
                           label=group.line_name.iloc[0])
    inter=a.loc[a.interchange_flag].drop_duplicates("station_id")
    if not inter.empty:
        ax.scatter(inter.longitude,inter.latitude,s=104,facecolors="none",edgecolors=INK,linewidths=1.15,label="Interchange")
    ax.legend(loc="lower left",bbox_to_anchor=(1.005,.04))
    ax.set_xlabel("Longitude (°E)");ax.set_ylabel("Latitude (°N)")
    ax.set_aspect(1/np.cos(np.deg2rad(a.latitude.median())))
    save(fig,folder,"02_geographic_scatter","Points are WGS84 station coordinates. No route geometry is inferred.")
    findings.append((2,f"station_line_analytics.csv; {a.station_id.nunique()} eligible linked entities across {len(a)} bridge keys",
                     f"The linked sample spans {a.latitude.min():.3f}–{a.latitude.max():.3f}°N. "
                     f"{len(inter)} unique interchange locations are highlighted."))

    d=csv(source/"accepted_match_distances.csv",numeric=("distance_m",)).distance_m
    threshold=min(300,CONFIG["matching"]["max_distance_m"])
    fig,ax=canvas("03_match_distance",f"{len(d)} accepted source pairs · full audit population")
    d.plot.hist(ax=ax,bins=np.linspace(0,threshold,31),color=BLUE,edgecolor="white",label="Accepted pairs")
    ax.axvline(threshold,color="#B4527A",linestyle="--",linewidth=2,label=f"Acceptance boundary: {threshold:g} m")
    ax.axvline(d.median(),color=TEAL,linewidth=2,label=f"Median: {d.median():.1f} m")
    ax.set_xlim(0,threshold*1.042);ax.legend(loc="upper right")
    ax.set_xlabel("Distance between observed anchors (m)");ax.set_ylabel("Accepted pairs")
    save(fig,folder,"03_match_distance",f"Observed maximum {d.max():.1f} m. Pairs at the boundary are excluded.")
    findings.append((3,f"accepted_match_distances.csv; {len(d)} accepted audit pairs",
                     f"The median is {d.median():.1f} m and the observed maximum is {d.max():.1f} m. The dashed {threshold:g} m line is the rule boundary."))

    m=csv(source/"missing_before_after.csv")
    comparison = ["pct_missing_before", "pct_missing_after"]
    m[comparison] = m[comparison].apply(pd.to_numeric)
    m = m.dropna(subset=comparison).copy()
    m["label"] = m.source + " · " + m.column
    fig,ax=canvas("04_missingness",f"All {len(m)} comparable source fields · one denominator per source",
                  (10, 2.8 + .32 * len(m)))
    m.sort_values(["source","column"],ascending=False).set_index("label")[comparison].rename(
        columns={"pct_missing_before":"Before","pct_missing_after":"After"}).plot.barh(ax=ax,color=["#C9BEDD",TEAL],width=.76)
    for container in ax.containers:
        ax.bar_label(container,labels=[f"{v:.1f}%" for v in container.datavalues],padding=3,fontsize=8,color=INK)
    ax.set_xlim(0,118);ax.set_xlabel("Missing source records (%)");ax.set_ylabel("")
    ax.tick_params(axis="y",labelsize=9);ax.legend(loc="lower right")
    denom=", ".join(f"{r.source}: {r.rows_before}" for r in m.drop_duplicates("source").itertuples())
    save(fig,folder,"04_missingness",f"Denominators · {denom}. Derived fields with no raw counterpart are listed in the source profile.")
    lead=m.loc[m.pct_missing_after.idxmax()]
    changed=int((m.pct_missing_before!=m.pct_missing_after).sum())
    findings.append((4,f"missing_before_after.csv; paired records, {denom}",
                     f"{lead.source} {lead.column} has {lead.pct_missing_after:g}% missing after cleaning. "
                     f"{changed} of the {len(m)} plotted source/field percentages change; integrated name recovery is measured separately."))

    n=csv(source/"osm_numeric_before_after.csv",numeric=("before_latitude_deg","after_latitude_deg"))
    fig,ax=canvas("05_numeric_distribution", f"{len(n):,} paired OSM features · same bins and population")
    raw,clean=n.before_latitude_deg,n.after_latitude_deg
    bins=np.linspace(min(raw.min(),clean.min()),max(raw.max(),clean.max()),37)
    raw.plot.hist(ax=ax,bins=bins,histtype="step",color="#9C8CC0",linewidth=2,label="Source point")
    clean.plot.hist(ax=ax,bins=bins,color=TEAL,alpha=.45,edgecolor="white",label="Canonical source anchor")
    ax.set_xlabel("Latitude (°N)");ax.set_ylabel("OSM source features");ax.legend()
    save(fig,folder,"05_numeric_distribution","After values use an observed entity anchor, repeated per source feature. This is not movement.")
    findings.append((5,f"osm_numeric_before_after.csv; {len(n):,} identical OSM feature IDs before and after",
                     f"{int(raw.ne(clean).sum())} feature latitudes differ from their selected entity anchor. "
                     f"The source and anchor medians are {raw.median():.4f} and {clean.median():.4f}°N."))

    merge=csv(source/"merge_counts.csv",numeric=("both","left_only","right_only","outer_rows"))
    r=merge.loc[merge.left_source.eq("Wikipedia") & merge.right_source.eq("OSM")].iloc[0]
    fig,ax=canvas("06_merge_coverage",f"{int(r.outer_rows):,} unique entities in the pairwise outer merge")
    values=pd.Series([r.both,r.left_only,r.right_only],index=["Both sources","Wikipedia only","OSM only"])
    values.plot.bar(ax=ax,rot=0,color=[TEAL,"#9674CF",BLUE],width=.58)
    ax.bar_label(ax.containers[0],padding=4,color=INK,weight="bold");ax.margins(y=.15)
    ax.grid(axis="y",color=GRID);ax.set_ylabel("Integrated entities");ax.set_xlabel("")
    save(fig,folder,"06_merge_coverage","The OSM side covers several modes and source-feature types; Wikipedia covers three metro lines.")
    findings.append((6,f"merge_counts.csv; {int(r.outer_rows):,} entities in the Wikipedia–OSM outer merge",
                     f"{int(r.both)} entities are supported by both, {int(r.left_only)} only by Wikipedia and {int(r.right_only):,} only by OSM. "
                     "The source-only counts include differently scoped data."))

    body=["# Visualization findings",""]
    for number, population, result in findings:
        stem=list(FIGURES)[number-1]
        body.extend([f"## {number}. {FIGURES[stem]}","",f"[PNG](figures/{stem}.png) · [SVG](figures/{stem}.svg)",
                     "",f"Population and input: {population}.", "",result,""])
    notes_path.write_text("\n".join(body),encoding="utf-8")
