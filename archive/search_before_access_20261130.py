# -*- coding: utf-8 -*-
"""
views/search.py — 통합 검색 (시안: renewal/03rd 상단 헤더의 '키워드·캠페인 통합검색')

모든 페이지 오른쪽 위 검색창(ui/components.search_header)에서 Enter·[검색] → 이 페이지.
찾는 곳 (실제로 가진 데이터만):
  1) 메뉴 이름(+ 별칭)   2) 캠페인(상단 기간·매체 필터)   3) 네이버 파워링크 키워드(상단 기간 필터)
  4) 네이버 쇼핑광고 상품(수집 기간 합계 + 상품 페이지 점검)   5) 파워링크 키워드 정제 목록(엑셀)
"""

import pandas as pd
import streamlit as st

from core.data import campaign_summary
from ui import nav
from ui.components import apply_filters, card, empty_state, filter_bar, info_banner, kpi_row, page_title

NUM = st.column_config.NumberColumn
LIMIT = 50

# 메뉴 별칭: 메뉴 이름에 없는 말로 찾아도 나오게
ALIASES = {
    "utm": ["utm", "utm_manager"], "유입": ["inflow", "channel_path"], "광고비": ["sales", "custom"],
    "매출": ["sales", "funnel"], "roas": ["sales", "attribution"], "전환": ["funnel", "attribution"],
    "품절": ["products", "waste", "shopping"], "단종": ["products", "waste"], "입찰": ["bid_monitor", "shopping"],
    "키워드": ["keyword_trend", "keyword_refine", "waste"], "정제": ["keyword_refine"], "보류": ["keyword_refine"],
    "카페24": ["visitors", "buyers", "inflow", "plan"], "구글": ["google_yt"], "유튜브": ["google_yt"],
    "ip": ["exclude_ip"], "테마": ["plan"], "다크": ["plan"], "리포트": ["daily", "realtime", "ai_report"],
    "요일": ["attribution", "funnel"], "히트맵": ["attribution", "funnel"], "쇼핑": ["shopping", "products", "categories"],
}


def _has(series: pd.Series, q: str) -> pd.Series:
    return series.astype(str).str.contains(q, case=False, na=False, regex=False)


def _menus(q: str):
    ql = q.lower()
    keys = [k for k, pg in nav.PAGES.items() if ql in str(pg.title).lower()]
    for word, ks in ALIASES.items():
        if word in ql or ql in word:
            keys += ks
    seen, out = set(), []
    for k in keys:
        if k in nav.PAGES and k not in seen:
            seen.add(k)
            out.append(k)
    return out


def render():
    data = nav.data()
    f = filter_bar(data, export_name="search")
    q = (st.session_state.get("search_q") or "").strip()
    page_title("통합 검색", f"'{q}' 검색 결과" if q else "오른쪽 위 검색창에 키워드·캠페인·상품·메뉴 이름을 입력하세요")
    if not q:
        empty_state("검색어를 입력하세요", "예: 퍼시스의자, 퍼시스_PC, 포레어, UTM, 품절")
        return
    if len(q) < 2:
        info_banner("한 글자 검색은 결과가 너무 많아 두 글자 이상을 권합니다.")

    cur, _, kw = apply_filters(data, f)

    # ── 1. 메뉴 ──
    menus = _menus(q)
    camp = campaign_summary(cur) if len(cur) else pd.DataFrame()
    camp = camp[_has(camp["표시"], q)] if len(camp) else camp
    kws = pd.DataFrame()
    if kw is not None and len(kw):
        k = kw[_has(kw["키워드"], q)]
        if len(k):
            kws = k.groupby("키워드", as_index=False)[["노출수", "클릭수", "광고비(원)"]].sum()
            kws["CTR(%)"] = (kws["클릭수"] / kws["노출수"] * 100).where(kws["노출수"] > 0, 0)
            kws = kws.sort_values(["클릭수", "광고비(원)"], ascending=False)
    from views.cafe24_pages import _shop
    sdf, speriod = _shop()
    prods = pd.DataFrame()
    if len(sdf):
        s = sdf[_has(sdf["상품명"], q)]
        if len(s):
            import shopping_efficiency_tab as shop
            audit, _ = shop.load_page_audit()
            if len(audit):
                s = s.merge(audit[["소재ID", "판정"]], on="소재ID", how="left")
            prods = s.groupby("상품명", as_index=False).agg(
                소재=("소재ID", "count"), 광고비=("광고비", "sum"), 클릭수=("클릭수", "sum"), 구매=("구매완료수", "sum"),
                구매매출=("구매매출", "sum"), **({"판매상태": ("판정", lambda x: ", ".join(sorted({str(v) for v in x if pd.notna(v)})))}
                                             if "판정" in s else {})).sort_values("광고비", ascending=False)
    from views.keyword_refine import _load as _refine_book
    rbook = _refine_book()
    refine = pd.DataFrame()
    if rbook and "전체분석결과" in rbook:
        r = rbook["전체분석결과"]
        refine = r[_has(r["키워드"], q)]

    kpi_row([dict(label="메뉴", value=f"{len(menus)}", unit="개"),
             dict(label="캠페인", value=f"{len(camp)}", unit="개"),
             dict(label="키워드", value=f"{len(kws):,}", unit="개", sub="네이버 파워링크 · 상단 기간"),
             dict(label="쇼핑 상품", value=f"{len(prods):,}", unit="개", sub=f"수집 기간 {speriod}" if speriod else ""),
             dict(label="키워드 정제 목록", value=f"{len(refine):,}", unit="행")], white=True)
    st.write("")
    if not any([menus, len(camp), len(kws), len(prods), len(refine)]):
        empty_state("검색 결과가 없습니다", f"'{q}'와(과) 일치하는 메뉴·캠페인·키워드·상품이 없습니다. 기간을 '전체'로 넓혀 보세요.")
        return

    if menus:
        with card("sr_menu", "메뉴", "누르면 해당 화면으로 이동합니다"):
            cols = st.columns(4)
            for i, key in enumerate(menus):
                cols[i % 4].page_link(nav.page(key), label=f"{nav.page(key).title} ›")

    if len(camp):
        with card("sr_camp", "캠페인", f"{f.period_txt} · 매체 {f.channel}"):
            st.dataframe(camp[["표시", "광고비(원)", "노출수", "클릭수", "CTR", "CPC", "전환수", "전환매출액", "ROAS"]],
                         hide_index=True, width="stretch", column_config={
                             "표시": "캠페인", "광고비(원)": NUM(format="localized"), "노출수": NUM(format="localized"),
                             "클릭수": NUM(format="localized"), "CTR": NUM("CTR(%)", format="%.2f"),
                             "CPC": NUM("CPC(원)", format="localized"), "전환수": NUM(format="localized"),
                             "전환매출액": NUM("전환 매출(원)", format="localized"), "ROAS": NUM("ROAS(%)", format="%.0f")})
            st.page_link(nav.page("custom"), label="맞춤 분석에서 자세히 보기 ›")

    if len(kws):
        with card("sr_kw", "키워드", f"네이버 파워링크 · {f.period_txt} · 클릭 많은 순 {min(len(kws), LIMIT)}개"):
            top = kws.head(8)
            st.markdown('<div class="am-foot">키워드를 누르면 키워드 트렌드에서 일별 추이를 엽니다.</div>', unsafe_allow_html=True)
            bc = st.columns(4)
            for i, row in enumerate(top.itertuples(index=False)):
                # 버튼+st.switch_page는 페이지 이동 직후 첫 클릭이 무시되는 경우가 있어, 링크(page_link)로 키워드를 넘긴다
                bc[i % 4].page_link(nav.page("keyword_trend"), label=f"{row.키워드} · {row.클릭수:,.0f}회 ›",
                                    query_params={"kw": row.키워드}, width="stretch")
            st.dataframe(kws.head(LIMIT), hide_index=True, width="stretch", height=min(380, 38 * (min(len(kws), LIMIT) + 1) + 4),
                         column_config={"노출수": NUM(format="localized"), "클릭수": NUM(format="localized"),
                                        "광고비(원)": NUM(format="localized"), "CTR(%)": NUM(format="%.2f")})

    if len(prods):
        with card("sr_prod", "쇼핑 상품", f"네이버 쇼핑광고 · 수집 기간 {speriod} 합계 · 판매상태는 상품 페이지 점검 결과"):
            st.dataframe(prods.head(LIMIT), hide_index=True, width="stretch", height=min(380, 38 * (min(len(prods), LIMIT) + 1) + 4),
                         column_config={"광고비": NUM("광고비(원)", format="localized"), "클릭수": NUM(format="localized"),
                                        "구매": NUM(format="%d건"), "구매매출": NUM("구매매출(원)", format="localized")})
            c1, c2 = st.columns(2)
            c1.page_link(nav.page("products"), label="상품 분석 ›")
            c2.page_link(nav.page("shopping"), label="쇼핑 효율 ›")

    if len(refine):
        cols = [c for c in ["키워드", "광고그룹", "구분", "네이버 월간검색수(합계)", "추천의견", "상세이유", "키워드 ID"] if c in refine.columns]
        with card("sr_refine", "키워드 정제 목록", "analysis/powerlink_refine_result.xlsx '전체분석결과' 탭"):
            st.dataframe(refine[cols].head(LIMIT), hide_index=True, width="stretch",
                         height=min(380, 38 * (min(len(refine), LIMIT) + 1) + 4))
            st.page_link(nav.page("keyword_refine"), label="파워링크 키워드 정제에서 열기 ›")

    st.markdown(f'<div class="am-foot">표는 각 최대 {LIMIT}개까지 표시합니다. 검색은 대소문자를 구분하지 않고, 이름에 검색어가 들어간 항목을 찾습니다.</div>',
                unsafe_allow_html=True)
