"""Shared chart, table and header rendering."""
import pandas as pd
import plotly.express as px
import streamlit as st
from dashboard.theme import SERIES, TOKENS
from html import escape


def chart(fig, *, height=340, key=None):
    fig.update_layout(template=TOKENS["template"],height=height,paper_bgcolor=TOKENS["surface"],plot_bgcolor=TOKENS["surface"],
                      colorway=SERIES,
                      font={"color":TOKENS["text"],"family":"Segoe UI, Arial, sans-serif","size":12},
                      margin={"l":16,"r":22,"t":36,"b":19},
                      legend={"orientation":"h","y":1.02,"yanchor":"bottom","itemsizing":"constant",
                              "font":{"color":TOKENS["text"],"size":12}},
                      hoverlabel={"bgcolor":TOKENS["elevated"],"font":{"color":TOKENS["text"]}})
    for axis in (fig.update_xaxes, fig.update_yaxes):
        axis(gridcolor=TOKENS["border"],zerolinecolor=TOKENS["border"],linecolor=TOKENS["border"],
             showline=True,mirror=False,tickfont={"color":TOKENS["muted"],"size":11},
             title_font={"color":TOKENS["muted"],"size":12})
    st.plotly_chart(fig,width="stretch",key=key,config={"displaylogo":False,"scrollZoom":True,"displayModeBar":False})


def section(title):
    st.subheader(title,anchor=False)


def grid(frame,key,height=320,empty="No records match these filters."):
    if frame.empty:
        st.info(empty)
    else:
        st.dataframe(frame,hide_index=True,width="stretch",height=height)
    st.download_button("Download CSV",frame.to_csv(index=False).encode("utf-8-sig"),f"{key}.csv","text/csv",key=f"dl-{key}")


AXIS_LABELS={"station_count":"Stations","transport_mode":"Mode","line_name":"Line","stations":"Stations",
             "pairs":"Pairs","relationships":"Relationships","entities":"Entities","year":"Year","decade":"Decade",
             "precision":"Precision","mode":"Mode","line":"Line","value":"Sources","sources":"Sources"}


def bar(frame,x,y,*,colors=None,by=None,horizontal=False,key=None,legend=True):
    if frame.empty:
        st.info("No data to chart for this selection.")
        return
    fig=px.bar(frame,x=x,y=y,color=by,color_discrete_map=colors or {},orientation="h" if horizontal else "v",
               text=x if horizontal else y,
               labels={k:v for k,v in AXIS_LABELS.items() if k in frame.columns})
    fig.update_traces(textposition="outside",cliponaxis=False,textfont={"size":11})
    values=pd.to_numeric(frame[x if horizontal else y],errors="coerce").fillna(0)
    top=float(values.max()) if len(values) else 0.0
    headroom=top*1.18 if top>0 else 1.0
    if horizontal:
        fig.update_xaxes(rangemode="tozero",range=[0,headroom])
    else:
        fig.update_yaxes(rangemode="tozero",range=[0,headroom])
    if not legend:
        fig.update_layout(showlegend=False)
    if by:
        fig.update_layout(legend_title_text="")
    chart(fig,key=key)


ICON_NAMES = {"train", "lines", "link", "bus", "check", "rows", "swap", "shield", "warn", "dot"}


def kpi_cards(cards):
    cells="".join(
        f'<div class="kpi-card" style="--accent:{accent}">'
        f'<div class="kpi-icon icon-{icon if icon in ICON_NAMES else "dot"}"></div>'
        f'<div class="kpi-label">{escape(label)}</div><div class="kpi-value">{escape(str(value))}</div>'
        f'<div class="kpi-note">{escape(note)}</div></div>'
        for icon,label,value,note,accent in cards)
    st.html(f'<div class="kpi-grid">{cells}</div>')


def hero(label,title,subtitle):
    st.html(f"""<div class="hero-hero"><div class="hero-glow"></div>
      <div><div class="transit-label">{escape(label)}</div>
      <div class="hero-brand">{escape(title)}</div><p class="hero-sub">{escape(subtitle)}</p></div>
      <div class="hero-hero-side"><span class="hero-chip lavender">Data Wrangling · Project 5</span>
      <span class="hero-chip mint">Frozen source release</span></div></div>""")


def brand_hero():
    theme_label = TOKENS["label"].split(" (")[0]
    st.html(f"""<div class="hero-hero"><div class="hero-glow"></div>
      <div><div class="transit-label">CAIRO TRANSIT · DATA WRANGLING PROJECT 05</div>
      <div class="hero-brand">Cairo Transit</div>
      <div class="hero-studio">Mobility Intelligence Studio</div>
      <p class="hero-tagline">Connecting Data. Mapping Cairo. Discovering Mobility.</p>
      <p class="hero-sub">Network coverage, source integration and data quality for Greater Cairo stations and lines</p></div>
      <div class="hero-hero-side"><span class="hero-chip lavender">{theme_label}</span>
      <span class="hero-chip mint">Frozen source release</span></div></div>""")
