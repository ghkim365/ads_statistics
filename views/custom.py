# -*- coding: utf-8 -*-
"""
views/custom.py — 맞춤 분석 (시안: renewal/07th_맞춤 분석) + 기존 '📋 세부 캠페인 장부' 탭 대체

분석 기준(날짜·주·월·요일·매체·캠페인·키워드)과 지표를 골라 조회 기간과 비교 기간(이전 같은 일수)을 나란히 본다.
기본값(캠페인 × 노출·클릭·광고비·CTR·CPC)이 기존 세부 캠페인 장부와 같은 표다.
"""

import pandas as pd
import streamlit as st

from ui import charts, nav
from ui.components import (apply_filters, card, delta_pill, empty_state, filter_bar, info_banner, kpi_row,
                           page_title)

DIMS = ["캠페인", "매체", "날짜", "주", "월", "요일", "키워드"]
BASE = ["노출수", "클릭수", "광고비(원)", "전환수", "전환매출액"]
RATIO = {"CTR(%)": ("클릭수", "노출수", 100), "CPC(원)": ("광고비(원)", "클릭수", 1),
         "CVR(%)": ("전환수", "클릭수", 100), "ROAS(%)": ("전환매출액", "광고비(원)", 100)}
KW_OK = {"노출수", "클릭수", "광고비(원)", "CTR(%)", "CPC(원)"}
WEEKDAYS = "월화수목금토일"


def _key(df, dim):
    if dim == "캠페인":
        return df["캠페인명"] + df["매체"].map({"네이버 광고": " (네이버)", "구글 광고": " (구글)"}).fillna("") \
            if "매체" in df else df["캠페인명"]
    if dim == "매체":
        return df["매체"]
    if dim == "날짜":
        return df["날짜"].dt.strftime("%Y-%m-%d")
    if dim == "주":
        return (df["날짜"] - pd.to_timedelta(df["날짜"].dt.weekday, unit="D")).dt.strftime("%Y-%m-%d 주")
    if dim == "월":
        return df["날짜"].dt.strftime("%Y-%m")
    if dim == "요일":
        return df["날짜"].dt.weekday.map(lambda i: f"{i}_{WEEKDAYS[i]}")
    return df["키워드"]


def _agg(df, dim, metrics):
    if df.empty:
        return pd.DataFrame(columns=metrics)
    cols = [c for c in BASE if c in df]
    g = df.assign(_k=_key(df, dim)).groupby("_k")[cols].sum()
    for m, (a, b, mul) in RATIO.items():
        if a in g and b in g:
            g[m] = (g[a] / g[b] * mul).where(g[b] > 0, 0)
    return g[[m for m in metrics if m in g]]


def render():
    data = nav.data()
    f = filter_bar(data, export_name="custom")
    cur, prev, kw = apply_filters(data, f)
    page_title("맞춤 분석", "원하는 기준과 지표로 표를 만들고 이전 기간과 비교")

    with card("cu_new", "새 분석", "분석 기준과 지표를 고르세요 · 기본값은 기존 '세부 캠페인 장부'와 같습니다"):
        c1, c2, c3 = st.columns([1.2, 3.2, 1.2])
        dim = c1.selectbox("분석 기준", DIMS, key="cu_dim")
        opts = BASE + list(RATIO)
        if dim == "키워드":
            opts = [m for m in opts if m in KW_OK]
        default = [m for m in ["노출수", "클릭수", "광고비(원)", "CTR(%)", "CPC(원)"] if m in opts]
        metrics = c2.multiselect("지표", opts, default=default, key=f"cu_metrics_{dim == '키워드'}")
        compare = c3.toggle("이전 기간과 비교", value=True, key="cu_cmp", disabled=not f.has_prev)
        if dim == "키워드":
            info_banner("키워드는 네이버 파워링크만 수집하며 전환 데이터가 없어 노출·클릭·광고비 지표만 고를 수 있습니다.")
    if not metrics:
        empty_state("지표를 하나 이상 고르세요", "")
        return

    if dim == "키워드":
        if kw is None or kw.empty:
            empty_state("키워드 데이터 없음", "매체가 '구글 광고'면 키워드가 없습니다.")
            return
        src_c = kw
        src_p = data.keyword[(data.keyword["날짜"] >= pd.Timestamp(f.prev_start)) & (data.keyword["날짜"] <= pd.Timestamp(f.prev_end))]
        if f.campaigns:
            src_p = src_p[src_p["캠페인명"].isin(f.campaigns)]
    else:
        src_c, src_p = cur, prev
    a = _agg(src_c, dim, metrics)
    if a.empty:
        empty_state("선택한 조건의 데이터가 없습니다", "")
        return
    sort_m = metrics[0]
    a = a.sort_index() if dim in ("날짜", "주", "월", "요일") else a.sort_values(sort_m, ascending=False)
    use_cmp = compare and f.has_prev and dim not in ("날짜", "주", "월")

    # ── 합계 ──
    tot_c = _agg(src_c.assign(매체="전체"), "매체", metrics).iloc[0]
    tot_p = _agg(src_p.assign(매체="전체"), "매체", metrics).iloc[0] if use_cmp and len(src_p) else None
    kpi_row([dict(label=m, value=f"{tot_c[m]:,.2f}" if "%" in m else f"{tot_c[m]:,.0f}", unit="",
                  pill=delta_pill(tot_c[m], None if tot_p is None else tot_p[m], point="%" in m) if tot_p is not None else "")
             for m in metrics[:6]], white=True)
    st.write("")

    label = a.index.str.replace(r"^\d_", "", regex=True) if dim == "요일" else a.index
    with card("cu_chart", f"{dim}별 {sort_m}", f"{f.period_txt}" + (f" · 비교 {f.prev_start:%m/%d}~{f.prev_end:%m/%d}" if use_cmp else "")):
        top = a.head(15)
        tl = label[:15]
        if dim in ("날짜", "주", "월", "요일"):
            fig = charts.group_bar(tl, [(sort_m, top[sort_m], charts.BAR)])
        else:
            if use_cmp:
                p = _agg(src_p, dim, metrics).reindex(top.index).fillna(0)
                fig = charts.group_bar(tl, [("조회 기간", top[sort_m], charts.BAR), ("비교 기간", p[sort_m], charts.BAR_SOFT)])
            else:
                fig = charts.hbar_chart(tl, top[sort_m], fmt=lambda v: f"{v:,.2f}" if "%" in sort_m else f"{v:,.0f}")
        charts.show(fig, key="cu_fig")

    with card("cu_table", f"{dim}별 표", "열 제목을 눌러 정렬 · CSV로 내려받기"):
        t = a.copy()
        t.index = label
        if use_cmp:
            p = _agg(src_p, dim, metrics)
            if dim == "요일":
                p.index = p.index.str.replace(r"^\d_", "", regex=True)
            p = p.reindex(t.index).fillna(0)
            for m in metrics:
                t[f"{m} 비교"] = p[m]
                t[f"{m} 증감"] = t[m] - p[m]
            t = t[[c for m in metrics for c in (m, f"{m} 비교", f"{m} 증감")]]
        t = t.reset_index().rename(columns={"_k": dim, "index": dim})
        cfg = {c: st.column_config.NumberColumn(format="%.2f" if "%" in c else "localized") for c in t.columns if c != dim}
        st.dataframe(t, hide_index=True, width="stretch", height=min(560, 38 * (len(t) + 1) + 4), column_config=cfg)
        st.download_button("이 표 CSV 내려받기", t.to_csv(index=False).encode("utf-8-sig"),
                           file_name=f"custom_{dim}_{f.start:%Y%m%d}_{f.end:%Y%m%d}.csv", mime="text/csv", key="cu_csv")
        if compare and dim in ("날짜", "주", "월"):
            st.markdown('<div class="am-foot">날짜·주·월 기준은 이전 기간과 항목이 겹치지 않아 비교 열을 만들지 않습니다.</div>',
                        unsafe_allow_html=True)
