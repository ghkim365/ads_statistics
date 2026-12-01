# -*- coding: utf-8 -*-
"""
views/shopping.py — 네이버 쇼핑 효율 (기존 '🛒 네이버 쇼핑 효율' 탭을 새 디자인으로 옮김)

데이터·계산은 shopping_efficiency_tab.py의 함수를 그대로 쓴다
(load_shop_ads, load_page_audit, build_bid_plan, _group_verdict, _price_band 및 기준 상수).
쇼핑 시트(naver_shop_category)는 수집기가 정한 조회기간 합계라서 상단 기간 필터와 연결되지 않는다.
"""

import pandas as pd
import streamlit as st

import shopping_efficiency_tab as shop
from core.data import get_sheets_service
from ui import charts, nav
from ui.components import card, empty_state, info_banner, kpi_row, page_title

NUM = st.column_config.NumberColumn


def render():
    page_title("쇼핑 효율", "네이버 쇼핑검색 광고 · 퍼시스_쇼핑_신규")

    service = get_sheets_service()
    if not service:
        empty_state("구글 인증 파일 없음", "credentials 폴더의 서비스 계정 파일을 찾지 못해 쇼핑 데이터를 불러올 수 없습니다.")
        return
    try:
        df, period = shop.load_shop_ads(service)
    except Exception as e:
        empty_state("쇼핑 데이터를 불러오지 못했습니다", f"{shop.SHOP_TAB} 탭: {e}")
        return
    if df.empty:
        empty_state("데이터 연결 필요", f"'{shop.SHOP_TAB}' 탭이 비어 있습니다. naver_shopping_collector.py로 먼저 수집해 주세요.")
        return

    info_banner(f"조회기간 {period or '미표시'} · 소재 {len(df):,}개 · 광고그룹 {df['광고그룹'].nunique()}개 · "
                + (f"출처: 구글 시트 ads_naver_mas_data › {shop.SHOP_TAB} " if nav.is_admin() else "")
                + "(수집된 조회기간 기준이라 상단 기간 필터와 무관)")

    # ── KPI ──
    cost, clk, imp = df["광고비"].sum(), df["클릭수"].sum(), df["노출수"].sum()
    pur, pamt = df["구매완료수"].sum(), df["구매매출"].sum()
    with card("shop_kpi", "쇼핑광고 성과 요약", "구매완료 기준 (네이버 '총 전환수'에는 구매가 아닌 행동이 섞여 있음)"):
        kpi_row([
            dict(label="광고비", value=f"{cost:,.0f}", unit="원", sub=f"평균 CPC {cost / max(clk, 1):,.0f}원"),
            dict(label="구매완료", value=f"{pur:,.0f}", unit="건"),
            dict(label="구매매출", value=f"{pamt / 10000:,.0f}", unit="만원"),
            dict(label="ROAS (구매 기준)", value=f"{pamt / max(cost, 1) * 100:,.0f}", unit="%"),
            dict(label="구매 1건당 광고비", value=f"{cost / max(pur, 1):,.0f}", unit="원"),
            dict(label="클릭→구매율", value=f"{pur / max(clk, 1) * 100:.2f}", unit="%",
                 sub=f"클릭률 {clk / max(imp, 1) * 100:.2f}%"),
        ])
        over = int((df["총전환수"] > df["클릭수"]).sum())
        st.markdown(f'<div class="am-foot">네이버 \'총 전환수\'({df["총전환수"].sum():,.0f}건)에는 구매가 아닌 행동이 섞여 있습니다'
                    f'(클릭보다 전환이 많은 소재 {over}개). 구매매출에는 광고 클릭 후 다른 상품 구매나 대량 주문이 포함될 수 있습니다.</div>',
                    unsafe_allow_html=True)

    # ── 상품 페이지 점검 ──
    audit, audit_date = shop.load_page_audit()
    if audit.empty:
        df["페이지판정"] = ""
        info_banner("상품 페이지 점검 결과가 없습니다. python product_page_audit.py 를 실행하면 품절·단종 상품 광고를 함께 보여 줍니다.")
    else:
        df = df.merge(audit, on="소재ID", how="left").rename(columns={"판정": "페이지판정"})
        df["페이지판정"] = df["페이지판정"].fillna("")
        live = df["상태"] == "운영 가능"
        sold = df[live & df["페이지판정"].isin(["품절", "단종/삭제"])]
        part = df[live & (df["페이지판정"] == "옵션 일부 판매중지")]
        with card("shop_audit", "상품 페이지 점검", f"점검일 {audit_date} · 광고는 켜져 있는데 쇼핑몰에서 살 수 없는 상품"):
            kpi_row([
                dict(label="품절·단종인데 광고 중", value=f"{len(sold):,}", unit="개",
                     pill='<span class="am-pill bad">광고 끄기 권장</span>' if len(sold) else ""),
                dict(label="그 소재의 광고비", value=f"{sold['광고비'].sum():,.0f}", unit="원",
                     sub=f"클릭 {sold['클릭수'].sum():,.0f}회 · 구매 {sold['구매완료수'].sum():,.0f}건"),
                dict(label="옵션 일부 판매중지 (광고 중)", value=f"{len(part):,}", unit="개",
                     sub=f"광고비 {part['광고비'].sum():,.0f}원"),
            ])
            if len(sold):
                sv = sold.sort_values("광고비", ascending=False)
                scols = ["상품명", "광고그룹", "페이지판정", "클릭수", "광고비", "구매완료수", "입찰가", "소재ID", "상품URL"]
                st.dataframe(sv[scols], hide_index=True, width="stretch", height=260, column_config={
                    "페이지판정": "판정", "광고비": NUM("광고비(원)", format="localized"),
                    "입찰가": NUM("입찰가(원)", format="localized"),
                    "상품URL": st.column_config.LinkColumn("상품 페이지", display_text="열기")})
                st.download_button(f"광고 끌 소재 목록 CSV ({len(sv)}건)", sv[scols].to_csv(index=False).encode("utf-8-sig"),
                                   file_name=f"naver_shop_soldout_ads_{audit_date}.csv", mime="text/csv",
                                   key="shop_soldout_csv")
            with st.expander(f"옵션 일부 판매중지 소재 {len(part):,}개 (광고비 큰 순)"):
                pv = part.sort_values("광고비", ascending=False)
                st.dataframe(pv[["상품명", "광고그룹", "판매중지 옵션", "클릭수", "광고비", "구매완료수", "상품URL"]],
                             hide_index=True, width="stretch", height=300, column_config={
                                 "판매중지 옵션": st.column_config.TextColumn("판매중지 옵션(중지/전체)"),
                                 "광고비": NUM("광고비(원)", format="localized"),
                                 "상품URL": st.column_config.LinkColumn("상품 페이지", display_text="열기")})
            st.markdown('<div class="am-foot">' + ('점검을 새로 하려면 python product_page_audit.py (약 30분). '
                        if nav.is_admin() else '') +
                        '품절은 쇼핑몰 페이지에서 선택 가능한 옵션이 하나도 없는 상품입니다.</div>', unsafe_allow_html=True)

    # ── 견적형 설정 ──
    all_groups = sorted(df["광고그룹"].unique())
    with st.expander("견적형 그룹 직접 지정 (선택) · 기본값: 지정 없음"):
        st.caption("견적(게시판·네이버 메일·견적 사이트)으로 판매되는 건은 네이버 '구매완료'에 잡히지 않지만, "
                   "현재는 견적 건수 데이터가 없어 어떤 그룹이 견적형인지 객관적으로 나눌 수 없습니다. "
                   "견적 실적이 확인된 그룹만 직접 고르면, 구매 0건이어도 입찰가 하향을 보류하고 '견적 확인 필요'로 표시합니다.")
        q1, q2 = st.columns([4, 1])
        quote_groups = q1.multiselect("견적형 광고그룹", all_groups, default=[], key="shop_quote_groups",
                                      placeholder="지정 없음")
        quote_price = q2.number_input("이 가격 이상 상품도 견적형(원, 0=사용 안 함)", 0, 50_000_000,
                                      shop.QUOTE_PRICE_DEFAULT, 100_000, key="shop_quote_price")
    by_price = (df["상품가격"] >= quote_price) if quote_price > 0 else pd.Series(False, index=df.index)
    df["유형"] = (df["광고그룹"].isin(quote_groups) | by_price).map({True: "견적형", False: "일반"})

    # ── 광고그룹 집계 ──
    g = df.groupby("광고그룹", as_index=False)[["노출수", "클릭수", "광고비", "구매완료수", "구매매출"]].sum()
    g["유형"] = g["광고그룹"].isin(quote_groups).map({True: "견적형", False: "일반"})
    g["비용비중"] = g["광고비"] / max(cost, 1)
    g["CPC"] = (g["광고비"] / g["클릭수"]).where(g["클릭수"] > 0, 0).round()
    g["클릭률"] = (g["클릭수"] / g["노출수"] * 100).where(g["노출수"] > 0, 0)
    g["ROAS"] = (g["구매매출"] / g["광고비"] * 100).where(g["광고비"] > 0, 0)
    g["판정"] = g.apply(shop._group_verdict, axis=1)
    g = g.sort_values("광고비", ascending=False)

    zero = g[(g["구매완료수"] == 0) & (g["광고비"] > 0)]
    msg = (f"구매 0건 광고그룹 {len(zero)}개가 광고비의 {zero['광고비'].sum() / max(cost, 1):.1%}"
           f"({zero['광고비'].sum():,.0f}원)를 썼습니다. 견적 판매 건은 구매 지표에 잡히지 않으니, 입찰가 조정 전에 견적 문의 여부를 함께 확인하세요.")
    zq = zero[zero["유형"] == "견적형"]
    if len(zq):
        msg += f" (직접 지정한 견적형 그룹 {len(zq)}개: {zq['광고비'].sum():,.0f}원)"
    info_banner(msg)

    c1, c2 = st.columns([3, 2])
    with c1, card("shop_groups", "광고그룹별 광고비와 구매매출", "광고비 상위 15개 그룹 · 막대 색은 판정"):
        top = g.head(15)
        texts = [f"{c:,.0f}원 · ROAS {r:,.0f}%" if p else f"{c:,.0f}원 · 구매 0"
                 for c, r, p in zip(top["광고비"], top["ROAS"], top["구매완료수"])]
        charts.show(charts.hbar_chart(top["광고그룹"], top["광고비"], color=[shop.VERDICT_COLORS[v] for v in top["판정"]],
                                      texts=texts, height=520), key="shop_hbar")
        st.markdown('<div class="am-foot">판정: ' + " · ".join(
            f"<span style='color:{c}'>■</span> {v}" for v, c in shop.VERDICT_COLORS.items()) + "</div>",
            unsafe_allow_html=True)

    with c2, card("shop_price", "가격대별 광고비와 구매", "광고비 비중 대비 구매 비중"):
        df["가격대"] = df["상품가격"].apply(shop._price_band)
        order = [b[2] for b in shop.PRICE_BANDS]
        b = df.groupby("가격대")[["클릭수", "광고비", "구매완료수", "구매매출"]].sum().reindex(order).fillna(0)
        charts.show(charts.group_bar(order, [("광고비 비중", b["광고비"] / max(cost, 1) * 100, charts.BAR),
                                             ("구매 비중", b["구매완료수"] / max(pur, 1) * 100, charts.PINK)],
                                     ticksuffix="%"), key="shop_price")
        bt = pd.DataFrame({
            "가격대": order, "광고비": b["광고비"].values, "구매": b["구매완료수"].values,
            "클릭→구매율(%)": (b["구매완료수"] / b["클릭수"].where(b["클릭수"] > 0) * 100).fillna(0).values,
            "ROAS(%)": (b["구매매출"] / b["광고비"].where(b["광고비"] > 0) * 100).fillna(0).values})
        st.dataframe(bt, hide_index=True, width="stretch", column_config={
            "광고비": NUM("광고비(원)", format="localized"), "구매": NUM(format="%d건"),
            "클릭→구매율(%)": NUM(format="%.2f"), "ROAS(%)": NUM("ROAS(%)", format="localized")})

    # ── 광고그룹 효율표 ──
    with card("shop_table", "광고그룹 효율표",
              f"확대 검토 = 구매 있고 ROAS {shop.ROAS_EXPAND:,}% 이상 · 축소 검토 = 구매 0건이고 광고비 {shop.COST_REVIEW:,}원 이상"):
        fv1, fv2 = st.columns([3, 1])
        verdict_pick = fv1.multiselect("판정 필터", list(shop.VERDICT_COLORS), default=[], key="shop_verdict_filter",
                                       placeholder="전체 보기")
        type_pick = fv2.selectbox("유형", ["전체", "일반", "견적형"], key="shop_type_filter")
        gv = g[g["판정"].isin(verdict_pick)] if verdict_pick else g
        if type_pick != "전체":
            gv = gv[gv["유형"] == type_pick]
        st.dataframe(gv[["광고그룹", "유형", "판정", "광고비", "비용비중", "클릭수", "클릭률", "CPC", "구매완료수", "구매매출", "ROAS"]],
                     hide_index=True, width="stretch", height=420, column_config={
                         "광고비": NUM("광고비(원)", format="localized"),
                         "비용비중": st.column_config.ProgressColumn("비용 비중", format="percent", min_value=0,
                                                                    max_value=float(g["비용비중"].max() or 1)),
                         "클릭수": NUM("클릭수", format="localized"), "클릭률": NUM("클릭률(%)", format="%.2f"),
                         "CPC": NUM("평균 CPC(원)", format="localized"), "구매완료수": NUM("구매", format="%d건"),
                         "구매매출": NUM("구매매출(원)", format="localized"), "ROAS": NUM("ROAS(%)", format="localized")})

    # ── 입찰가 조정안 ──
    with card("shop_bid", "입찰가 조정안 (제안, 미적용)",
              "구매가 나는 소재는 유지하고, 구매 없이 클릭 비용만 쓰는 소재의 입찰가를 낮춥니다. 기준을 바꾸면 바로 다시 계산됩니다."):
        p = st.columns(5)
        clk_high = p[0].number_input("강한 하향 기준 클릭수", 5, 200, 20, 1, key="shop_clk_high")
        cut_high = p[1].slider("강한 하향률", 0.0, 0.7, 0.30, 0.05, key="shop_cut_high", format="%.2f")
        clk_mid = p[2].number_input("약한 하향 기준 클릭수", 1, 199, 10, 1, key="shop_clk_mid")
        cut_mid = p[3].slider("약한 하향률", 0.0, 0.7, 0.20, 0.05, key="shop_cut_mid", format="%.2f")
        min_bid = p[4].number_input("최저 입찰가(원)", 50, 500, 50, 10, key="shop_min_bid")
        if clk_mid >= clk_high:
            st.warning("약한 하향 기준 클릭수는 강한 하향 기준보다 작아야 합니다.")
            return

        plan = shop.build_bid_plan(df, cut_high, cut_mid, int(clk_high), int(clk_mid), df["유형"] == "견적형", min_bid)
        changed = plan[plan["제안입찰가"] < plan["입찰가"]]
        s = plan.groupby("조정안", as_index=False).agg(소재수=("소재ID", "count"), 광고비=("광고비", "sum"),
                                                    예상절감=("예상절감", "sum")).sort_values("광고비", ascending=False)
        s["비용비중"] = s["광고비"] / max(cost, 1) * 100
        kpi_row([
            dict(label="입찰가를 낮추는 소재", value=f"{len(changed):,}", unit="개"),
            dict(label="대상 소재 광고비", value=f"{changed['광고비'].sum():,.0f}", unit="원"),
            dict(label="예상 절감 (상한)", value=f"{changed['예상절감'].sum():,.0f}", unit="원",
                 sub="클릭 수가 그대로라고 가정한 최대치"),
        ])
        st.dataframe(s[["조정안", "소재수", "광고비", "비용비중", "예상절감"]], hide_index=True, width="stretch",
                     column_config={"광고비": NUM("광고비(원)", format="localized"),
                                    "비용비중": NUM("비용 비중(%)", format="%.1f"),
                                    "예상절감": NUM("예상 절감(상한, 원)", format="localized")})
        f1, f2 = st.columns(2)
        rule_pick = f1.multiselect("조정안 필터", sorted(changed["조정안"].unique()), default=[], key="shop_rule_filter",
                                   placeholder="입찰가를 낮추는 소재 전체")
        grp_pick = f2.multiselect("광고그룹 필터", g["광고그룹"].tolist(), default=[], key="shop_grp_filter",
                                  placeholder="전체 광고그룹")
        view = changed
        if rule_pick:
            view = view[view["조정안"].isin(rule_pick)]
        if grp_pick:
            view = view[view["광고그룹"].isin(grp_pick)]
        view = view.sort_values("광고비", ascending=False)
        cols = ["상품명", "광고그룹", "조정안", "클릭수", "광고비", "실제CPC", "입찰가", "제안입찰가", "예상절감", "상품가격", "소재ID"]
        st.dataframe(view[cols], hide_index=True, width="stretch", height=420, column_config={
            "광고비": NUM("광고비(원)", format="localized"), "실제CPC": NUM("실제 CPC(원)", format="localized"),
            "입찰가": NUM("현재 입찰가(원)", format="localized"), "제안입찰가": NUM("제안 입찰가(원)", format="localized"),
            "예상절감": NUM("예상 절감(원)", format="localized"), "상품가격": NUM("상품가격(원)", format="localized")})
        st.download_button(f"조정안 CSV 내려받기 ({len(view):,}건)", view[cols].to_csv(index=False).encode("utf-8-sig"),
                           file_name=f"naver_shop_bid_plan_{(period or 'period').replace(' ', '')}.csv", mime="text/csv",
                           key="shop_bid_csv")

    with st.expander("기준과 용어 설명"):
        st.markdown(f"""
- **구매완료 / 구매매출**: 네이버 쇼핑광고의 구매완료 전환수와 전환매출입니다. 판단은 이 값으로 합니다.
- **ROAS (구매 기준)**: 구매매출 ÷ 광고비 × 100.
- **광고그룹 판정**: 구매가 있고 ROAS {shop.ROAS_EXPAND:,}% 이상이면 '확대 검토', 구매가 있으나 그보다 낮으면 '유지·점검',
  구매 0건이고 광고비 {shop.COST_REVIEW:,}원 이상이면 '축소 검토', 그보다 적으면 '관찰'.
- **제안 입찰가**: max(최저 입찰가, min(현재 입찰가, 실제 CPC) × (1 − 하향률)), 10원 단위. 입찰가를 올리는 제안은 하지 않습니다.
- **견적형(직접 지정)**: 견적서 요청 게시판(board_no=1002)·네이버 메일 등 견적으로 판매되는 건은 네이버 '구매완료'에 잡히지 않습니다.
  견적 건수 데이터가 아직 없어 자동으로 나누지 않으며, '견적형 그룹 직접 지정'에서 고른 그룹(및 기준 가격 이상 상품)만 해당합니다.
- **조정 순서**: 중지·연동 오류 소재는 제외 → 구매가 난 소재는 유지 → 견적형이고 구매 0건이면 하향 보류
  → 클릭 수 기준에 따라 강한/약한 하향 → 나머지는 클릭이 적어 판단 보류(유지).
- **표본 주의**: 구매 건수가 적으면 소재 하나하나보다 광고그룹·가격대 단위로 판단하는 것이 안전합니다.
  기간을 늘리려면 `python naver_shopping_collector.py 시작일 종료일 --overwrite` 로 다시 수집하세요.
""")
