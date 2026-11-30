# -*- coding: utf-8 -*-
"""
views/reports.py — 리포트 3종 (시안: renewal/04th 실시간 · 05th 데일리 · 06th AI 리포트)

데이터 한계
- 광고 데이터는 하루 한 번 일 단위로 수집한다 → '실시간 리포트'는 가장 최근 수집일 기준이다.
- 키워드 데이터에는 전환이 없다(노출·클릭·광고비만) → 키워드는 클릭·광고비로만 순위를 매긴다.
- 쇼핑광고 상품 데이터는 조회기간 합계뿐이라 일별 상품 순위는 만들지 않는다.
- AI 리포트: LLM이 연결돼 있지 않아 규칙 기반 자동 요약으로 만든다(화면에 명시).
"""

import datetime

import pandas as pd
import streamlit as st

from core.data import load_action_items, summarize
from ui import charts, nav
from ui.components import (CHANNELS, _source, card, delta_pill, empty_state, esc, info_banner, kpi_row, page_title,
                           summary_table)

WEEKDAYS = "월화수목금토일"


def _day_bar(data, key_prefix, pick_date=True):
    """매체 선택(다른 페이지와 공유) + 날짜 선택. → (channel, day)"""
    st.session_state.setdefault("f_channel", CHANNELS[0])
    with st.container(key="am_filterbar"):
        c1, c2, c3 = st.columns([1.2, 1.6, 4], vertical_alignment="bottom")
        channel = c1.selectbox("매체", CHANNELS, key="f_channel")
        if pick_date:
            day = c2.date_input("조회일", value=data.data_max, min_value=data.data_min, max_value=data.data_max,
                                format="YYYY.MM.DD", key=f"{key_prefix}_day")
        else:
            day = data.data_max
            c2.markdown(f'<div class="am-range">최근 수집일 {day:%Y.%m.%d} ({WEEKDAYS[day.weekday()]})</div>',
                        unsafe_allow_html=True)
    return channel, day


def _on(df, day):
    return df[df["날짜"] == pd.Timestamp(day)]


def _camp(df):
    g = df.groupby(["캠페인명", "매체"], as_index=False)[["노출수", "클릭수", "광고비(원)", "전환수", "전환매출액"]].sum()
    g["표시"] = g["캠페인명"] + g["매체"].map({"네이버 광고": " (네이버)", "구글 광고": " (구글)"}).fillna("")
    return g.set_index("표시")


def _signed(v, unit=""):
    return f"{'+' if v > 0 else ''}{v:,.0f}{unit}"


def _kpis_for_day(cur, prev, wk):
    s, p, w = summarize(cur), summarize(prev) if len(prev) else None, summarize(wk) if len(wk) else None
    pv = (lambda k: p[k]) if p else (lambda k: None)
    wv = (lambda k: w[k]) if w else (lambda k: None)

    def sub(k, unit):
        return f"지난주 같은 요일 {wv(k):,.0f}{unit}" if w else "지난주 같은 요일 데이터 없음"
    kpi_row([
        dict(label="광고비", value=f"{s['광고비(원)']:,.0f}", unit="원", pill=delta_pill(s["광고비(원)"], pv("광고비(원)"), None),
             sub=sub("광고비(원)", "원")),
        dict(label="클릭수", value=f"{s['클릭수']:,.0f}", unit="회", pill=delta_pill(s["클릭수"], pv("클릭수")),
             sub=sub("클릭수", "회")),
        dict(label="전환수", value=f"{s['전환수']:,.0f}", unit="건", pill=delta_pill(s["전환수"], pv("전환수")),
             sub=sub("전환수", "건")),
        dict(label="전환 매출", value=f"{s['전환매출액']:,.0f}", unit="원", pill=delta_pill(s["전환매출액"], pv("전환매출액")),
             sub=sub("전환매출액", "원")),
    ])
    st.markdown('<div class="am-foot">증감 배지는 전일 대비입니다.</div>', unsafe_allow_html=True)


# ─────────────────────────────────────────────
# 실시간 리포트 (최근 수집일)
# ─────────────────────────────────────────────
def realtime():
    data = nav.data()
    channel, day = _day_bar(data, "rt", pick_date=False)
    page_title("실시간 리포트", "하루 단위 수집 데이터 · 가장 최근 수집일 기준")
    info_banner(f"광고 데이터는 하루 한 번(전일분) 수집되어 시간대별 실시간 값은 없습니다. 가장 최근 수집일 "
                f"{day:%Y-%m-%d}의 성과를 전일·지난주 같은 요일과 비교합니다.")
    src = _source(data, channel)
    cur, prev, wk = _on(src, day), _on(src, day - datetime.timedelta(days=1)), _on(src, day - datetime.timedelta(days=7))
    if cur.empty:
        empty_state("최근 수집일 데이터 없음", "")
        return
    with card("rt_kpi", "최근 수집일 성과", f"{day:%Y-%m-%d} ({WEEKDAYS[day.weekday()]})"):
        _kpis_for_day(cur, prev, wk)

    c1, c2 = st.columns(2)
    with c1, card("rt_media", "매체별 클릭수", f"{day:%m/%d} · 캠페인 단위"):
        g = _camp(cur)
        g = g[g["클릭수"] > 0].sort_values("클릭수", ascending=False)
        pg = _camp(prev)["클릭수"] if len(prev) else pd.Series(dtype=float)
        if g.empty:
            empty_state("클릭 없음", "")
        else:
            texts = [f"{v:,.0f}회 ({_signed(v - pg.get(k, 0))})" for k, v in g["클릭수"].items()]
            charts.show(charts.hbar_chart(g.index, g["클릭수"], texts=texts), key="rt_hbar")
            st.markdown('<div class="am-foot">괄호는 전일 대비 클릭 증감입니다.</div>', unsafe_allow_html=True)
    with c2, card("rt_trend", "최근 14일 흐름", "막대 광고비 · 선 클릭수"):
        d = src[src["날짜"] > pd.Timestamp(day - datetime.timedelta(days=14))]
        d = d.groupby("날짜", as_index=False)[["광고비(원)", "클릭수"]].sum()
        charts.show(charts.combo_chart(d["날짜"], d["광고비(원)"], [("클릭수", d["클릭수"], charts.PINK)],
                                       bar_name="광고비", bar_unit="원", line_unit="회", bar_color=charts.BAR,
                                       height=300), key="rt_combo")

    with card("rt_kw", "키워드 현황", f"{day:%m/%d} · 네이버 파워링크 · 클릭 많은 순 (순위·입찰가는 수집하지 않음)"):
        kw = _on(data.keyword, day) if channel != "구글 광고" else pd.DataFrame()
        if kw.empty:
            empty_state("키워드 데이터 없음", "키워드는 네이버만 수집합니다.")
        else:
            t = kw.groupby(["키워드", "캠페인명"], as_index=False)[["노출수", "클릭수", "광고비(원)"]].sum()
            t = t.sort_values(["클릭수", "광고비(원)"], ascending=False).head(30)
            st.dataframe(t, hide_index=True, width="stretch", height=360, column_config={
                "노출수": st.column_config.NumberColumn("오늘 노출", format="localized"),
                "클릭수": st.column_config.NumberColumn("오늘 클릭", format="localized"),
                "광고비(원)": st.column_config.NumberColumn("광고비(원)", format="localized")})


# ─────────────────────────────────────────────
# 데일리 리포트
# ─────────────────────────────────────────────
def daily():
    data = nav.data()
    channel, day = _day_bar(data, "dr")
    page_title("데일리 리포트", f"{day:%Y-%m-%d} ({WEEKDAYS[day.weekday()]}) · 전일 대비")
    src = _source(data, channel)
    yday = day - datetime.timedelta(days=1)
    cur, prev = _on(src, day), _on(src, yday)
    if cur.empty:
        empty_state("이 날짜의 광고 데이터가 없습니다", "다른 날짜를 고르세요.")
        return
    kw_src = data.keyword if channel != "구글 광고" else data.keyword.iloc[0:0]
    kw_c = _on(kw_src, day).groupby("키워드")[["클릭수", "광고비(원)"]].sum()
    kw_p = _on(kw_src, yday).groupby("키워드")[["클릭수", "광고비(원)"]].sum()
    gc, gp = _camp(cur), _camp(prev)

    # ── 인사이트 ──
    with card("dr_insight", "인사이트", "조회일 핵심 변화"):
        s, p = summarize(cur), summarize(prev) if len(prev) else None
        tiles = []
        if len(kw_c):
            k = kw_c["클릭수"].idxmax()
            tiles.append(dict(label="클릭 많은 키워드", value=esc(k), unit="",
                              pill=f'<span class="am-pill flat">전일대비 {_signed(kw_c.loc[k, "클릭수"] - kw_p["클릭수"].get(k, 0), "회")}</span>',
                              sub=f"{kw_c.loc[k, '클릭수']:,.0f}회"))
        tiles.append(dict(label="광고 클릭수", value=f"{s['클릭수']:,.0f}", unit="회",
                          pill=delta_pill(s["클릭수"], p and p["클릭수"])))
        tiles.append(dict(label="광고비", value=f"{s['광고비(원)']:,.0f}", unit="원",
                          pill=delta_pill(s["광고비(원)"], p and p["광고비(원)"], None)))
        if len(gc) and gc["클릭수"].sum():
            m = gc["클릭수"].idxmax()
            tiles.append(dict(label="클릭 많은 매체", value=esc(m), unit="",
                              pill=f'<span class="am-pill flat">전일대비 {_signed(gc.loc[m, "클릭수"] - gp["클릭수"].get(m, 0), "회")}</span>',
                              sub=f"{gc.loc[m, '클릭수']:,.0f}회"))
        kpi_row(tiles)

    c1, c2 = st.columns(2)
    with c1, card("dr_kw", "인기 키워드", "네이버 파워링크 · 클릭 많은 순"):
        rng = st.segmented_control("기간", ["조회일", "최근 7일"], default="조회일", key="dr_kw_rng") or "조회일"
        if rng == "조회일":
            t = kw_c
        else:
            k7 = kw_src[(kw_src["날짜"] > pd.Timestamp(day - datetime.timedelta(days=7))) & (kw_src["날짜"] <= pd.Timestamp(day))]
            t = k7.groupby("키워드")[["클릭수", "광고비(원)"]].sum()
        t = t[t["클릭수"] > 0].sort_values("클릭수", ascending=False).head(10)
        if t.empty:
            empty_state("키워드 데이터 없음", "")
        else:
            charts.show(charts.hbar_chart(t.index, t["클릭수"], fmt=lambda v: f"{v:,.0f}회"), key="dr_kw_bar")
    with c2, card("dr_media", "인기 매체", "매체별 클릭·전환 매출 (전일 대비)"):
        m = cur.groupby("매체")[["클릭수", "광고비(원)", "전환매출액"]].sum()
        mp = prev.groupby("매체")[["클릭수", "광고비(원)", "전환매출액"]].sum()
        if m.empty:
            empty_state("데이터 없음", "")
        else:
            charts.show(charts.group_bar(m.index, [("조회일 클릭", m["클릭수"], charts.BAR),
                                                   ("전일 클릭", mp["클릭수"].reindex(m.index).fillna(0), charts.BAR_SOFT)]),
                        key="dr_media_bar")
            summary_table(pd.DataFrame({"매체": m.index, "클릭": m["클릭수"].map(lambda v: f"{v:,.0f}회"),
                                        "광고비": m["광고비(원)"].map(lambda v: f"{v:,.0f}원"),
                                        "전환 매출": m["전환매출액"].map(lambda v: f"{v:,.0f}원")}))

    with card("dr_camp", "인기 캠페인", "캠페인별 조회일 성과와 전일 대비 증감"):
        up = int(((gc["클릭수"] - gp["클릭수"].reindex(gc.index).fillna(0)) > 0).sum())
        down = int(((gc["클릭수"] - gp["클릭수"].reindex(gc.index).fillna(0)) < 0).sum())
        kpi_row([dict(label="캠페인 클릭 수", value=f"{gc['클릭수'].sum():,.0f}", unit="회"),
                 dict(label="전일대비 클릭 증가 캠페인", value=f"{up}", unit="개"),
                 dict(label="전일대비 클릭 감소 캠페인", value=f"{down}", unit="개"),
                 dict(label="캠페인 전환 매출", value=f"{gc['전환매출액'].sum():,.0f}", unit="원")])
        st.write("")
        t = gc.copy()
        t["클릭 증감"] = t["클릭수"] - gp["클릭수"].reindex(t.index).fillna(0)
        t["광고비 증감"] = t["광고비(원)"] - gp["광고비(원)"].reindex(t.index).fillna(0)
        t = t.sort_values("클릭수", ascending=False).reset_index()
        st.dataframe(t[["표시", "클릭수", "클릭 증감", "광고비(원)", "광고비 증감", "전환수", "전환매출액"]], hide_index=True,
                     width="stretch", column_config={
                         "표시": "캠페인", "클릭수": st.column_config.NumberColumn(format="localized"),
                         "클릭 증감": st.column_config.NumberColumn(format="%+d"),
                         "광고비(원)": st.column_config.NumberColumn(format="localized"),
                         "광고비 증감": st.column_config.NumberColumn(format="%+d"),
                         "전환매출액": st.column_config.NumberColumn("전환 매출(원)", format="localized")})

    with card("dr_prod", "광고 인기 상품", "일별 상품 데이터 없음"):
        empty_state("일별 상품 데이터 없음",
                    "쇼핑광고 상품 데이터는 수집 기간 합계로만 들어옵니다. 기간 합계 순위는 '상품 분석' 메뉴에서 볼 수 있습니다.")
        st.page_link(nav.page("products"), label="상품 분석 열기 ›")


# ─────────────────────────────────────────────
# AI 리포트 (BETA) — 규칙 기반 자동 요약
# ─────────────────────────────────────────────
def _periods(mx: datetime.date):
    last_mon = mx - datetime.timedelta(days=mx.weekday())
    w_end = last_mon - datetime.timedelta(days=1) if mx.weekday() < 6 else mx
    w_start = w_end - datetime.timedelta(days=6)
    m_first = mx.replace(day=1)
    pm_end = m_first - datetime.timedelta(days=1)
    pm_start = pm_end.replace(day=1)
    ppm_end = pm_start - datetime.timedelta(days=1)
    return {
        "일간": (mx, mx, mx - datetime.timedelta(days=1), mx - datetime.timedelta(days=1), "전일"),
        "주간": (w_start, w_end, w_start - datetime.timedelta(days=7), w_start - datetime.timedelta(days=1), "전주"),
        "월간": (pm_start, pm_end, ppm_end.replace(day=1), ppm_end, "전월"),
    }


def _pct(a, b):
    return None if not b else (a - b) / b * 100


def _fmt_chg(a, b, unit="", point=False):
    if b is None:
        return "비교 데이터 없음"
    if point:
        return f"{a - b:+.1f}%p"
    p = _pct(a, b)
    return "비교 데이터 없음" if p is None else f"{p:+.1f}% ({b:,.0f}{unit} → {a:,.0f}{unit})"


def _build_report(data, channel, start, end, pstart, pend, plabel):
    src = _source(data, channel)
    cut = lambda df, a, b: df[(df["날짜"] >= pd.Timestamp(a)) & (df["날짜"] <= pd.Timestamp(b))]
    cur, prev = cut(src, start, end), cut(src, pstart, pend)
    if cur.empty:
        return None
    s, p = summarize(cur), (summarize(prev) if len(prev) else None)
    g = (lambda k: p[k]) if p else (lambda k: None)
    lines = {"핵심 지표": [
        f"광고비 {s['광고비(원)']:,.0f}원 — {plabel} 대비 {_fmt_chg(s['광고비(원)'], g('광고비(원)'), '원')}",
        f"클릭 {s['클릭수']:,.0f}회 — {_fmt_chg(s['클릭수'], g('클릭수'), '회')}",
        f"전환 매출 {s['전환매출액']:,.0f}원 — {_fmt_chg(s['전환매출액'], g('전환매출액'), '원')}",
        f"ROAS {s['ROAS']:,.0f}% — {_fmt_chg(s['ROAS'], g('ROAS'), point=True)}, CPC {s['CPC']:,.0f}원, CTR {s['CTR']:.2f}%",
    ]}
    gc, gp = _camp(cur), _camp(prev)
    gc["광고비 증감"] = gc["광고비(원)"] - gp["광고비(원)"].reindex(gc.index).fillna(0)
    gc["ROAS"] = (gc["전환매출액"] / gc["광고비(원)"] * 100).where(gc["광고비(원)"] > 0, 0)
    camp = []
    if len(gc):
        top = gc["전환매출액"].idxmax()
        if gc.loc[top, "전환매출액"] > 0:
            camp.append(f"전환 매출 1위 캠페인: {top} ({gc.loc[top, '전환매출액']:,.0f}원, ROAS {gc.loc[top, 'ROAS']:,.0f}%)")
        mv = gc["광고비 증감"].abs().idxmax()
        if gc.loc[mv, "광고비 증감"]:
            camp.append(f"광고비 변화가 가장 큰 캠페인: {mv} ({_signed(gc.loc[mv, '광고비 증감'], '원')})")
        waste = gc[(gc["광고비(원)"] > 0) & (gc["전환매출액"] == 0)].sort_values("광고비(원)", ascending=False)
        for k, r in waste.head(2).iterrows():
            camp.append(f"전환 매출 없이 광고비만 쓴 캠페인: {k} ({r['광고비(원)']:,.0f}원)")
    lines["캠페인"] = camp or ["특이사항 없음"]
    kws = []
    if channel != "구글 광고" and not data.keyword.empty:
        kc = cut(data.keyword, start, end).groupby("키워드")[["클릭수", "광고비(원)"]].sum()
        kp = cut(data.keyword, pstart, pend).groupby("키워드")[["클릭수"]].sum()
        if len(kc):
            t = kc.nlargest(3, "클릭수")
            kws.append("클릭 많은 키워드: " + ", ".join(f"{k}({v:,.0f}회)" for k, v in t["클릭수"].items()))
            d = (kc["클릭수"] - kp["클릭수"].reindex(kc.index).fillna(0)).sort_values()
            if len(d) and d.iloc[-1] > 0:
                kws.append(f"클릭이 가장 많이 늘어난 키워드: {d.index[-1]} (+{d.iloc[-1]:,.0f}회)")
            if len(d) and d.iloc[0] < 0:
                kws.append(f"클릭이 가장 많이 줄어든 키워드: {d.index[0]} ({d.iloc[0]:,.0f}회)")
            nc = kc[(kc["클릭수"] == 0) & (kc["광고비(원)"] > 0)]
            if len(nc):
                kws.append(f"클릭 없이 광고비가 나간 키워드 {len(nc)}개 (합계 {nc['광고비(원)'].sum():,.0f}원)")
    lines["키워드"] = kws or ["키워드 데이터 없음"]
    acts = [f"{t['title']}: 대상 {t['count']:,}건 · {t['desc']} → {t['where']}" for t in load_action_items()]
    lines["할 일 (분석 파일 기준)"] = acts or ["분석 파일 없음"]
    return lines


AUDIENCES = {
    "종합": "주요 지표의 변화와 그 이유를 골고루 설명한다.",
    "광고 운영자": "입찰가·키워드·캠페인처럼 오늘 바로 손댈 수 있는 조치를 중심으로 쓴다.",
    "데이터 분석가": "매체·캠페인별 지표 변화를 수치 중심으로 자세히 비교한다.",
    "상품 기획자": "광고로 많이 찾는 키워드·상품, 품절·단종 상품의 광고 낭비를 짚는다.",
    "경영자": "광고비 대비 매출과 핵심 변화만 짧게 요약한다.",
}


def _prompt(kind, a, b, pa, pb, plabel, channel, audience, lines):
    facts = "\n".join(f"[{sec}]\n" + "\n".join(f"- {x}" for x in items) for sec, items in lines.items())
    return f"""너는 퍼시스 쇼핑몰의 광고 성과를 보고하는 분석가다. 아래 '근거 데이터'만 보고 한국어 {kind} 광고 리포트를 써라.

규칙
- 근거 데이터에 없는 숫자·사실·원인을 만들어 내지 마라. 원인을 짐작할 때는 '~일 수 있음'처럼 추정임을 밝혀라.
- 숫자는 근거 데이터의 값을 그대로 쓰고, 단위(원·회·건·%)를 붙여라.
- 독자: {audience} — {AUDIENCES[audience]}
- 형식(마크다운): '## 핵심 요약'(3줄 이내 글머리표) → '## 잘된 점' → '## 주의할 점' → '## 다음에 할 일'(최대 3개, 구체적으로).
- 전체 400~700자, 존댓말, 짧은 문장.

참고
- 기간: {a} ~ {b}, 비교 기간({plabel}): {pa} ~ {pb}, 매체: {channel}
- 네이버 전환수는 원 전환수 × 0.0823 보정값이다. 구글 Ads 전환은 설정 문제로 집계에서 빠져 있다(구글 노출·클릭·광고비는 포함).
- 할 일 항목은 별도 분석 파일(품절 키워드·입찰가 제안·상품 페이지 점검)에서 온 것이다.

근거 데이터
{facts}
"""


def ai_report():
    from core import llm
    data = nav.data()
    st.session_state.setdefault("f_channel", CHANNELS[0])
    stt = llm.status()
    page_title("AI 리포트 (BETA)", f"Gemini 요약 + 규칙 기반 근거 데이터 · 모델 {llm.model_name()}")
    per = _periods(data.data_max)
    with st.container(key="am_filterbar"):
        c1, c2, c3 = st.columns([1.2, 2.4, 3.4], vertical_alignment="bottom")
        channel = c1.selectbox("매체", CHANNELS, key="f_channel")
        kind = c2.segmented_control("리포트", list(per), default="주간", key="ai_kind") or "주간"
        a, b, pa, pb, plabel = per[kind]
        c3.markdown(f'<div class="am-range">{a:%Y.%m.%d} ~ {b:%Y.%m.%d} · 비교 {pa:%m.%d} ~ {pb:%m.%d} ({plabel})</div>',
                    unsafe_allow_html=True)
    lines = _build_report(data, channel, a, b, pa, pb, plabel)
    if not lines:
        empty_state("이 기간의 광고 데이터가 없습니다", "")
        return

    # ── AI 요약 (Gemini) ──
    ai_text = None
    with card("ai_llm", "AI 요약 (Gemini)", "아래 '근거 데이터'만 보내 요약을 받습니다 · 버튼을 누를 때만 호출"):
        audience = st.segmented_control("누가 읽나요", list(AUDIENCES), default="종합", key="ai_audience") or "종합"
        st.markdown(f'<div class="am-foot">{esc(AUDIENCES[audience])}</div>', unsafe_allow_html=True)
        prompt = _prompt(kind, a, b, pa, pb, plabel, channel, audience, lines)
        skey = "ai_out_" + str(abs(hash((prompt, llm.model_name()))))
        if not stt["ok"]:
            info_banner(stt["msg"])
        if st.button("AI 요약 만들기", type="primary", key="ai_go", disabled=not stt["ok"]):
            try:
                with st.spinner(f"Gemini({llm.model_name()})가 리포트를 쓰는 중..."):
                    st.session_state[skey] = llm.generate(prompt, llm.model_name())
            except Exception as e:  # 키 오류·한도 초과·모델 이름 오류 등
                st.error(llm.friendly_error(e))
        ai_text = st.session_state.get(skey)
        if ai_text:
            st.markdown(ai_text)
            st.markdown(f'<div class="am-foot">Gemini {esc(llm.model_name())}가 아래 근거 데이터만 보고 쓴 글입니다. '
                        '숫자는 근거 데이터와 대조해 확인하세요.</div>', unsafe_allow_html=True)
        elif stt["ok"]:
            st.markdown('<div class="am-foot">기간·매체·독자를 고른 뒤 [AI 요약 만들기]를 누르세요. 같은 조건은 1시간 동안 다시 호출하지 않습니다.</div>',
                        unsafe_allow_html=True)

    # ── 근거 데이터 (규칙 기반) ──
    st.markdown('<div class="am-foot" style="margin:14px 0 4px">근거 데이터 — 정해진 규칙으로 숫자를 비교한 결과이며, 모든 문장은 구글 시트·분석 파일의 실제 값에서 나옵니다.</div>',
                unsafe_allow_html=True)
    md = [f"# {kind} 광고 리포트", f"기간 {a} ~ {b} ({plabel} {pa} ~ {pb} 대비) · 매체 {channel}", ""]
    if ai_text:
        md += [f"## AI 요약 (Gemini {llm.model_name()}, 독자: {audience})", "", ai_text, "", "---", "", "# 근거 데이터", ""]
    for i, (sec, items) in enumerate(lines.items()):
        with card(f"ai_{i}", sec, ""):
            st.markdown('<div class="am-rows">' + "".join(
                f'<div class="am-row"><span class="name" style="font-weight:500">{esc(x)}</span></div>' for x in items)
                + '</div>', unsafe_allow_html=True)
        md += [f"## {sec}"] + [f"- {x}" for x in items] + [""]
    st.download_button("리포트 내려받기 (.md)", "\n".join(md).encode("utf-8"),
                       file_name=f"ad_report_{kind}_{a:%Y%m%d}.md", mime="text/markdown", key="ai_md")
