# -*- coding: utf-8 -*-
"""
views/attribution.py — 기여 모델 분석 (시안: renewal/10th_기여 모델 분석)
+ 기존 '🔥 골든타임 히트맵 & 기여 모델' 탭 대체

기존 탭의 문제: 7x24 히트맵은 np.random으로 만든 값이었고, 기여 모델 매출(첫/마지막/선형)은 코드에 고정된 숫자였다.
여기서는
- 기여 모델 비교(첫 클릭·마지막 클릭·선형 등)는 고객별 접점 경로가 필요해 '데이터 연결 필요'로 둔다.
- 대신 '매체 자체 보고 기준' 전환 매출과, 일별 실데이터로 만든 요일별 성과(골든 데이)를 보여 준다.
  시간대(0~23시) 데이터는 수집하지 않으므로 시간대 히트맵은 만들지 않는다.
"""

import pandas as pd
import streamlit as st

from core import cafe24
from core.data import campaign_summary
from ui import charts, nav
from ui.components import apply_filters, card, empty_state, filter_bar, kpi_row, page_title, summary_table

WEEKDAYS = ["월", "화", "수", "목", "금", "토", "일"]
METRICS = {"전환 매출": ("전환매출액", "원"), "전환수": ("전환수", "건"), "클릭수": ("클릭수", "회"),
           "광고비": ("광고비(원)", "원"), "ROAS": ("ROAS", "%")}


def _weekday_table(df):
    d = df.groupby("날짜", as_index=False)[["광고비(원)", "클릭수", "전환수", "전환매출액"]].sum()
    d["요일"] = d["날짜"].dt.weekday
    d["주"] = (d["날짜"] - pd.to_timedelta(d["요일"], unit="D")).dt.strftime("%m/%d주")
    d["ROAS"] = (d["전환매출액"] / d["광고비(원)"] * 100).where(d["광고비(원)"] > 0)
    return d


def render():
    data = nav.data()
    f = filter_bar(data, export_name="attribution")
    cur_df, _, _ = apply_filters(data, f)
    page_title("기여 모델 분석", "매체 자체 보고 전환 기준 · 기여 모델 비교는 카페24 연결 후 표시")

    ok = cafe24.notice("기여 모델 비교(첫 클릭·마지막 클릭·선형)")
    with card("at_models", "기여 모델별 1위 매체 · 매체별 기여 모델 영향도", "같은 구매를 어느 매체 몫으로 볼지 모델별로 비교"):
        empty_state("데이터 연결 필요" if not ok else "화면 구현 예정",
                    "고객 한 명이 구매 전에 거친 광고 접점 순서가 있어야 모델별로 나눌 수 있습니다. 예시 숫자는 넣지 않습니다.")

    if cur_df.empty:
        empty_state("선택한 조건의 광고 데이터가 없습니다", "기간·매체·캠페인 필터를 바꿔 보세요.")
        return
    g = campaign_summary(cur_df)

    # ── 매체 자체 보고 기준 ──
    with card("at_self", "매체별 기여도 (매체 자체 보고 기준)",
              "네이버·구글이 각자 기준으로 집계한 전환 매출 · 매체마다 기여 기간·방식이 달라 단순 합산하면 중복될 수 있음"):
        rv = g[g["전환매출액"] > 0].sort_values("전환매출액", ascending=False)
        if rv.empty:
            empty_state("이 기간에 전환 매출이 없습니다", "")
        else:
            tot = rv["전환매출액"].sum()
            c1, c2 = st.columns([1.4, 1])
            with c1:
                charts.show(charts.hbar_chart(rv["표시"], rv["전환매출액"],
                                              texts=[f"{v / 10000:,.0f}만원 · {v / tot * 100:.1f}%" for v in rv["전환매출액"]]),
                            key="at_hbar")
            with c2:
                top = rv.iloc[0]
                kpi_row([dict(label="기여 매출 1위", value=top["표시"], unit="",
                              pill=f'<span class="am-pill good">{top["전환매출액"]:,.0f}원</span>',
                              sub=f"전체의 {top['전환매출액'] / tot * 100:.1f}%")])
                best = rv.loc[rv["ROAS"].idxmax()]
                kpi_row([dict(label="ROAS 1위", value=best["표시"], unit="",
                              pill=f'<span class="am-pill good">ROAS {best["ROAS"]:,.0f}%</span>')])
            summary_table(pd.DataFrame({
                "캠페인": rv["표시"].head(5), "전환 매출": rv["전환매출액"].head(5).map(lambda v: f"{v:,.0f}원"),
                "비중": (rv["전환매출액"].head(5) / tot * 100).map(lambda v: f"{v:.1f}%"),
                "전환수": rv["전환수"].head(5).map(lambda v: f"{v:,.0f}건"),
                "ROAS": rv["ROAS"].head(5).map(lambda v: f"{v:,.0f}%")}))

    # ── 요일별 성과 (골든 데이) ──
    d = _weekday_table(cur_df)
    with card("at_week", "요일별 성과 (골든 데이)", "일별 실데이터 기준 · 시간대(0~23시) 데이터는 수집하지 않아 요일 단위로 봅니다"):
        pick = st.segmented_control("지표", list(METRICS), default="전환 매출", key="at_metric") or "전환 매출"
        col, unit = METRICS[pick]
        weeks = sorted(d["주"].unique(), key=lambda w: d.loc[d["주"] == w, "날짜"].min())
        piv = d.pivot_table(index="요일", columns="주", values=col, aggfunc="sum").reindex(index=range(7), columns=weeks)
        z = [[None if pd.isna(v) else float(v) for v in row] for row in piv.values]
        h1, h2 = st.columns([1.6, 1])
        with h1:
            charts.show(charts.heatmap(z, weeks, WEEKDAYS, unit=unit, height=300), key="at_heat")
        with h2:
            if col == "ROAS":
                wk = d.groupby("요일")[["전환매출액", "광고비(원)"]].sum()
                avg = (wk["전환매출액"] / wk["광고비(원)"] * 100).reindex(range(7))
                label = "요일별 ROAS"
            else:
                avg = d.groupby("요일")[col].mean().reindex(range(7))
                label = f"요일별 일평균 {pick}"
            charts.show(charts.group_bar(WEEKDAYS, [(label, avg.fillna(0), charts.BAR)], height=300), key="at_wbar")
        if avg.notna().any():
            b, w = int(avg.idxmax()), int(avg.idxmin())
            n_days = d.groupby("요일")["날짜"].count().reindex(range(7)).fillna(0).astype(int)
            st.markdown(f'<div class="am-foot">{label}: 가장 높은 요일 <b>{WEEKDAYS[b]}요일</b> '
                        f'({avg[b]:,.0f}{unit}), 가장 낮은 요일 <b>{WEEKDAYS[w]}요일</b> ({avg[w]:,.0f}{unit}). '
                        f'요일별 표본 일수 {", ".join(f"{WEEKDAYS[i]} {n_days[i]}일" for i in range(7))}. '
                        '표본이 적으면 한두 날의 큰 주문이 결과를 좌우합니다.</div>', unsafe_allow_html=True)
