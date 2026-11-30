# -*- coding: utf-8 -*-
"""
views/keyword_trend.py — 키워드 트렌드 (기존 '📊 키워드 트렌드 분석' 탭을 새 디자인으로 옮김)

1) TOP 100 키워드 순위: 정렬 기준 5가지 + 키워드 검색 (상단 기간·캠페인 필터 적용)
2) 키워드 하나의 일별 노출·클릭 추이 + 요약 지표 + 진단

바뀐 점
- 기존 탭의 TOP 100은 상단 필터와 상관없이 전체 수집 기간으로 계산했다 → 상단 기간·캠페인 필터를 따른다.
  ('전체' 기간을 고르면 기존과 같다)
- 기존 '🧠 AI 광고 키워드 성과 진단'은 AI가 아니라 고정 기준 규칙이었다 → '규칙 기반 진단'으로 이름을 바꾸고 기준은 그대로 뒀다.
"""

import pandas as pd
import streamlit as st

from ui import charts, nav
from ui.components import apply_filters, card, empty_state, esc, filter_bar, kpi_row, page_title

NUM = st.column_config.NumberColumn
RANKS = {
    "최다 클릭순": lambda d: d.sort_values("클릭수", ascending=False),
    "광고비 대비 고효율 (저CPC·고클릭)": lambda d: d[d["클릭수"] > 0].sort_values(["CPC(원)", "클릭수"], ascending=[True, False]),
    "높은 클릭률 (CTR, 노출 10회 이상)": lambda d: d[d["노출수"] >= 10].sort_values("CTR(%)", ascending=False),
    "최다 노출순": lambda d: d.sort_values("노출수", ascending=False),
    "고비용 키워드": lambda d: d.sort_values("광고비(원)", ascending=False),
}


def _summary(df):
    g = df.groupby("키워드", as_index=False)[["노출수", "클릭수", "광고비(원)"]].sum()
    g["CTR(%)"] = (g["클릭수"] / g["노출수"] * 100).where(g["노출수"] > 0, 0)
    g["CPC(원)"] = (g["광고비(원)"] / g["클릭수"]).where(g["클릭수"] > 0, 0).round()
    return g


def _diagnose(spend, imps, clicks, ctr, cpc):
    """기존 탭과 같은 기준. → (등급 'bad'|'good'|'flat', 제목, 설명, [권장 조치])"""
    if spend >= 100000 and ctr < 1.5:
        return ("bad", "비효율 의심 (고비용 / 저유입)",
                f"광고비 {spend:,.0f}원을 썼지만 클릭률(CTR)이 {ctr:.2f}%로 낮습니다.",
                ["입찰가 인하: 평균 CPC를 지금보다 낮춰 광고비 누수를 줄이세요.",
                 "핵심 키워드가 아니면 'AD MONITOR 운영 › 파워링크 키워드 정제'에서 Z_보류 그룹으로 옮기는 것을 검토하세요."])
    if spend > 0 and clicks == 0:
        return ("bad", "유입 없음 (노출은 있으나 클릭 0건)",
                f"{imps:,.0f}회 노출됐지만 클릭이 한 번도 없습니다.",
                ["키워드와 랜딩 페이지가 맞는지 다시 확인하세요.",
                 "광고 문구(소재)를 바꿔 클릭을 유도해 보세요."])
    if ctr >= 3.0 and cpc < 1500:
        return ("good", "고효율 핵심 키워드 (높은 클릭률 / 낮은 단가)",
                f"클릭률 {ctr:.2f}%, 평균 CPC {cpc:,.0f}원으로 효율이 좋습니다.",
                ["노출을 늘리려면 입찰가를 조금 올려 보세요.",
                 "확장 소재(링크·이미지)를 보강하면 클릭을 더 받을 수 있습니다."])
    return ("flat", "일반 상태 (안정적 흐름)",
            f"클릭률 {ctr:.2f}%, 평균 CPC {cpc:,.0f}원으로 보통 수준입니다.",
            ["급한 입찰 조정보다는 지금 입찰을 유지하며 지켜보세요."])


def render():
    data = nav.data()
    f = filter_bar(data, export_name="keyword_trend")
    _, _, kw = apply_filters(data, f)
    page_title("키워드 트렌드", "네이버 파워링크 키워드 · 순위와 일별 흐름")
    if kw is None or kw.empty:
        empty_state("키워드 데이터 없음", "키워드는 네이버 파워링크만 수집합니다. 매체가 '구글 광고'면 표시되지 않습니다.")
        return

    # ── 1. TOP 100 ──
    with card("kt_rank", "광고 성과 TOP 100 키워드", f"{f.period_txt} · 정렬 기준을 바꿔 보세요"):
        c1, c2 = st.columns([2.4, 1])
        rank = c1.segmented_control("정렬 기준", list(RANKS), default="최다 클릭순", key="kt_rank") or "최다 클릭순"
        q = c2.text_input("키워드 검색", placeholder="예: 의자, 테이블, 퍼시스", key="kt_search")
        s = _summary(kw)
        if q.strip():
            s = s[s["키워드"].astype(str).str.contains(q.strip(), case=False, na=False, regex=False)]
        top = RANKS[rank](s).head(100).reset_index(drop=True)
        top.insert(0, "순위", range(1, len(top) + 1))
        st.dataframe(top, hide_index=True, width="stretch", height=380, column_config={
            "노출수": NUM(format="localized"), "클릭수": NUM(format="localized"),
            "광고비(원)": NUM(format="localized"), "CTR(%)": NUM(format="%.2f"), "CPC(원)": NUM(format="localized")})
        st.download_button(f"이 순위 CSV 내려받기 ({len(top)}개)", top.to_csv(index=False).encode("utf-8-sig"),
                           file_name=f"keyword_top100_{f.start:%Y%m%d}_{f.end:%Y%m%d}.csv", mime="text/csv", key="kt_csv")

    # ── 2. 키워드 하나의 일별 흐름 ──
    kw_all = data.keyword
    if f.campaigns:
        kw_all = kw_all[kw_all["캠페인명"].isin(f.campaigns)]
    names = kw_all["키워드"].dropna().astype(str).str.strip()
    by_clicks = kw.assign(키워드=kw["키워드"].astype(str).str.strip()).groupby("키워드")["클릭수"].sum()
    kw_list = sorted(names.unique().tolist(), key=lambda k: (-by_clicks.get(k, 0), k))  # 기간 클릭 많은 순
    qkw = st.query_params.get("kw")  # 통합 검색에서 링크로 넘어온 키워드 (?kw=...)
    if qkw:
        if qkw in kw_list:
            st.session_state["kt_pick"] = qkw
        del st.query_params["kw"]
    if st.session_state.get("kt_pick") not in kw_list:  # 목록에 없는 값이면 기본값
        st.session_state.pop("kt_pick", None)
    with card("kt_detail", "키워드별 일별 흐름", "키워드를 고르면 날짜별 노출·클릭과 진단을 보여 줍니다"):
        c1, c2 = st.columns(2)
        picked = c1.selectbox("키워드 (조회 기간 클릭 많은 순)", kw_list, index=0 if kw_list else None, key="kt_pick")
        rng = c2.date_input("분석 기간", value=(f.start, f.end), min_value=data.data_min, max_value=data.data_max,
                            format="YYYY.MM.DD", key="kt_range")
        a, b = (rng if isinstance(rng, (list, tuple)) and len(rng) == 2 else (f.start, f.end))
        if not picked:
            return
        raw = kw_all[(kw_all["키워드"].astype(str).str.strip() == picked) &
                     (kw_all["날짜"] >= pd.Timestamp(a)) & (kw_all["날짜"] <= pd.Timestamp(b))]
        if raw.empty:
            empty_state("이 기간에 노출 데이터가 없습니다", f"'{picked}'의 {a:%Y-%m-%d} ~ {b:%Y-%m-%d} 기록이 없습니다.")
            return
        # 같은 날 여러 광고그룹에 있는 키워드는 날짜별로 합산
        d = raw.groupby("날짜", as_index=False)[["노출수", "클릭수", "광고비(원)"]].sum().sort_values("날짜")
        imps, clicks, spend = d["노출수"].sum(), d["클릭수"].sum(), d["광고비(원)"].sum()
        ctr = clicks / imps * 100 if imps else 0
        cpc = spend / clicks if clicks else 0
        kpi_row([dict(label="총 노출수", value=f"{imps:,.0f}", unit="회"),
                 dict(label="총 클릭수", value=f"{clicks:,.0f}", unit="회"),
                 dict(label="총 광고비", value=f"{spend:,.0f}", unit="원"),
                 dict(label="클릭률 (CTR)", value=f"{ctr:.2f}", unit="%"),
                 dict(label="평균 CPC", value=f"{cpc:,.0f}", unit="원")])
        groups = raw["광고그룹명"].dropna().unique().tolist()
        if len(groups) > 1:
            st.markdown(f'<div class="am-foot">이 키워드는 광고그룹 {len(groups)}개에 있어 날짜별로 합산했습니다: '
                        f'{esc(", ".join(groups[:6]))}{" 외" if len(groups) > 6 else ""}</div>', unsafe_allow_html=True)
        charts.show(charts.combo_chart(d["날짜"], d["노출수"], [("클릭수", d["클릭수"], charts.PINK)],
                                       bar_name="노출수", bar_unit="회", line_unit="회", bar_color=charts.BAR_SOFT,
                                       height=330), key="kt_combo")

        tone, title, desc, acts = _diagnose(spend, imps, clicks, ctr, cpc)
        st.markdown(
            f'<div class="am-rows" style="margin-top:8px"><div class="am-row" style="flex-direction:column;align-items:flex-start;gap:6px">'
            f'<span><span class="am-pill {tone}">규칙 기반 진단</span> <b>{esc(title)}</b></span>'
            f'<span style="color:var(--am-sub)">{esc(desc)}</span>'
            + "".join(f'<span>· {esc(x)}</span>' for x in acts) + '</div></div>', unsafe_allow_html=True)
        st.markdown('<div class="am-foot">진단 기준(기존 탭과 동일): 광고비 10만원 이상이면서 CTR 1.5% 미만 → 비효율 의심, '
                    '광고비가 있는데 클릭 0 → 유입 없음, CTR 3% 이상이면서 CPC 1,500원 미만 → 고효율, 나머지 → 일반.</div>',
                    unsafe_allow_html=True)
