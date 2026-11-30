# -*- coding: utf-8 -*-
"""
views/home.py — 대시보드 홈 (시안: renewal/03rd_대시보드 홈)
실데이터: 구글 시트 3종 + analysis/ 최신 분석 CSV. 데이터가 없는 항목은 빈 상태로 둔다.
"""

import streamlit as st

from core.data import load_action_items, summarize
from ui import charts, nav
from ui.components import (apply_filters, card, delta_pill, empty_state, esc, filter_bar, kpi_row,
                           page_title, rank_list)

MEDIA_COLORS = {"네이버 광고": "#4BA3F2", "구글 광고": "#8C7AE6"}
MEDIA_INITIAL = {"네이버 광고": "N", "구글 광고": "G"}


def render():
    data = nav.data()
    f = filter_bar(data, export_df=None)
    cur_df, prev_df, kw = apply_filters(data, f)
    page_title("대시보드", f"데이터 범위 {data.data_min:%Y/%m/%d} - {data.data_max:%Y/%m/%d}")

    if cur_df.empty:
        empty_state("선택한 조건의 광고 데이터가 없습니다", "기간·매체·캠페인 필터를 바꿔 보세요.")
        return

    cur = summarize(cur_df)
    prev = summarize(prev_df) if f.has_prev else None
    p = (lambda k: prev[k]) if prev else (lambda k: None)

    # ── 1. 광고 성과 요약 ──
    with card("perf", "광고 성과 요약", f.cmp_txt, more=("매출 분석", nav.page("sales"))):
        kpi_row([
            dict(label="총 광고비", value=f"{cur['광고비(원)']:,.0f}", unit="원",
                 pill=delta_pill(cur["광고비(원)"], p("광고비(원)"), good_when_up=None), sub=f"CPC {cur['CPC']:,.0f}원"),
            dict(label="전환 매출", value=f"{cur['전환매출액']:,.0f}", unit="원",
                 pill=delta_pill(cur["전환매출액"], p("전환매출액"))),
            dict(label="ROAS", value=f"{cur['ROAS']:,.1f}", unit="%",
                 pill=delta_pill(cur["ROAS"], p("ROAS"), point=True)),
            dict(label="전환수", value=f"{cur['전환수']:,.0f}", unit="건",
                 pill=delta_pill(cur["전환수"], p("전환수")), sub=f"전환율 {cur['CVR']:.2f}%"),
        ])
        daily = (cur_df.groupby("날짜", as_index=False)[["전환매출액", "전환수", "광고비(원)"]].sum()
                 .sort_values("날짜").tail(7))
        fig = charts.combo_chart(daily["날짜"], daily["전환매출액"], [("전환수", daily["전환수"], charts.LINE)],
                                 bar_name="전환 매출", bar_unit="원", line_unit="건",
                                 note="설정한 기간 중 최근 7일" if f.days > 7 else "")
        charts.show(fig, key="home_combo")

    # ── 2. 매체 요약 / 키워드 요약 ──
    c1, c2 = st.columns(2)
    with c1, card("media", "매체 요약", f.period_txt, more=("UTM 분석", nav.page("utm"))):
        by = cur_df.groupby("매체", as_index=False)[["광고비(원)", "전환매출액", "전환수"]].sum()
        by = by[by["광고비(원)"] > 0].sort_values("광고비(원)", ascending=False)
        if by.empty:
            empty_state("광고비가 쓰인 매체가 없습니다", "")
        else:
            by["ROAS"] = by["전환매출액"] / by["광고비(원)"] * 100
            d1, d2 = st.columns([1.3, 1])
            with d1:
                charts.show(charts.donut_chart(by["매체"].tolist(), by["광고비(원)"].tolist(),
                                               [MEDIA_COLORS.get(m, "#9AA3B2") for m in by["매체"]]),
                            key="home_donut")
                st.markdown('<div class="am-foot" style="text-align:center">매체별 광고비 비중</div>',
                            unsafe_allow_html=True)
            with d2:
                top_cost = by.iloc[0]
                top_rev = by.loc[by["전환매출액"].idxmax()]
                top_roas = by.loc[by["ROAS"].idxmax()]
                kpi_row([dict(label="광고비 가장 많은 매체", value=esc(top_cost["매체"]), unit="",
                              pill=f'<span class="am-pill good">광고비 {top_cost["광고비(원)"]:,.0f}원</span>')])
                kpi_row([dict(label="전환 매출 가장 높은 매체", value=esc(top_rev["매체"]), unit="",
                              pill=f'<span class="am-pill good">매출 {top_rev["전환매출액"]:,.0f}원</span>')])
                kpi_row([dict(label="ROAS 가장 높은 매체", value=esc(top_roas["매체"]), unit="",
                              pill=f'<span class="am-pill good">ROAS {top_roas["ROAS"]:,.0f}%</span>')])

    with c2, card("kw", "키워드 요약", f.period_txt + " · 네이버 파워링크",
                  more=("키워드 트렌드", nav.page("keyword_trend"))):
        if kw is None or kw.empty:
            empty_state("키워드 데이터 없음", "키워드는 네이버만 수집합니다. 매체가 '구글 광고'면 표시되지 않습니다.")
        else:
            g = kw.groupby("키워드", as_index=False)[["클릭수", "광고비(원)"]].sum()
            top_clk = g[g["클릭수"] > 0].nlargest(3, "클릭수")
            top_cost = g[g["광고비(원)"] > 0].nlargest(3, "광고비(원)")
            rank_list("클릭 많은 키워드 TOP3", list(zip(top_clk["키워드"], top_clk["클릭수"])), lambda v: f"{v:,.0f}회")
            rank_list("광고비 많은 키워드 TOP3", list(zip(top_cost["키워드"], top_cost["광고비(원)"])),
                      lambda v: f"{v:,.0f}원")

    # ── 3. 광고 퍼널 요약 ──
    with card("funnel", "광고 퍼널 요약", f.cmp_txt, more=("구매 퍼널 분석", nav.page("funnel"))):
        steps = [("노출", cur["노출수"]), ("클릭", cur["클릭수"]), ("전환", cur["전환수"])]
        g1, g2 = st.columns([1.6, 1])
        with g1:
            charts.show(charts.funnel_chart(steps), key="home_funnel")
            st.markdown('<div class="am-legend"><span><i style="background:#8EC3F7"></i>노출 대비 도달률</span></div>',
                        unsafe_allow_html=True)
        with g2:
            kpi_row([dict(label="클릭률 (CTR)", value=f"{cur['CTR']:.2f}", unit="%",
                          pill=delta_pill(cur["CTR"], p("CTR"), point=True)),
                     dict(label="전환율 (CVR)", value=f"{cur['CVR']:.2f}", unit="%",
                          pill=delta_pill(cur["CVR"], p("CVR"), point=True))])
            rates = [cur["CTR"], cur["CVR"]]
            worst = rates.index(min(rates))
            names = ["노출 → 클릭", "클릭 → 전환"]
            kpi_row([dict(label="최대 이탈 구간", value=names[worst], unit="",
                          pill=f'<span class="am-pill bad">이탈률 {100 - rates[worst]:.1f}%</span>')])
            st.markdown('<div class="am-foot">네이버 전환수는 공통 보정값(원 전환수 × 0.0823)입니다.</div>',
                        unsafe_allow_html=True)

    # ── 4. 매출 높은 매체 TOP3 ──
    with card("top", "매출 높은 매체 TOP3", f.cmp_txt, more=("세부 캠페인 장부", nav.page("custom"))):
        by = cur_df.groupby("매체", as_index=False)[["전환수", "전환매출액", "광고비(원)"]].sum()
        total_rev = by["전환매출액"].sum()
        by = by[by["전환매출액"] > 0].nlargest(3, "전환매출액")
        if by.empty:
            empty_state("이 기간에 전환 매출이 난 매체가 없습니다", "")
        else:
            rows = []
            for i, (_, r) in enumerate(by.iterrows(), 1):
                roas = r["전환매출액"] / r["광고비(원)"] * 100 if r["광고비(원)"] else 0
                color = MEDIA_COLORS.get(r["매체"], "#9AA3B2")
                rows.append(
                    f'<div class="am-row"><span class="n">{i}</span><span class="name">'
                    f'<span class="am-chip" style="background:{color}">{MEDIA_INITIAL.get(r["매체"], "·")}</span>'
                    f'{esc(r["매체"])}</span>'
                    f'<span class="metric">전환 수 <span>/ {r["전환수"]:,.0f}건</span></span>'
                    f'<span class="metric">전환 매출 <span>/ {r["전환매출액"]:,.0f}원</span></span>'
                    f'<span class="metric">ROAS <span>/ {roas:,.0f}%</span></span>'
                    f'<span class="metric">전체 매출 대비 비중 <span>/ {r["전환매출액"] / total_rev * 100:.1f}%</span></span>'
                    f'</div>')
            st.markdown('<div class="am-rows">' + "".join(rows) + '</div>', unsafe_allow_html=True)

    # ── 5. 오늘 처리할 작업 ──
    items = load_action_items()
    asof = next((i["asof"] for i in items if i.get("asof")), "")
    with card("todo", "오늘 처리할 작업", f"{asof} 분석 기준" if asof else "analysis/ 분석 파일 기준",
              more=("비효율 키워드 제어", nav.page("waste"))):
        if not items:
            empty_state("분석 파일 없음", "analysis/ 폴더에 품절 키워드·입찰가 제안·상품 페이지 점검 CSV가 없습니다.")
        else:
            rows = "".join(
                f'<div class="am-row"><span class="n">{i}</span>'
                f'<span class="name">{esc(t["title"])} <small>· {esc(t["desc"])}</small></span>'
                f'<span class="metric">대상 <span>/ {t["count"]:,}건</span></span>'
                f'<span class="go">{esc(t["where"])} ›</span></div>'
                for i, t in enumerate(items, 1))
            st.markdown(f'<div class="am-rows">{rows}</div>', unsafe_allow_html=True)
        st.markdown('<div class="am-foot">파워링크 순위 이탈 키워드는 입찰 모니터링 결과 파일이 연결되면 추가합니다.</div>',
                    unsafe_allow_html=True)
