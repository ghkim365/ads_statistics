# -*- coding: utf-8 -*-
"""
views/funnel.py — 구매 퍼널 분석 (시안: renewal/12th_구매 퍼널 분석)

카페24 '구매 퍼널 분석'(Premium 전용)은 쓸 수 없어, 실제로 있는 퍼널 세 가지를 보여 준다.
  0) 쇼핑몰 퍼널: 방문 → 상품 상세 → 장바구니 → 주문서 → 주문 완료 (카페24 애널리틱스 페이지 방문, 상단 기간 필터)
  1) 광고 퍼널: 노출 → 클릭 → 전환 (구글 시트, 상단 필터 적용)
  2) 네이버 쇼핑광고 퍼널: 노출 → 클릭 → 구매완료 (쇼핑 시트, 수집 기간 합계)
"""

import pandas as pd
import streamlit as st

import shopping_efficiency_tab as shop
from core import cafe24
from core.data import by_period, campaign_summary, get_sheets_service, summarize
from ui import charts, nav
from ui.components import (apply_filters, card, delta_pill, empty_state, filter_bar, info_banner, kpi_row, page_title,
                           summary_table)

WEEKDAYS = ["월", "화", "수", "목", "금", "토", "일"]


def _funnel_tiles(steps, prev_steps=None):
    rates = [(steps[i + 1][1] / steps[i][1] * 100) if steps[i][1] else 0.0 for i in range(len(steps) - 1)]
    prates = None
    if prev_steps:
        prates = [(prev_steps[i + 1][1] / prev_steps[i][1] * 100) if prev_steps[i][1] else None
                  for i in range(len(prev_steps) - 1)]
    worst = rates.index(min(rates)) if rates else 0
    tiles = [dict(label=f"{steps[i][0]} → {steps[i + 1][0]}", value=f"{r:.2f}", unit="%",
                  pill=delta_pill(r, prates[i] if prates else None, point=True), sub=f"이탈률 {100 - r:.1f}%")
             for i, r in enumerate(rates)]
    tiles.append(dict(label="최대 이탈 구간", value=f"{steps[worst][0]} → {steps[worst + 1][0]}", unit="",
                      pill=f'<span class="am-pill bad">이탈률 {100 - rates[worst]:.1f}%</span>'))
    kpi_row(tiles)


SHOP_STEPS = [("상품 상세", "/product/detail.html"), ("장바구니", "/order/basket.html"),
              ("주문서", "/order/orderform.html"), ("주문 완료", "/order/order_result.html")]


def _shop_steps(start, end):
    """카페24 애널리틱스: 방문(visitors/view) → 각 단계 페이지를 본 방문 수(pages/view). → (steps, 오류)"""
    v, e1 = cafe24.frame("visitors/view", start, end, num=["visit_count"])
    pg, e2 = cafe24.frame("pages/view", start, end, num=["visit_count"])
    if v.empty or pg.empty:
        return None, e1 or e2
    path = pg["url"].str.split("?").str[0]
    steps = [("방문", v["visit_count"].sum())] + [(n, pg.loc[path == u, "visit_count"].sum()) for n, u in SHOP_STEPS]
    return steps, ""


def _shop_funnel(f):
    """카페24 Premium 구매 퍼널 대신, 페이지 방문 데이터로 만든 쇼핑몰 퍼널 (2026-12-01 카페24 재연결 후)"""
    steps, err = _shop_steps(f.start, f.end)
    with card("fu_shop_mall", "쇼핑몰 구매 퍼널", f"카페24 애널리틱스 · {f.cmp_txt}"):
        if not steps:
            empty_state("카페24 데이터를 불러오지 못했습니다" if err else "이 기간에 방문 데이터가 없습니다", err)
            return
        psteps = _shop_steps(f.prev_start, f.prev_end)[0] if f.has_prev else None
        _funnel_tiles(steps, psteps)
        c1, c2 = st.columns([1.3, 1])
        with c1:
            charts.show(charts.funnel_chart(steps), key="fu_mall_chart")
        with c2:
            summary_table(pd.DataFrame({"단계": [s for s, _ in steps], "방문": [f"{v:,.0f}회" for _, v in steps],
                                        "방문 대비": [f"{v / steps[0][1] * 100:.2f}%" if steps[0][1] else "-" for _, v in steps]}))
        st.markdown('<div class="am-foot">각 단계 페이지(상품 상세·장바구니·주문서·주문 완료)를 본 방문 수입니다. 카페24 Premium의 '
                    '구매 퍼널처럼 같은 방문을 끝까지 따라가는 값은 아니어서, 단계 사이의 비율은 흐름을 보는 참고값입니다.</div>',
                    unsafe_allow_html=True)


def render():
    data = nav.data()
    f = filter_bar(data, export_name="funnel")
    cur, prev, _ = apply_filters(data, f)
    page_title("구매 퍼널 분석", "쇼핑몰 퍼널(카페24 애널리틱스) · 광고 퍼널(광고 매체)")
    _shop_funnel(f)
    st.write("")
    if cur.empty:
        empty_state("선택한 조건의 광고 데이터가 없습니다", "")
        return
    s = summarize(cur)
    p = summarize(prev) if f.has_prev and len(prev) else None
    steps = [("노출", s["노출수"]), ("클릭", s["클릭수"]), ("전환", s["전환수"])]
    psteps = [("노출", p["노출수"]), ("클릭", p["클릭수"]), ("전환", p["전환수"])] if p else None

    with card("fu_ad", "광고 퍼널", f.cmp_txt):
        _funnel_tiles(steps, psteps)
        c1, c2 = st.columns([1.3, 1])
        with c1:
            charts.show(charts.funnel_chart(steps), key="fu_ad_chart")
        with c2:
            summary_table(pd.DataFrame({"단계": [x[0] for x in steps], "수": [f"{x[1]:,.0f}" for x in steps],
                                        "노출 대비": [f"{x[1] / steps[0][1] * 100:.2f}%" if steps[0][1] else "-" for x in steps]}))
            st.markdown('<div class="am-foot">네이버 전환수는 공통 보정값(원 전환수 × 0.0823)입니다. 구글 전환은 전환값 설정 문제로 '
                        '집계에서 제외했습니다(구글 노출·클릭은 포함).</div>', unsafe_allow_html=True)

    c3, c4 = st.columns(2)
    with c3, card("fu_trend", "전환율 추이", "막대 전환수 · 선 클릭→전환율(%)"):
        d, unit = by_period(cur, ["클릭수", "전환수"], f.days)
        cvr = (d["전환수"] / d["클릭수"] * 100).where(d["클릭수"] > 0, 0)
        charts.show(charts.combo_chart(d["날짜"], d["전환수"], [("전환율", cvr, charts.PINK)], bar_name="전환수",
                                       bar_unit="건", line_unit="%", bar_color=charts.BAR, height=300), key="fu_trend")
    with c4, card("fu_cmp", "매체별 퍼널 비교", "캠페인별 클릭률·전환율"):
        g = campaign_summary(cur)
        g = g[g["클릭수"] >= 30].sort_values("클릭수", ascending=False).head(6)
        if g.empty:
            empty_state("비교할 캠페인 없음", "클릭 30회 이상 캠페인만 비교합니다.")
        else:
            charts.show(charts.group_bar(g["표시"], [("CTR(%)", g["CTR"], charts.BAR), ("CVR(%)", g["CVR"], charts.PINK)],
                                         ticksuffix="%", height=300), key="fu_cmp")
            st.markdown('<div class="am-foot">클릭 30회 이상 캠페인 · 매체마다 전환 기준이 달라 CVR 직접 비교는 주의하세요.</div>',
                        unsafe_allow_html=True)

    # ── 쇼핑광고 퍼널 ──
    service = get_sheets_service()
    try:
        sdf, period = shop.load_shop_ads(service) if service else (pd.DataFrame(), "")
    except Exception:
        sdf, period = pd.DataFrame(), ""
    with card("fu_shop", "네이버 쇼핑광고 퍼널 (구매완료 기준)", f"수집 기간 {period} 합계 · 상단 기간 필터와 무관"):
        if sdf.empty:
            empty_state("쇼핑 데이터 없음", "")
        else:
            ss = [("노출", sdf["노출수"].sum()), ("클릭", sdf["클릭수"].sum()), ("구매완료", sdf["구매완료수"].sum())]
            _funnel_tiles(ss)
            charts.show(charts.funnel_chart(ss, height=240), key="fu_shop_chart")

    # ── 요일별 전환 ──
    with card("fu_week", "요일별 전환 수", "일 단위 실데이터 · 시간대 데이터는 수집하지 않음"):
        d = cur.groupby("날짜", as_index=False)[["전환수", "클릭수"]].sum()
        d["요일"] = d["날짜"].dt.weekday
        d["주"] = (d["날짜"] - pd.to_timedelta(d["요일"], unit="D")).dt.strftime("%m/%d주")
        weeks = sorted(d["주"].unique(), key=lambda w: d.loc[d["주"] == w, "날짜"].min())
        piv = d.pivot_table(index="요일", columns="주", values="전환수", aggfunc="sum").reindex(index=range(7), columns=weeks)
        z = [[None if pd.isna(v) else float(v) for v in row] for row in piv.values]
        charts.show(charts.heatmap(z, weeks, WEEKDAYS, unit="건", height=280), key="fu_heat")
        avg = d.groupby("요일")["전환수"].mean().reindex(range(7))
        if avg.notna().any():
            b, w = int(avg.idxmax()), int(avg.idxmin())
            st.markdown(f'<div class="am-foot">요일별 일평균 전환: 가장 많은 요일 <b>{WEEKDAYS[b]}요일</b> ({avg[b]:,.1f}건), '
                        f'가장 적은 요일 <b>{WEEKDAYS[w]}요일</b> ({avg[w]:,.1f}건).</div>', unsafe_allow_html=True)
