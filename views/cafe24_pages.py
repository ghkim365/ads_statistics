# -*- coding: utf-8 -*-
"""
views/cafe24_pages.py — 카페24 데이터 페이지 7종 (시안: renewal/14th~20th)
유입 · 방문자 · 구매자 · 상품 · 상품분류 · 이동 경로 · 체류

데이터 원칙 (2026-12-01 카페24 애널리틱스 API 재연결 후)
- 카페24 값은 애널리틱스 API(core.cafe24.frame)로 위쪽 기간 필터에 맞춰 실시간 조회한다(10분 캐시).
- API가 제공하지 않는 항목(체류시간, 연령·지역, 카페24 상품분류별 집계)은 만들지 않고 그렇게 적는다.
- 광고 쪽 실데이터(구글 시트·쇼핑 시트·상품 페이지 점검 CSV)로 보완할 수 있는 카드는 그대로 둔다.
- 예전 캡처 스냅샷(data/cafe24_snapshot_*.json)은 더 이상 화면에 쓰지 않는다.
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
def _period():
    """위쪽 기간 필터 → (Filters, 시작, 끝)"""
    data = nav.data()
    f = filter_bar(data, export_name="cafe24")
    return data, f


def _src(f, extra=""):
    return f"카페24 애널리틱스 · {f.period_txt}" + (f" · {extra}" if extra else "")


def _err(err):
    if err:
        info_banner(f"카페24 데이터를 일부 불러오지 못했습니다: {err}")


def _won(v):
    return f"{v / 10000:,.0f}만원" if abs(v) >= 10000 else f"{v:,.0f}원"


@st.cache_data(ttl=600, show_spinner=False)
def _shop():
    service = get_sheets_service()
    if not service:
        return pd.DataFrame(), ""
    try:
        return shop.load_shop_ads(service)
    except Exception:
        return pd.DataFrame(), ""


def _no_api(key, title, why):
    with card(key, title, "카페24 애널리틱스 API 미제공"):
        empty_state("API로 받을 수 없는 항목", why)


# ─────────────────────────────────────────────
# 14. 유입 분석
# ─────────────────────────────────────────────
def inflow():
    data, f = _period()
    cur_df, _, kw = apply_filters(data, f)
    page_title("유입 분석", "검색·사이트 유입은 카페24 애널리틱스 · 광고 유입은 광고 매체 데이터")
    dv, e1 = cafe24.frame("visitpaths/domains", f.start, f.end, num=["visit_count"])
    ds, e2 = cafe24.frame("visitpaths/domainsales", f.start, f.end, num=["order_count", "order_amount"])
    kv, e3 = cafe24.frame("visitpaths/keywords", f.start, f.end, num=["visit_count"])
    ks, e4 = cafe24.frame("visitpaths/keywordsales", f.start, f.end, num=["order_count", "order_amount"])
    _err(e1 or e2 or e3 or e4)

    if not dv.empty:
        dv["채널"] = dv["domain"].map(cafe24.engine_of)
        eng = dv.groupby("채널", as_index=False)["visit_count"].sum()
        if not ds.empty:
            ds["채널"] = ds["domain"].map(cafe24.engine_of)
            eng = eng.merge(ds.groupby("채널", as_index=False)[["order_count", "order_amount"]].sum(), on="채널", how="left")
        eng = eng.fillna(0).sort_values("visit_count", ascending=False)
        tot_v = eng["visit_count"].sum()
        search = eng[eng["채널"].isin(["구글", "네이버", "다음·카카오", "빙"])]
        kpi_row([dict(label="전체 유입(방문)", value=f"{tot_v:,.0f}", unit="회", sub=_src(f)),
                 dict(label="검색엔진 유입", value=f"{search['visit_count'].sum():,.0f}", unit="회",
                      sub=f"전체의 {search['visit_count'].sum() / tot_v * 100:.0f}%" if tot_v else ""),
                 dict(label="유입 경유 주문", value=f"{eng.get('order_count', pd.Series([0])).sum():,.0f}", unit="건"),
                 dict(label="유입 경유 매출", value=f"{eng.get('order_amount', pd.Series([0])).sum() / 10000:,.0f}", unit="만원")])
        st.write("")
        c1, c2 = st.columns(2)
        with c1, card("in_eng", "검색엔진 · 채널별 유입", _src(f, "도메인을 채널로 묶음")):
            charts.show(charts.hbar_chart(eng["채널"], eng["visit_count"], fmt=lambda v: f"{v:,.0f}회"), key="in_eng")
            if "order_count" in eng:
                summary_table(pd.DataFrame({"채널": eng["채널"], "방문": eng["visit_count"].map(lambda v: f"{v:,.0f}회"),
                                            "주문": eng["order_count"].map(lambda v: f"{v:,.0f}건"),
                                            "매출": eng["order_amount"].map(_won)}))
        with c2, card("in_kw", "검색어 유입 TOP10", _src(f)):
            if kv.empty:
                empty_state("검색어 유입 없음", "")
            else:
                t = kv.nlargest(10, "visit_count")
                charts.show(charts.hbar_chart(t["keyword"], t["visit_count"], fmt=lambda v: f"{v:,.0f}회"), key="in_kw")
                if not ks.empty:
                    tk = ks.nlargest(5, "order_amount")
                    summary_table(pd.DataFrame({"매출 상위 검색어": tk["keyword"],
                                                "주문": tk["order_count"].map(lambda v: f"{v:,.0f}건"),
                                                "매출": tk["order_amount"].map(_won)}))
        with card("in_domain", "유입 도메인 상세", _src(f, "방문이 많은 순")):
            t = dv.merge(ds[["domain", "order_count", "order_amount"]] if not ds.empty else
                         pd.DataFrame(columns=["domain", "order_count", "order_amount"]), on="domain", how="left").fillna(0)
            t = t.sort_values("visit_count", ascending=False).head(30)
            st.dataframe(t.rename(columns={"domain": "도메인", "visit_count": "방문", "order_count": "주문",
                                           "order_amount": "매출(원)"}), hide_index=True, width="stretch", height=320,
                         column_config={"방문": NUM(format="localized"), "주문": NUM(format="%d건"),
                                        "매출(원)": NUM(format="localized")})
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


# ─────────────────────────────────────────────
# 15. 방문자 분석
# ─────────────────────────────────────────────
def visitors():
    data, f = _period()
    page_title("방문자 분석", "카페24 애널리틱스 · 위쪽 기간 필터 적용")
    v, e1 = cafe24.frame("visitors/view", f.start, f.end, num=["visit_count", "first_visit_count", "re_visit_count"])
    u, e2 = cafe24.frame("visitors/unique", f.start, f.end, num=["unique_visit_count"])
    pv, e3 = cafe24.frame("visitors/pageview", f.start, f.end, num=["page_view"])
    _err(e1 or e2 or e3)
    if v.empty:
        empty_state("방문 데이터 없음", "선택한 기간에 카페24 방문 데이터가 없습니다.")
        return
    v["날짜"] = pd.to_datetime(v["date"].str.slice(0, 10))
    d = v.merge(u.assign(날짜=pd.to_datetime(u["date"].str.slice(0, 10)))[["날짜", "unique_visit_count"]] if not u.empty else
                pd.DataFrame(columns=["날짜", "unique_visit_count"]), on="날짜", how="left")
    if not pv.empty:
        d = d.merge(pv.assign(날짜=pd.to_datetime(pv["date"].str.slice(0, 10)))[["날짜", "page_view"]], on="날짜", how="left")
    d = d.fillna(0).sort_values("날짜")
    tv, nv, rv = d["visit_count"].sum(), d["first_visit_count"].sum(), d["re_visit_count"].sum()
    tpv = d["page_view"].sum() if "page_view" in d else 0
    kpi_row([dict(label="총 방문", value=f"{tv:,.0f}", unit="회", sub=_src(f)),
             dict(label="신규 방문", value=f"{nv:,.0f}", unit="회", sub=f"{nv / tv * 100:.0f}%" if tv else ""),
             dict(label="재방문", value=f"{rv:,.0f}", unit="회", sub=f"{rv / tv * 100:.0f}%" if tv else ""),
             dict(label="일평균 순방문자", value=f"{d['unique_visit_count'].mean():,.0f}", unit="명"),
             dict(label="방문당 페이지뷰", value=f"{tpv / tv:,.1f}" if tv else "-", unit="쪽")])
    st.write("")
    c1, c2 = st.columns([1.6, 1])
    with c1, card("vi_daily", "일별 방문 추이", _src(f, "막대 = 방문, 선 = 순방문자")):
        charts.show(charts.combo_chart(d["날짜"], d["visit_count"], [("순방문자", d["unique_visit_count"], charts.PINK)],
                                       bar_name="방문", bar_unit="회", line_unit="명"), key="vi_daily")
    with c2, card("vi_split", "신규 · 재방문 비중", _src(f)):
        charts.show(charts.donut_chart(["신규 방문", "재방문"], [nv, rv], unit="회", height=280), key="vi_donut")
    with card("vi_table", "일별 방문 표", "날짜별 방문 · 신규 · 재방문 · 순방문자 · 페이지뷰"):
        t = d[["날짜", "visit_count", "first_visit_count", "re_visit_count", "unique_visit_count"] +
              (["page_view"] if "page_view" in d else [])].sort_values("날짜", ascending=False)
        st.dataframe(t.rename(columns={"visit_count": "방문", "first_visit_count": "신규", "re_visit_count": "재방문",
                                       "unique_visit_count": "순방문자", "page_view": "페이지뷰"}),
                     hide_index=True, width="stretch", height=300,
                     column_config={"날짜": st.column_config.DateColumn(format="YYYY-MM-DD")})


# ─────────────────────────────────────────────
# 16. 구매자 분석
# ─────────────────────────────────────────────
def buyers():
    data, f = _period()
    page_title("구매자 분석", "카페24 애널리틱스 + 쇼핑광고 가격대별 구매")
    m, e1 = cafe24.frame("members/sales", f.start, f.end,
                         num=["member_order_count", "member_order_amount", "nonmember_order_count", "nonmember_order_amount"])
    t, e2 = cafe24.frame("sales/times", f.start, f.end, num=["hour", "buyers_count", "order_count", "order_amount"])
    v, e3 = cafe24.frame("visitors/view", f.start, f.end, num=["visit_count"])
    _err(e1 or e2 or e3)
    if not m.empty:
        r = m.sum(numeric_only=True)
        mo, no_ = r.get("member_order_count", 0), r.get("nonmember_order_count", 0)
        ma, na = r.get("member_order_amount", 0), r.get("nonmember_order_amount", 0)
        buyers_n = t["buyers_count"].sum() if not t.empty else 0
        visits = v["visit_count"].sum() if not v.empty else 0
        kpi_row([dict(label="주문", value=f"{mo + no_:,.0f}", unit="건", sub=_src(f)),
                 dict(label="매출", value=f"{(ma + na) / 10000:,.0f}", unit="만원"),
                 dict(label="주문당 평균 금액", value=f"{(ma + na) / (mo + no_) / 10000:,.1f}" if mo + no_ else "-", unit="만원"),
                 dict(label="구매자", value=f"{buyers_n:,.0f}", unit="명"),
                 dict(label="방문 대비 구매자", value=f"{buyers_n / visits * 100:.2f}" if visits else "-", unit="%")])
        st.write("")
        c1, c2 = st.columns([1, 1.4])
        with c1, card("bu_member", "회원 · 비회원 매출", _src(f)):
            charts.show(charts.donut_chart(["회원", "비회원"], [ma, na], unit="원", height=280), key="bu_donut")
            summary_table(pd.DataFrame({"구분": ["회원", "비회원"], "주문": [f"{mo:,.0f}건", f"{no_:,.0f}건"],
                                        "매출": [_won(ma), _won(na)]}))
        with c2, card("bu_hour", "시간대별 주문", _src(f, "막대 = 주문, 선 = 매출(만원)")):
            if t.empty:
                empty_state("주문 없음", "")
            else:
                h = t.set_index("hour").reindex(range(24), fill_value=0).reset_index()
                charts.show(charts.combo_chart([f"{x}시" for x in h["hour"]], h["order_count"],
                                               [("매출(만원)", h["order_amount"] / 10000, charts.PINK)],
                                               bar_name="주문", bar_unit="건", line_unit="만원", x_is_date=False), key="bu_hour")
                top = h.nlargest(3, "order_count")
                st.markdown('<div class="am-foot">주문이 많은 시간: ' + ", ".join(f"{x}시({c:,.0f}건)" for x, c in
                            zip(top["hour"], top["order_count"])) + "</div>", unsafe_allow_html=True)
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


# ─────────────────────────────────────────────
# 17. 상품 분석
# ─────────────────────────────────────────────
def products():
    data, f = _period()
    page_title("상품 분석", "카페24 애널리틱스(판매·조회·장바구니) + 쇼핑광고·상품 페이지 점검")
    s, e1 = cafe24.frame("products/sales", f.start, f.end, num=["order_count", "order_product_count", "order_amount"])
    cv, e2 = cafe24.frame("carts/action", f.start, f.end, num=["count", "add_cart_count", "add_cart_rate"])
    _err(e1 or e2)
    if not s.empty or not cv.empty:
        kpi_row([dict(label="판매된 상품", value=f"{len(s):,}", unit="종", sub=_src(f)),
                 dict(label="판매 수량", value=f"{s['order_product_count'].sum():,.0f}" if not s.empty else "0", unit="개"),
                 dict(label="상품 매출", value=f"{s['order_amount'].sum() / 10000:,.0f}" if not s.empty else "0", unit="만원"),
                 dict(label="조회된 상품", value=f"{len(cv):,}", unit="종"),
                 dict(label="장바구니 담기", value=f"{cv['add_cart_count'].sum():,.0f}" if not cv.empty else "0", unit="회")])
        st.write("")
        c1, c2 = st.columns(2)
        with c1, card("pr_sale", "매출 높은 상품 TOP10", _src(f)):
            if s.empty:
                empty_state("판매 없음", "")
            else:
                t = s.nlargest(10, "order_amount")
                charts.show(charts.hbar_chart(t["product_name"].str.slice(0, 26), t["order_amount"], fmt=_won), key="pr_sale")
        with c2, card("pr_view", "많이 본 상품 TOP10", _src(f, "상품 상세 조회수")):
            if cv.empty:
                empty_state("조회 데이터 없음", "")
            else:
                t = cv.nlargest(10, "count")
                charts.show(charts.hbar_chart(t["product_name"].str.slice(0, 26), t["count"], fmt=lambda v: f"{v:,.0f}회"),
                            key="pr_view")
        with card("pr_cafe24", "상품별 조회 · 장바구니 · 판매", "조회는 많은데 판매가 없는 상품을 찾을 때 · 열 제목을 눌러 정렬"):
            t = cv.rename(columns={"count": "조회", "add_cart_count": "장바구니", "add_cart_rate": "담기율(%)"})
            if not s.empty:
                t = t.merge(s[["product_no", "order_count", "order_product_count", "order_amount"]], on="product_no", how="outer")
                t["product_name"] = t["product_name"].fillna(t["product_no"].map(dict(zip(s["product_no"], s["product_name"]))))
            t = t.fillna(0).rename(columns={"product_name": "상품명", "order_count": "주문", "order_product_count": "수량",
                                            "order_amount": "매출(원)"}).drop(columns=["product_no"], errors="ignore")
            st.dataframe(t.sort_values("조회", ascending=False), hide_index=True, width="stretch", height=360,
                         column_config={"조회": NUM(format="localized"), "장바구니": NUM(format="localized"),
                                        "주문": NUM(format="%d건"), "수량": NUM(format="localized"),
                                        "매출(원)": NUM(format="localized"), "담기율(%)": NUM(format="%.2f")})
    st.write("")
    df, period = _shop()
    audit, audit_date = shop.load_page_audit()
    if df.empty:
        return
    df = df.copy()
    if not audit.empty:
        df = df.merge(audit, on="소재ID", how="left").rename(columns={"판정": "페이지판정"})
        df["페이지판정"] = df["페이지판정"].fillna("점검 안 됨")
    p = df.groupby("상품명", as_index=False).agg(광고비=("광고비", "sum"), 클릭수=("클릭수", "sum"),
                                              구매=("구매완료수", "sum"), 구매매출=("구매매출", "sum"),
                                              상품가격=("상품가격", "max"))
    p["ROAS"] = (p["구매매출"] / p["광고비"] * 100).where(p["광고비"] > 0, 0)
    c3, c4 = st.columns(2)
    with c3, card("pr_rev", "광고 구매매출 높은 상품 TOP8", f"네이버 쇼핑광고 · {period}"):
        t = p[p["구매매출"] > 0].nlargest(8, "구매매출")
        if t.empty:
            empty_state("구매가 난 상품이 없습니다", "")
        else:
            charts.show(charts.hbar_chart(t["상품명"].str.slice(0, 26), t["구매매출"],
                                          fmt=lambda v: f"{v / 10000:,.0f}만원"), key="pr_rev")
    with c4, card("pr_waste", "광고비만 쓰고 구매 없는 상품 TOP8", f"네이버 쇼핑광고 · {period}"):
        t = p[(p["구매"] == 0) & (p["광고비"] > 0)].nlargest(8, "광고비")
        if t.empty:
            empty_state("해당 상품 없음", "")
        else:
            charts.show(charts.hbar_chart(t["상품명"].str.slice(0, 26), t["광고비"], color=charts.WARN,
                                          fmt=lambda v: f"{v:,.0f}원"), key="pr_waste")
    if "페이지판정" in df:
        with card("pr_audit", "광고 상품의 판매 상태", f"상품 페이지 점검 {audit_date} · 쇼핑광고 소재 기준"):
            s2 = df.groupby("페이지판정").agg(소재=("소재ID", "count"), 광고비=("광고비", "sum")).sort_values("소재", ascending=False)
            a1, a2 = st.columns([1, 1.2])
            with a1:
                charts.show(charts.donut_chart(s2.index.tolist(), s2["소재"].tolist(), unit="개", height=280), key="pr_donut")
            with a2:
                summary_table(pd.DataFrame({"판매 상태": s2.index, "소재": s2["소재"].map(lambda v: f"{v:,}개"),
                                            "광고비": s2["광고비"].map(lambda v: f"{v:,.0f}원")}))
    with card("pr_table", "상품별 광고 성과", "상품명 기준 합계 · 열 제목을 눌러 정렬"):
        st.dataframe(p.sort_values("광고비", ascending=False), hide_index=True, width="stretch", height=380,
                     column_config={"광고비": NUM("광고비(원)", format="localized"), "클릭수": NUM(format="localized"),
                                    "구매": NUM(format="%d건"), "구매매출": NUM("구매매출(원)", format="localized"),
                                    "상품가격": NUM("상품가격(원)", format="localized"), "ROAS": NUM("ROAS(%)", format="%.0f")})


# ─────────────────────────────────────────────
# 18. 상품분류 분석 (카페24 분류별 집계 API 없음 → 네이버 쇼핑 카테고리 기준)
# ─────────────────────────────────────────────
def categories():
    page_title("상품분류 분석", "네이버 쇼핑광고 카테고리별 성과")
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
    info_banner("카페24 애널리틱스 API에는 쇼핑몰 상품분류별 집계가 없어, 네이버 쇼핑 카테고리(예: 서재/사무용가구 > 책상 > "
                "일자형 책상)의 마지막 단계로 묶었습니다. 쇼핑몰 상품별 판매·조회는 '상품 분석'에서 볼 수 있습니다.")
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
# 19. 이동 경로 분석 (페이지별 조회 · 일별 페이지뷰 · 구매 단계 이동)
# ─────────────────────────────────────────────
# 상품 상세를 첫 단계로 둔다: 검색·광고로 상세 페이지에 바로 들어오는 방문이 많아 목록보다 상세가 더 많다
STEPS = [("상품 상세", "/product/detail.html"), ("장바구니", "/order/basket.html"),
         ("주문서 작성", "/order/orderform.html"), ("주문 완료", "/order/order_result.html")]


def flow():
    data, f = _period()
    page_title("이동 경로 분석", "카페24 애널리틱스 · 페이지별 조회와 구매 단계 이동")
    pg, e1 = cafe24.frame("pages/view", f.start, f.end, num=["count", "visit_count", "first_visit_count"])
    pv, e2 = cafe24.frame("visitors/pageview", f.start, f.end, num=["page_view"])
    _err(e1 or e2)
    if pg.empty:
        empty_state("페이지 데이터 없음", "선택한 기간에 카페24 페이지 조회 데이터가 없습니다.")
        return
    pg["페이지"] = pg["url"].map(cafe24.page_name)
    by = pg.groupby("페이지", as_index=False)[["count", "visit_count"]].sum().sort_values("count", ascending=False)
    kpi_row([dict(label="전체 페이지뷰", value=f"{pv['page_view'].sum():,.0f}" if not pv.empty else f"{pg['count'].sum():,.0f}",
                  unit="회", sub=_src(f)),
             dict(label="조회된 페이지", value=f"{len(pg):,}", unit="개"),
             dict(label="가장 많이 본 페이지", value=f'<span style="font-size:15px">{esc(by.iloc[0]["페이지"])}</span>', unit="")])
    st.write("")
    c1, c2 = st.columns(2)
    with c1, card("fl_menu", "많이 본 페이지 TOP10", _src(f, "페이지 조회수")):
        t = by.head(10)
        charts.show(charts.hbar_chart(t["페이지"], t["count"], fmt=lambda v: f"{v:,.0f}회"), key="fl_menu")
    with c2, card("fl_steps", "구매 단계별 방문", _src(f, "각 단계 페이지를 본 방문 수")):
        cnt = {u: pg.loc[pg["url"].str.split("?").str[0] == u, "visit_count"].sum() for _, u in STEPS}
        steps = [(name, cnt[u]) for name, u in STEPS]
        if sum(c for _, c in steps):
            charts.show(charts.funnel_chart(steps), key="fl_funnel")
            st.markdown('<div class="am-foot">상품 상세 → 장바구니 → 주문서 → 주문 완료 페이지를 본 방문 수이며, 퍼센트는 상품 상세 대비입니다. '
                        '같은 방문이 여러 단계를 거쳤는지는 API에서 알 수 없어 단계별 방문 수로 비교합니다.</div>',
                        unsafe_allow_html=True)
        else:
            empty_state("단계 페이지 조회 없음", "")
    if not pv.empty:
        with card("fl_daily", "일별 페이지뷰", _src(f)):
            pv["날짜"] = pd.to_datetime(pv["date"].str.slice(0, 10))
            pv = pv.sort_values("날짜")
            charts.show(charts.combo_chart(pv["날짜"], pv["page_view"], [], bar_name="페이지뷰", bar_unit="회"), key="fl_daily")
    with card("fl_table", "페이지별 조회 상세", "주소(URL) 기준 · 열 제목을 눌러 정렬"):
        st.dataframe(pg[["페이지", "url", "count", "visit_count"]].sort_values("count", ascending=False)
                     .rename(columns={"url": "주소", "count": "조회", "visit_count": "방문"}),
                     hide_index=True, width="stretch", height=360,
                     column_config={"조회": NUM(format="localized"), "방문": NUM(format="localized")})


# ─────────────────────────────────────────────
# 20. 체류 분석 (카페24 애널리틱스 API가 체류시간을 제공하지 않음)
# ─────────────────────────────────────────────
def dwell():
    page_title("체류 분석", "카페24 애널리틱스 API 미제공 항목")
    info_banner("카페24 애널리틱스 API는 체류시간 데이터를 제공하지 않습니다. 체류시간은 카페24 관리자 › 애널리틱스 › 체류 분석 "
                "화면에서 확인할 수 있습니다. 방문 대비 페이지뷰(방문 깊이)는 '방문자 분석', 페이지별 조회는 '이동 경로 분석'에서 볼 수 있습니다.")
    _no_api("dw_site", "사이트 · 페이지별 체류시간", "체류시간 API가 없어 대시보드에서 계산할 수 없습니다.")
