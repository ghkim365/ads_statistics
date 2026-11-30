# -*- coding: utf-8 -*-
"""
views/channel_path.py — 채널 경로 분석 (시안: renewal/08th_채널 경로 분석)

- 구매 경로(여러 매체 접점·소요 시간·TOP5 경로)는 카페24 애널리틱스 경로 데이터가 있어야 해서 '데이터 연결 필요'.
- 광고 클릭 TOP3·매체 상세는 구글 시트 광고 데이터(캠페인 단위)로 그린다.
- 기존 'AI 유입 & UTM' 탭의 카페24 매출 덮어쓰기(고정 벤치마크·고정 비율)는 옮기지 않았다.
"""

import pandas as pd
import streamlit as st

from core import cafe24
from core.data import campaign_summary
from ui import charts, nav
from ui.components import apply_filters, card, empty_state, filter_bar, page_title, summary_table

NUM = st.column_config.NumberColumn


def render():
    data = nav.data()
    f = filter_bar(data, export_name="channel_path")
    cur_df, _, _ = apply_filters(data, f)
    page_title("채널 경로 분석", "광고 클릭은 구글 시트 실데이터 · 구매 경로는 카페24 연결 후 표시")

    ok = cafe24.notice("구매 경로 분석(인사이트 요약·TOP5 구매 경로·단계별 매출 비중)")
    with card("cp_insight", "인사이트 요약 · 매출 높은 TOP5 구매 경로", "평균 접점 매체 수, 구매까지 소요 시간, 여러 매체를 거친 구매 비중"):
        empty_state("데이터 연결 필요" if not ok else "화면 구현 예정",
                    "고객별 유입 경로(첫 방문 → … → 구매)가 있어야 계산할 수 있습니다. 광고 매체 데이터만으로는 만들지 않습니다.")

    if cur_df.empty:
        empty_state("선택한 조건의 광고 데이터가 없습니다", "기간·매체·캠페인 필터를 바꿔 보세요.")
        return
    g = campaign_summary(cur_df)

    c1, c2 = st.columns(2)
    with c1, card("cp_clicks", "광고 클릭이 많은 주요 매체 TOP3", f"{f.period_txt} · 캠페인 단위"):
        top = g[g["클릭수"] > 0].nlargest(3, "클릭수")
        if top.empty:
            empty_state("클릭이 없습니다", "")
        else:
            charts.show(charts.hbar_chart(top["표시"], top["클릭수"], fmt=lambda v: f"{v:,.0f}회"), key="cp_hbar")
            summary_table(pd.DataFrame({"캠페인": top["표시"], "클릭": top["클릭수"].map(lambda v: f"{v:,.0f}회"),
                                        "CTR": top["CTR"].map(lambda v: f"{v:.2f}%"),
                                        "CPC": top["CPC"].map(lambda v: f"{v:,.0f}원")}))
    with c2, card("cp_share", "매체별 클릭 비중", "전체 광고 클릭 중 캠페인별 비중"):
        sh = g[g["클릭수"] > 0].sort_values("클릭수", ascending=False)
        labels, values = sh["표시"].head(5).tolist(), sh["클릭수"].head(5).tolist()
        if len(sh) > 5:
            labels.append("기타")
            values.append(sh["클릭수"].iloc[5:].sum())
        charts.show(charts.donut_chart(labels, values, unit="회", height=300), key="cp_donut")

    with card("cp_detail", "매체 상세 분석", "캠페인별 광고 성과 · 각 매체가 자체 보고한 전환 기준"):
        view = g.sort_values("광고비(원)", ascending=False)[
            ["표시", "광고비(원)", "노출수", "클릭수", "CTR", "CPC", "전환수", "CVR", "전환매출액", "ROAS"]]
        st.dataframe(view, hide_index=True, width="stretch", column_config={
            "표시": "캠페인", "광고비(원)": NUM(format="localized"), "노출수": NUM(format="localized"),
            "클릭수": NUM(format="localized"), "CTR": NUM("CTR(%)", format="%.2f"), "CPC": NUM("CPC(원)", format="localized"),
            "전환수": NUM(format="localized"), "CVR": NUM("CVR(%)", format="%.2f"),
            "전환매출액": NUM("전환 매출(원)", format="localized"), "ROAS": NUM("ROAS(%)", format="%.0f")})
        st.markdown('<div class="am-foot">네이버 전환수는 공통 보정값(원 전환수 × 0.0823)입니다. 매체마다 전환을 세는 기준이 달라 '
                    '합계가 실제 주문 수와 다를 수 있습니다.</div>', unsafe_allow_html=True)
