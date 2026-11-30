# -*- coding: utf-8 -*-
"""
views/cafe24_pages.py — 카페24 데이터 페이지 7종 (시안: renewal/14th~20th)
유입 · 방문자 · 구매자 · 상품 · 상품분류 · 이동 경로 · 체류

데이터 원칙
- 카페24 API 토큰이 만료돼 실시간 값이 없다 → 캡처 화면에서 옮긴 스냅샷(data/cafe24_snapshot_*.json)을
  '카페24 스냅샷'으로 표시하고, 조회 기간·출처를 함께 적는다. 상단 기간 필터와 연결하지 않는다.
- 캡처에서 숫자로 읽을 수 없는 그래프 값, 카페24 Premium 전용 항목은 만들지 않는다.
- 광고 쪽 실데이터(구글 시트·쇼핑 시트·상품 페이지 점검 CSV)로 보완할 수 있는 카드는 실데이터로 그린다.
"""

import pandas as pd
import streamlit as st

import shopping_efficiency_tab as shop
from core import cafe24
from core.data import campaign_summary, get_sheets_service
from ui import charts, nav
from ui.components import (apply_filters, card, empty_state, esc, filter_bar, info_banner, kpi_row, page_title,
                           summary_table)

NUM = st.column_config.NumberColumn


# ─────────────────────────────────────────────
# 공통 조각
# ─────────────────────────────────────────────
def _text_tiles(d: dict):
    """{라벨: 텍스트} → 흰 타일 (카페24 상단 하이라이트 카드 모양)"""
    if d:
        kpi_row([dict(label=k, value=f'<span style="font-size:15px">{esc(v)}</span>', unit="") for k, v in d.items()],
                white=True)


def _num_tiles(rows):
    """[[라벨, 값, 단위]]"""
    if rows:
        kpi_row([dict(label=l, value=f"{v:,.2f}" if isinstance(v, float) else f"{v:,}", unit=u) for l, v, u in rows],
                white=True)


def _rank_list_html(items):
    return '<div class="am-rows">' + "".join(
        f'<div class="am-row"><span class="n">{i}</span><span class="name">{esc(x)}</span></div>'
        for i, x in enumerate(items, 1)) + "</div>"


def _no_snapshot(title):
    ok = cafe24.notice(title)
    empty_state("데이터 연결 필요" if not ok else "화면 구현 예정", f"{title}에 쓸 카페24 데이터가 없습니다.")


@st.cache_data(ttl=600, show_spinner=False)
def _shop():
    service = get_sheets_service()
    if not service:
        return pd.DataFrame(), ""
    try:
        return shop.load_shop_ads(service)
    except Exception:
        return pd.DataFrame(), ""


def _need_cafe24(key, title, desc):
    with card(key, title, desc):
        ok = cafe24.token_status()["ok"]
        empty_state("데이터 연결 필요" if not ok else "화면 구현 예정",
                    "카페24 애널리틱스 API 재연결 후 표시합니다. 캡처에서 숫자로 읽을 수 없는 항목이라 스냅샷도 없습니다.")


# ─────────────────────────────────────────────
# 14. 유입 분석
# ─────────────────────────────────────────────
def inflow():
    data = nav.data()
    f = filter_bar(data, export_name="inflow")
    cur_df, _, kw = apply_filters(data, f)
    page_title("유입 분석", "검색 유입은 카페24 스냅샷 · 광고 유입은 구글 시트 실데이터")
    sec = cafe24.snapshot_section("inflow")
    if not sec:
        _no_snapshot("검색 유입 분석")
    else:
        _text_tiles(sec.get("highlights", {}))
        st.write("")
        c1, c2 = st.columns(2)
        with c1, card("in_eng", "검색엔진 유입 (카페24 스냅샷)", sec["period"]):
            e = sec.get("engines", [])
            charts.show(charts.hbar_chart([x[0] for x in e], [x[1] for x in e], fmt=lambda v: f"{v:,.0f}회"), key="in_eng")
            tot = sum(x[1] for x in e)
            summary_table(pd.DataFrame({"검색엔진": [x[0] for x in e[:5]], "유입수": [f"{x[1]:,}회" for x in e[:5]],
                                        "비중": [f"{x[1] / tot * 100:.1f}%" for x in e[:5]]}))
        with c2, card("in_kw", "검색어 유입 TOP5 (카페24 스냅샷)", sec["period"]):
            k = sec.get("keywords", [])
            charts.show(charts.hbar_chart([x[0] for x in k], [x[1] for x in k], fmt=lambda v: f"{v:,.0f}회"), key="in_kw")
            summary_table(pd.DataFrame({"검색어": [x[0] for x in k], "유입수": [f"{x[1]:,}회" for x in k]}))
        cafe24.premium_note(sec)

    st.write("")
    c3, c4 = st.columns(2)
    with c3, card("in_ad", "광고 유입 (클릭)", f"{f.period_txt} · 캠페인별 광고 클릭"):
        if cur_df.empty:
            empty_state("광고 데이터 없음", "")
        else:
            g = campaign_summary(cur_df)
            g = g[g["클릭수"] > 0].sort_values("클릭수", ascending=False).head(8)
            charts.show(charts.hbar_chart(g["표시"], g["클릭수"], fmt=lambda v: f"{v:,.0f}회"), key="in_adclk")
    with c4, card("in_adkw", "광고 키워드 클릭 TOP10", f"{f.period_txt} · 네이버 파워링크"):
        if kw is None or kw.empty:
            empty_state("키워드 데이터 없음", "키워드는 네이버만 수집합니다.")
        else:
            t = kw.groupby("키워드", as_index=False)[["클릭수", "광고비(원)"]].sum().nlargest(10, "클릭수")
            charts.show(charts.hbar_chart(t["키워드"], t["클릭수"], fmt=lambda v: f"{v:,.0f}회"), key="in_adkw")
    _need_cafe24("in_domain", "유입 도메인 · 봇 유입 분석", "어떤 사이트에서 들어왔는지, 봇으로 분리된 유입")


# ─────────────────────────────────────────────
# 15. 방문자 분석
# ─────────────────────────────────────────────
def visitors():
    page_title("방문자 분석", "카페24 스냅샷")
    sec = cafe24.snapshot_section("visitors")
    if not sec:
        _no_snapshot("방문자 분석")
        return
    k = {r[0]: r[1] for r in sec.get("kpis", [])}
    _num_tiles(sec.get("kpis", []))
    st.write("")
    total, new, ret = k.get("총 방문자수"), k.get("신규 방문자수"), k.get("재방문자 수")
    c1, c2 = st.columns(2)
    with c1, card("vi_split", "신규 · 재방문 비중 (카페24 스냅샷)", sec["period"]):
        if new is not None and ret is not None:
            charts.show(charts.donut_chart(["신규 방문자", "재방문자"], [new, ret], unit="명", height=280), key="vi_donut")
            summary_table(pd.DataFrame({"구분": ["신규 방문자", "재방문자"], "방문자": [f"{new:,}명", f"{ret:,}명"],
                                        "비중": [f"{new / (new + ret) * 100:.1f}%", f"{ret / (new + ret) * 100:.1f}%"]}))
            if total and total != new + ret:
                st.markdown(f'<div class="am-foot">총 방문자수 {total:,}명과 신규+재방문 합 {new + ret:,}명이 다릅니다 '
                            '(카페24 집계 기준 차이).</div>', unsafe_allow_html=True)
    with c2:
        _need_cafe24("vi_daily", "일별 방문자 추이", "전체 방문자수·순방문자 수의 일별 흐름 (막대 + 곡선)")
    _need_cafe24("vi_behavior", "방문 행태 분석 · 트래픽 분포", "방문 횟수, 요일·시간대별 트래픽")


# ─────────────────────────────────────────────
# 16. 구매자 분석
# ─────────────────────────────────────────────
def buyers():
    page_title("구매자 분석", "카페24 스냅샷 + 쇼핑광고 가격대별 구매(실데이터)")
    sec = cafe24.snapshot_section("buyers")
    if not sec:
        _no_snapshot("구매자 분석")
    else:
        k = {r[0]: r[1] for r in sec.get("kpis", [])}
        rows = list(sec.get("kpis", []))
        if k.get("방문자수") and k.get("구매자수") is not None:
            rows.append(["방문 대비 구매자 비율", round(k["구매자수"] / k["방문자수"] * 100, 2), "%"])
        _num_tiles(rows)
        st.write("")
        _text_tiles(sec.get("highlights", {}))
        cafe24.premium_note(sec)
    st.write("")
    df, period = _shop()
    with card("bu_price", "가격대별 구매 (네이버 쇼핑광고)", f"조회기간 {period} · 쇼핑광고 구매완료 기준 · 구매선호 가격대 참고용"):
        if df.empty:
            empty_state("쇼핑 데이터 없음", "")
        else:
            df = df.copy()
            df["가격대"] = df["상품가격"].apply(shop._price_band)
            order = [b[2] for b in shop.PRICE_BANDS]
            b = df.groupby("가격대")[["클릭수", "구매완료수", "구매매출"]].sum().reindex(order).fillna(0)
            charts.show(charts.combo_chart(order, b["구매완료수"], [("구매매출(만원)", b["구매매출"] / 10000, charts.PINK)],
                                           bar_name="구매 건수", bar_unit="건", line_unit="만원", x_is_date=False,
                                           bar_color=charts.BAR), key="bu_combo")
            top = b["구매완료수"].idxmax() if b["구매완료수"].sum() else None
            if top:
                st.markdown(f'<div class="am-foot">쇼핑광고 구매가 가장 많은 가격대: <b>{top}</b> '
                            f'({b.loc[top, "구매완료수"]:,.0f}건 / 전체 {b["구매완료수"].sum():,.0f}건)</div>',
                            unsafe_allow_html=True)
    _need_cafe24("bu_member", "구매 패턴 · 회원 분석", "첫 구매·재구매, 회원/비회원 구매 비중")


# ─────────────────────────────────────────────
# 17. 상품 분석
# ─────────────────────────────────────────────
def products():
    page_title("상품 분석", "카페24 스냅샷 + 쇼핑광고·상품 페이지 점검(실데이터)")
    sec = cafe24.snapshot_section("products")
    if sec:
        _text_tiles(sec.get("highlights", {}))
        cafe24.premium_note(sec)
    else:
        _no_snapshot("상품 분석")
    st.write("")
    df, period = _shop()
    audit, audit_date = shop.load_page_audit()
    if df.empty:
        empty_state("쇼핑 데이터 없음", "")
        return
    df = df.copy()
    if not audit.empty:
        df = df.merge(audit, on="소재ID", how="left").rename(columns={"판정": "페이지판정"})
        df["페이지판정"] = df["페이지판정"].fillna("점검 안 됨")
    p = df.groupby("상품명", as_index=False).agg(광고비=("광고비", "sum"), 클릭수=("클릭수", "sum"),
                                              구매=("구매완료수", "sum"), 구매매출=("구매매출", "sum"),
                                              상품가격=("상품가격", "max"))
    p["ROAS"] = (p["구매매출"] / p["광고비"] * 100).where(p["광고비"] > 0, 0)
    c1, c2 = st.columns(2)
    with c1, card("pr_rev", "광고 구매매출 높은 상품 TOP8", f"네이버 쇼핑광고 · {period}"):
        t = p[p["구매매출"] > 0].nlargest(8, "구매매출")
        if t.empty:
            empty_state("구매가 난 상품이 없습니다", "")
        else:
            charts.show(charts.hbar_chart(t["상품명"].str.slice(0, 26), t["구매매출"],
                                          fmt=lambda v: f"{v / 10000:,.0f}만원"), key="pr_rev")
    with c2, card("pr_waste", "광고비만 쓰고 구매 없는 상품 TOP8", f"네이버 쇼핑광고 · {period}"):
        t = p[(p["구매"] == 0) & (p["광고비"] > 0)].nlargest(8, "광고비")
        if t.empty:
            empty_state("해당 상품 없음", "")
        else:
            charts.show(charts.hbar_chart(t["상품명"].str.slice(0, 26), t["광고비"], color=charts.WARN,
                                          fmt=lambda v: f"{v:,.0f}원"), key="pr_waste")
    if "페이지판정" in df:
        with card("pr_audit", "광고 상품의 판매 상태", f"상품 페이지 점검 {audit_date} · 쇼핑광고 소재 기준"):
            s = df.groupby("페이지판정").agg(소재=("소재ID", "count"), 광고비=("광고비", "sum")).sort_values("소재", ascending=False)
            a1, a2 = st.columns([1, 1.2])
            with a1:
                charts.show(charts.donut_chart(s.index.tolist(), s["소재"].tolist(), unit="개", height=280), key="pr_donut")
            with a2:
                summary_table(pd.DataFrame({"판매 상태": s.index, "소재": s["소재"].map(lambda v: f"{v:,}개"),
                                            "광고비": s["광고비"].map(lambda v: f"{v:,.0f}원")}))
    with card("pr_table", "상품별 광고 성과", "상품명 기준 합계 · 열 제목을 눌러 정렬"):
        st.dataframe(p.sort_values("광고비", ascending=False), hide_index=True, width="stretch", height=380,
                     column_config={"광고비": NUM("광고비(원)", format="localized"), "클릭수": NUM(format="localized"),
                                    "구매": NUM(format="%d건"), "구매매출": NUM("구매매출(원)", format="localized"),
                                    "상품가격": NUM("상품가격(원)", format="localized"), "ROAS": NUM("ROAS(%)", format="%.0f")})


# ─────────────────────────────────────────────
# 18. 상품분류 분석
# ─────────────────────────────────────────────
def categories():
    page_title("상품분류 분석", "카페24 스냅샷 + 쇼핑광고 카테고리별 성과(실데이터)")
    sec = cafe24.snapshot_section("categories")
    if sec:
        _text_tiles(sec.get("highlights", {}))
        cafe24.premium_note(sec)
    else:
        _no_snapshot("상품분류 분석")
    st.write("")
    df, period = _shop()
    if df.empty:
        empty_state("쇼핑 데이터 없음", "")
        return
    df = df.copy()
    df["분류"] = df["카테고리"].str.split(">").str[-1].str.strip().replace("", "미분류")
    g = df.groupby("분류", as_index=False).agg(소재=("소재ID", "count"), 광고비=("광고비", "sum"),
                                             클릭수=("클릭수", "sum"), 구매=("구매완료수", "sum"),
                                             구매매출=("구매매출", "sum"))
    g["ROAS"] = (g["구매매출"] / g["광고비"] * 100).where(g["광고비"] > 0, 0)
    g["클릭→구매율"] = (g["구매"] / g["클릭수"] * 100).where(g["클릭수"] > 0, 0)
    info_banner("아래 분류는 네이버 쇼핑 카테고리(예: 서재/사무용가구 > 책상 > 일자형 책상)의 마지막 단계입니다. "
                "카페24 쇼핑몰의 상품분류(예: 퍼즐플러스)와 이름이 다릅니다.")
    c1, c2 = st.columns(2)
    with c1, card("ca_cost", "카테고리별 광고비 TOP10", f"네이버 쇼핑광고 · {period}"):
        t = g.nlargest(10, "광고비")
        charts.show(charts.hbar_chart(t["분류"], t["광고비"], fmt=lambda v: f"{v / 10000:,.1f}만원"), key="ca_cost")
    with c2, card("ca_rev", "카테고리별 구매매출 TOP10", f"네이버 쇼핑광고 · {period}"):
        t = g[g["구매매출"] > 0].nlargest(10, "구매매출")
        if t.empty:
            empty_state("구매가 난 카테고리가 없습니다", "")
        else:
            charts.show(charts.hbar_chart(t["분류"], t["구매매출"], color=charts.PINK,
                                          texts=[f"{v / 10000:,.0f}만원 · ROAS {r:,.0f}%" for v, r in zip(t["구매매출"], t["ROAS"])]),
                        key="ca_rev")
    with card("ca_table", "카테고리별 광고 성과", "소재 수·광고비·구매 합계"):
        st.dataframe(g.sort_values("광고비", ascending=False), hide_index=True, width="stretch", height=380,
                     column_config={"광고비": NUM("광고비(원)", format="localized"), "클릭수": NUM(format="localized"),
                                    "구매": NUM(format="%d건"), "구매매출": NUM("구매매출(원)", format="localized"),
                                    "ROAS": NUM("ROAS(%)", format="%.0f"), "클릭→구매율": NUM("클릭→구매율(%)", format="%.2f")})


# ─────────────────────────────────────────────
# 19. 이동 경로 분석
# ─────────────────────────────────────────────
def flow():
    page_title("이동 경로 분석", "카페24 스냅샷")
    sec = cafe24.snapshot_section("flow")
    if not sec:
        _no_snapshot("이동 경로 분석")
        return
    _num_tiles(sec.get("kpis", []))
    st.write("")
    _text_tiles(sec.get("highlights", {}))
    st.write("")
    c1, c2 = st.columns(2)
    with c1, card("fl_menu", "메뉴별 방문수 순위 (카페24 스냅샷)", f"{sec['period']} · 캡처에 수치가 없어 순위만 표시"):
        st.markdown(_rank_list_html(sec.get("menu_order", [])), unsafe_allow_html=True)
    with c2:
        _need_cafe24("fl_daily", "일별 페이지뷰", "전체 페이지뷰의 일별 흐름")
    _need_cafe24("fl_path", "이동 경로 추적", "시작 페이지 → 다음 페이지 → 이탈까지의 흐름")


# ─────────────────────────────────────────────
# 20. 체류 분석
# ─────────────────────────────────────────────
def dwell():
    page_title("체류 분석", "카페24 스냅샷")
    sec = cafe24.snapshot_section("dwell")
    if not sec:
        _no_snapshot("체류 분석")
        return
    _text_tiles(sec.get("highlights", {}))
    st.write("")
    k = {r[0]: r[1] for r in sec.get("kpis", [])}
    c1, c2 = st.columns(2)
    with c1, card("dw_site", "사이트 체류시간 (카페24 스냅샷)", sec["period"]):
        short = k.get("1분 미만 체류 비중")
        if short is not None:
            charts.show(charts.donut_chart(["1분 미만", "1분 이상"], [short, round(100 - short, 2)], unit="%",
                                           colors=[charts.WARN, charts.BAR], height=280), key="dw_donut")
            st.markdown(f'<div class="am-foot">방문 {k.get("체류 분석 방문 수", 0):,}회 중 {short:.2f}%가 1분 안에 나갔습니다. '
                        '캡처에서 1분 이상 구간별 비중은 숫자로 읽을 수 없어 하나로 묶었습니다.</div>', unsafe_allow_html=True)
    with c2, card("dw_menu", "메뉴별 체류시간 순위 (카페24 스냅샷)", f"{sec['period']} · 캡처에 수치가 없어 순위만 표시"):
        st.markdown(_rank_list_html(sec.get("menu_order", [])), unsafe_allow_html=True)
    _need_cafe24("dw_page", "페이지별 체류 · 채널별 체류 · 체류와 전환", "어느 페이지·유입 채널에서 오래 머물고 구매로 이어지는지")
