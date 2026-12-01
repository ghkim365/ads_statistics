# -*- coding: utf-8 -*-
"""
views/sales.py — 매출 분석 (시안: renewal/13th_매출 분석)
+ 기존 '📈 성과 분석 대시보드' 탭의 일별 광고비·클릭 추이, 캠페인별 지출 점유율을 옮겼다.

광고 데이터로 만들 수 있는 카드만 실데이터로 그리고, 카페24 주문 데이터가 필요한 카드
(쇼핑몰 실제 매출은 카페24 애널리틱스 유입 채널별 매출로 표시 · 결제수단·연령·지역은 API가 구분해 주지 않음)
"""

import pandas as pd
import streamlit as st

from core import cafe24
from core.data import by_period, summarize
from ui import charts, nav
from ui.components import apply_filters, card, empty_state, filter_bar, kpi_row, page_title, summary_table

PINK = "#E07ACF"


def _won(v):
    return f"{v:,.0f}"


def render():
    data = nav.data()
    f = filter_bar(data, export_name="sales")
    cur_df, prev_df, _ = apply_filters(data, f)
    page_title("매출 분석", "광고 전환 매출 기준 · 카페24 전체 주문 매출과 다를 수 있음")

    if cur_df.empty:
        empty_state("선택한 조건의 광고 데이터가 없습니다", "기간·매체·캠페인 필터를 바꿔 보세요.")
        return

    s = summarize(cur_df)
    kpi_row([
        dict(label="총 전환 매출", value=_won(s["전환매출액"]), unit="원", sub=f"전환 {s['전환수']:,.0f}건 · {f.period_txt}"),
        dict(label="클릭당 매출", value=_won(s["전환매출액"] / s["클릭수"]) if s["클릭수"] else "-", unit="원",
             sub=f"광고 클릭 {s['클릭수']:,.0f}회 기준"),
        dict(label="전환당 매출", value=_won(s["전환매출액"] / s["전환수"]) if s["전환수"] else "-", unit="원",
             sub="평균 객단가(광고 전환 기준)"),
        dict(label="ROAS", value=f"{s['ROAS']:,.0f}", unit="%", sub=f"광고비 {s['광고비(원)']:,.0f}원"),
    ], white=True)
    st.write("")

    d, unit = by_period(cur_df, ["전환매출액", "전환수", "광고비(원)", "클릭수"], f.days)
    recent = d.sort_values("날짜", ascending=False).head(3)

    # ── 1행: 매출 종합 / 1인당 매출 ──
    c1, c2 = st.columns(2)
    with c1, card("sales_total", "매출 종합 분석", f"{unit} 전환 매출과 전환 수"):
        charts.show(charts.combo_chart(d["날짜"], d["전환매출액"], [("전환 수", d["전환수"], PINK)],
                                       bar_name="전환 매출", bar_unit="원", line_unit="건", height=290),
                    key="sales_c1")
        summary_table(pd.DataFrame({"날짜": recent["날짜"].dt.strftime("%Y-%m-%d"),
                                    "전환 매출": recent["전환매출액"].map(lambda v: f"{v:,.0f}원"),
                                    "전환 수": recent["전환수"].map(lambda v: f"{v:,.0f}건")}))
    with c2, card("sales_per", "1인당 매출 분석", "전환 1건·클릭 1회가 만든 매출"):
        per_conv = (d["전환매출액"] / d["전환수"]).where(d["전환수"] > 0, 0)
        per_clk = (d["전환매출액"] / d["클릭수"]).where(d["클릭수"] > 0, 0)
        charts.show(charts.combo_chart(d["날짜"], per_conv, [("클릭당 매출", per_clk, PINK)],
                                       bar_name="전환당 매출", bar_unit="원", line_unit="원", height=290),
                    key="sales_c3")
        r_pc = per_conv.loc[recent.index]
        r_pk = per_clk.loc[recent.index]
        summary_table(pd.DataFrame({"날짜": recent["날짜"].dt.strftime("%Y-%m-%d"),
                                    "전환당 매출": r_pc.map(lambda v: f"{v:,.0f}원"),
                                    "클릭당 매출": r_pk.map(lambda v: f"{v:,.0f}원")}))

    # ── 2행: 광고비·클릭 추이 / 캠페인별 광고비 비중 (기존 성과 분석 탭) ──
    c3, c4 = st.columns(2)
    with c3, card("sales_cost", "광고비·클릭 추이", f"{unit} 광고비(막대)와 클릭수(선)"):
        charts.show(charts.combo_chart(d["날짜"], d["광고비(원)"], [("클릭수", d["클릭수"], charts.LINE)],
                                       bar_name="광고비", bar_unit="원", line_unit="회", height=290,
                                       bar_color=charts.BAR), key="sales_cost")
        summary_table(pd.DataFrame({"날짜": recent["날짜"].dt.strftime("%Y-%m-%d"),
                                    "광고비": recent["광고비(원)"].map(lambda v: f"{v:,.0f}원"),
                                    "클릭수": recent["클릭수"].map(lambda v: f"{v:,.0f}회"),
                                    "CPC": (recent["광고비(원)"] / recent["클릭수"].where(recent["클릭수"] > 0))
                                    .map(lambda v: "-" if pd.isna(v) else f"{v:,.0f}원")}))

    camp = cur_df.groupby(["캠페인명", "매체"], as_index=False)[["광고비(원)", "전환매출액", "전환수"]].sum()
    camp["표시"] = camp["캠페인명"] + camp["매체"].map({"네이버 광고": " (네이버)", "구글 광고": " (구글)"}).fillna("")
    with c4, card("sales_share", "캠페인별 광고비 비중", f"광고비가 쓰인 캠페인 {int((camp['광고비(원)'] > 0).sum())}개"):
        sh = camp[camp["광고비(원)"] > 0].sort_values("광고비(원)", ascending=False)
        if sh.empty:
            empty_state("광고비가 쓰인 캠페인이 없습니다", "")
        else:
            top = sh.head(5)
            labels, values = top["표시"].tolist(), top["광고비(원)"].tolist()
            if len(sh) > 5:
                labels.append("기타")
                values.append(sh["광고비(원)"].iloc[5:].sum())
            charts.show(charts.donut_chart(labels, values, height=290), key="sales_donut")
            tot = sh["광고비(원)"].sum()
            summary_table(pd.DataFrame({"캠페인": sh["표시"].head(3),
                                        "광고비": sh["광고비(원)"].head(3).map(lambda v: f"{v:,.0f}원"),
                                        "비중": (sh["광고비(원)"].head(3) / tot * 100).map(lambda v: f"{v:.1f}%")}))

    # ── 3행: 캠페인별 전환 매출 / 카페24 데이터가 필요한 카드 ──
    c5, c6 = st.columns(2)
    with c5, card("sales_camp", "캠페인별 전환 매출", "전환 매출 상위 8개 캠페인"):
        rv = camp[camp["전환매출액"] > 0].nlargest(8, "전환매출액")
        if rv.empty:
            empty_state("이 기간에 전환 매출이 난 캠페인이 없습니다", "")
        else:
            charts.show(charts.hbar_chart(rv["표시"], rv["전환매출액"], fmt=lambda v: f"{v / 10000:,.0f}만원"),
                        key="sales_hbar")
            rv3 = rv.head(3)
            summary_table(pd.DataFrame({"캠페인": rv3["표시"],
                                        "전환 매출": rv3["전환매출액"].map(lambda v: f"{v:,.0f}원"),
                                        "ROAS": (rv3["전환매출액"] / rv3["광고비(원)"].where(rv3["광고비(원)"] > 0) * 100)
                                        .map(lambda v: "-" if pd.isna(v) else f"{v:,.0f}%")}))
    with c6, card("sales_cafe24", "쇼핑몰 실제 매출 · 유입 채널별", f"카페24 애널리틱스 · {f.period_txt}"):
        ds, err = cafe24.frame("visitpaths/domainsales", f.start, f.end, num=["order_count", "order_amount"])
        if err:
            empty_state("카페24 데이터를 불러오지 못했습니다", err)
        elif ds.empty:
            empty_state("이 기간에 쇼핑몰 주문이 없습니다", "")
        else:
            g = (ds.assign(채널=ds["domain"].map(cafe24.engine_of)).groupby("채널", as_index=False)
                 [["order_count", "order_amount"]].sum().sort_values("order_amount", ascending=False))
            tot = g["order_amount"].sum()
            st.markdown(f'<div class="am-foot" style="margin:0 0 6px">쇼핑몰 실제 매출 <b>{tot:,.0f}원</b> '
                        f'({g["order_count"].sum():,.0f}건) · 왼쪽 광고 매출은 광고 매체 집계라 기준이 다릅니다.</div>',
                        unsafe_allow_html=True)
            charts.show(charts.hbar_chart(g["채널"], g["order_amount"], fmt=lambda v: f"{v / 10000:,.0f}만원"), key="sales_ch")
            summary_table(pd.DataFrame({"유입 채널": g["채널"], "주문": g["order_count"].map(lambda v: f"{v:,.0f}건"),
                                        "매출": g["order_amount"].map(lambda v: f"{v:,.0f}원"),
                                        "비중": (g["order_amount"] / tot * 100).map(lambda v: f"{v:.1f}%")}))
        st.markdown('<div class="am-foot">구글·네이버는 광고와 일반 검색을 합친 값입니다. 구매 단계(상품 상세 → 장바구니 → 주문서 → '
                    '주문 완료)는 \'이동 경로 분석\'에서 볼 수 있습니다. 결제수단·연령·지역별 매출은 카페24 애널리틱스 API가 '
                    '구분해 주지 않습니다.</div>', unsafe_allow_html=True)
