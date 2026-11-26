# -*- coding: utf-8 -*-
"""
shopping_efficiency_tab.py
==========================
대시보드 '🛒 네이버 쇼핑 효율' 탭.

데이터: 구글 시트 ads_naver_mas_data › naver_shop_category (naver_shopping_collector.py 가 적재)
        A~T 열 = 소재별 기간 합계, V1:W1 = 조회기간
판단 기준: 네이버 '총 전환수'에는 구매가 아닌 행동이 섞여 있어 '구매완료' 기준으로 봅니다.
"""

import glob
import os
import re

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

SHOP_SHEET_ID = "1_VktJZiaeF23MHR2erFPNeNS0A2CGTQxjMmsZngjQ0o"  # ads_naver_mas_data
SHOP_TAB = "naver_shop_category"

# 광고그룹 판정 기준 (구매 기준 ROAS)
ROAS_EXPAND = 1000      # 구매가 있고 ROAS가 이 이상이면 '확대 검토'
COST_REVIEW = 20000     # 구매 0건인데 광고비가 이 이상이면 '축소 검토'

PRICE_BANDS = [(0, 100_000, "10만 미만"), (100_000, 300_000, "10만~30만"), (300_000, 500_000, "30만~50만"),
               (500_000, 1_000_000, "50만~100만"), (1_000_000, 3_000_000, "100만~300만"),
               (3_000_000, float("inf"), "300만 이상")]

VERDICT_COLORS = {"확대 검토": "#16a34a", "유지·점검": "#2563eb", "견적 확인 필요": "#d97706",
                  "축소 검토": "#dc2626", "관찰": "#94a3b8", "노출·클릭 없음": "#cbd5e1"}

# 견적형: 기업 고객이 견적서 요청 게시판·네이버 메일로 진행하는 상품. 네이버 '구매완료'에 잡히지 않으므로
# 구매 0건만 보고 줄이지 않는다. 그룹 이름에 아래 말이 들어가면 기본으로 견적형 (화면에서 바꿀 수 있음).
QUOTE_GROUP_KEYWORDS = ["데스크", "회의테이블", "프리미엄", "프리미어"]
QUOTE_PRICE_DEFAULT = 1_000_000  # 이 가격 이상 상품도 견적형으로 본다


def _num(x):
    s = str(x).replace(",", "").replace("원", "").strip()
    try:
        return float(s)
    except ValueError:
        return 0.0


@st.cache_data(ttl=600)
def load_shop_ads(_service):
    """naver_shop_category 탭 → (DataFrame, 조회기간 문자열)"""
    values = _service.spreadsheets().values().get(
        spreadsheetId=SHOP_SHEET_ID, range=f"'{SHOP_TAB}'!A1:W").execute().get("values", [])
    if len(values) < 2:
        return pd.DataFrame(), ""
    head = values[0]
    period = head[22] if len(head) > 22 else ""
    rows = []
    for r in values[1:]:
        r = r + [""] * (20 - len(r))
        if not r[2].strip():
            continue
        parts = r[0].rsplit(",", 5)
        title, price, cat = (parts[0], _num(parts[1]), parts[2]) if len(parts) == 6 else (r[0], 0.0, "")
        rows.append({
            "상품명": title.strip(), "상품가격": price, "카테고리": cat.strip(), "상태": r[1].strip(),
            "소재ID": r[2].strip(), "입찰가": _num(r[4]), "노출수": _num(r[6]), "클릭수": _num(r[7]),
            "광고비": _num(r[10]), "총전환수": _num(r[11]), "구매완료수": _num(r[16]), "구매매출": _num(r[17]),
            "광고그룹": re.sub(r"\s+", " ", r[19].replace("광고그룹 :", "")).strip(),
        })
    return pd.DataFrame(rows), period


AUDIT_GLOB = os.path.join(os.path.dirname(os.path.abspath(__file__)), "analysis", "product_page_audit_*.csv")


@st.cache_data(ttl=600)
def load_page_audit():
    """product_page_audit.py 결과 중 가장 최근 파일 → (DataFrame, 점검일 'YYYY-MM-DD' 또는 '')"""
    files = sorted(glob.glob(AUDIT_GLOB))
    if not files:
        return pd.DataFrame(), ""
    a = pd.read_csv(files[-1], dtype={"product_no": str, "소재ID": str}, encoding="utf-8-sig").fillna("")
    d = re.search(r"(\d{8})", os.path.basename(files[-1])).group(1)
    return a[["소재ID", "판정", "판매중지 옵션", "상품URL"]], f"{d[:4]}-{d[4:6]}-{d[6:]}"


def _price_band(p):
    for lo, hi, label in PRICE_BANDS:
        if lo <= p < hi:
            return label
    return PRICE_BANDS[-1][2]


def _group_verdict(row):
    if row["광고비"] == 0:
        return "노출·클릭 없음"
    if row["구매완료수"] >= 1:
        return "확대 검토" if row["ROAS"] >= ROAS_EXPAND else "유지·점검"
    if row["유형"] == "견적형":
        return "견적 확인 필요"
    return "축소 검토" if row["광고비"] >= COST_REVIEW else "관찰"


def build_bid_plan(df, cut_high, cut_mid, clk_high, clk_mid, quote_mask, min_bid):
    """소재별 제안입찰가. 제안 = max(최저입찰가, min(현재 입찰가, 실제 CPC) × (1 − 하향률)), 10원 단위.
    quote_mask: 견적형 소재(견적형 그룹이거나 고가 상품). 구매 0건이어도 하향하지 않고 보류한다."""
    plan = df.copy()
    plan["실제CPC"] = (plan["광고비"] / plan["클릭수"]).where(plan["클릭수"] > 0, 0).round()
    base = plan[["입찰가", "실제CPC"]].where(plan[["입찰가", "실제CPC"]] > 0).min(axis=1).fillna(plan["입찰가"])

    def cut(rate):
        return ((base * (1 - rate) / 10).round() * 10).clip(lower=min_bid)

    active = plan["상태"] == "운영 가능"
    no_buy = plan["구매완료수"] == 0
    rules = [
        (~active, "제외(중지·연동 오류)", plan["입찰가"]),
        (active & plan.get("페이지판정", pd.Series("", index=plan.index)).isin(["품절", "단종/삭제"]),
         "품절·단종: 광고 끄기 권장", plan["입찰가"]),
        (active & ~no_buy, "유지(구매 발생)", plan["입찰가"]),
        (active & no_buy & quote_mask, "견적형: 하향 보류", plan["입찰가"]),
        (active & no_buy & (plan["클릭수"] >= clk_high), f"-{cut_high:.0%}(클릭 {clk_high}↑·구매0)", cut(cut_high)),
        (active & no_buy & (plan["클릭수"] >= clk_mid), f"-{cut_mid:.0%}(클릭 {clk_mid}~{clk_high - 1}·구매0)", cut(cut_mid)),
    ]
    plan["조정안"] = "유지(판단 보류)"
    plan["제안입찰가"] = plan["입찰가"]
    assigned = pd.Series(False, index=plan.index)
    for mask, label, new_bid in rules:
        m = mask & ~assigned
        plan.loc[m, "조정안"] = label
        plan.loc[m, "제안입찰가"] = new_bid[m]
        assigned |= m
    plan["제안입찰가"] = plan[["제안입찰가", "입찰가"]].min(axis=1)  # 올리는 제안은 하지 않음
    # 예상 절감(상한): 클릭 수가 그대로라고 가정하고 CPC가 제안입찰가까지 내려간다고 볼 때
    plan["예상절감"] = ((plan["실제CPC"] - plan["제안입찰가"]).clip(lower=0) * plan["클릭수"]).where(
        plan["제안입찰가"] < plan["입찰가"], 0).round()
    return plan


def _card(title, subtitle, card_bg, card_border):
    st.markdown(f"""
    <div style="background-color:{card_bg}; border:1px solid {card_border}; border-radius:8px; padding:18px 22px 6px 22px;">
      <h4 class="font-headline-sm" style="margin:0;">{title}</h4>
      <p style="font-size:13px; color:#8f9095; margin:4px 0 0 0;">{subtitle}</p>
    </div>""", unsafe_allow_html=True)


def render(get_sheets_service, theme):
    card_bg, card_border, text_color = theme["card_bg"], theme["card_border"], theme["text_color"]
    plotly_template = theme["plotly_template"]

    service = get_sheets_service()
    if not service:
        st.error("구글 인증 파일을 찾지 못해 쇼핑 데이터를 불러올 수 없습니다. credentials 폴더 경로를 확인해 주세요.")
        return
    try:
        df, period = load_shop_ads(service)
    except Exception as e:
        st.error(f"쇼핑 데이터를 불러오지 못했습니다 ({SHOP_TAB} 탭): {e}")
        return
    if df.empty:
        st.warning(f"'{SHOP_TAB}' 탭에 데이터가 없습니다. naver_shopping_collector.py로 먼저 수집해 주세요.")
        return

    # ── 헤더 ──
    st.markdown("#### 🛒 네이버 쇼핑광고 효율 진단 (퍼시스_쇼핑_신규)")
    st.caption(f"조회기간 {period or '미표시'} · 소재 {len(df):,}개 · 광고그룹 {df['광고그룹'].nunique()}개 · "
               f"출처: 구글 시트 ads_naver_mas_data › {SHOP_TAB} (10분마다 새로 읽음)")

    # ── KPI ──
    cost, clk, imp = df["광고비"].sum(), df["클릭수"].sum(), df["노출수"].sum()
    pur, pamt = df["구매완료수"].sum(), df["구매매출"].sum()
    k = st.columns(6)
    k[0].metric("광고비", f"{cost:,.0f}원", help=f"클릭 {clk:,.0f}회 · 평균 CPC {cost / max(clk, 1):,.0f}원")
    k[1].metric("구매완료", f"{pur:,.0f}건")
    k[2].metric("구매매출", f"{pamt / 10000:,.0f}만원")
    k[3].metric("ROAS (구매 기준)", f"{pamt / max(cost, 1) * 100:,.0f}%")
    k[4].metric("구매 1건당 광고비", f"{cost / max(pur, 1):,.0f}원")
    k[5].metric("클릭→구매율", f"{pur / max(clk, 1) * 100:.2f}%", help=f"클릭률 {clk / max(imp, 1) * 100:.2f}%")

    over = int((df["총전환수"] > df["클릭수"]).sum())
    st.caption(f"판단은 구매완료 기준입니다. 네이버 '총 전환수'({df['총전환수'].sum():,.0f}건)에는 구매가 아닌 행동이 섞여 있습니다"
               f"(클릭보다 전환이 많은 소재 {over}개). 구매매출에는 광고 클릭 후 다른 상품 구매나 대량 주문이 포함될 수 있습니다.")

    # ── 상품 페이지 점검 (품절·단종인데 광고 중) ──
    audit, audit_date = load_page_audit()
    if audit.empty:
        df["페이지판정"] = ""
        st.info("상품 페이지 점검 결과가 없습니다. `python product_page_audit.py` 를 실행하면 품절·단종 상품 광고를 함께 보여 줍니다.")
    else:
        df = df.merge(audit, on="소재ID", how="left").rename(columns={"판정": "페이지판정"})
        df["페이지판정"] = df["페이지판정"].fillna("")
        live = df["상태"] == "운영 가능"
        sold = df[live & df["페이지판정"].isin(["품절", "단종/삭제"])]
        part = df[live & (df["페이지판정"] == "옵션 일부 판매중지")]
        with st.container(border=True):
            st.markdown(f"**🚨 상품 페이지 점검** · 쇼핑몰 상품 페이지 기준 (점검일 {audit_date}) · "
                        "광고는 켜져 있는데 쇼핑몰에서 살 수 없는 상품")
            a1, a2, a3 = st.columns(3)
            a1.metric("품절·단종인데 광고 중", f"{len(sold):,}개", help="선택할 수 있는 옵션이 없거나 상품 페이지가 없는 상품")
            a2.metric("그 소재의 광고비 (조회기간)", f"{sold['광고비'].sum():,.0f}원",
                      help=f"클릭 {sold['클릭수'].sum():,.0f}회 · 구매 {sold['구매완료수'].sum():,.0f}건")
            a3.metric("옵션 일부 판매중지 (광고 중)", f"{len(part):,}개", help=f"광고비 {part['광고비'].sum():,.0f}원. 대표 색상이 판매중지인지 확인 필요")
            if len(sold):
                sv = sold.sort_values("광고비", ascending=False)
                scols = ["상품명", "광고그룹", "페이지판정", "클릭수", "광고비", "구매완료수", "입찰가", "소재ID", "상품URL"]
                st.dataframe(sv[scols], hide_index=True, use_container_width=True, height=260, column_config={
                    "페이지판정": "판정", "광고비": st.column_config.NumberColumn("광고비(원)", format="localized"),
                    "입찰가": st.column_config.NumberColumn("입찰가(원)", format="localized"),
                    "상품URL": st.column_config.LinkColumn("상품 페이지", display_text="열기")})
                st.download_button(f"⬇️ 광고 끌 소재 목록 CSV ({len(sv)}건)", sv[scols].to_csv(index=False).encode("utf-8-sig"),
                                   file_name=f"naver_shop_soldout_ads_{audit_date}.csv", mime="text/csv", key="shop_soldout_csv")
            with st.expander(f"옵션 일부 판매중지 소재 {len(part):,}개 (광고비 큰 순)"):
                pv = part.sort_values("광고비", ascending=False)
                st.dataframe(pv[["상품명", "광고그룹", "판매중지 옵션", "클릭수", "광고비", "구매완료수", "상품URL"]], hide_index=True,
                             use_container_width=True, height=300, column_config={
                                 "판매중지 옵션": st.column_config.TextColumn("판매중지 옵션(중지/전체)"),
                                 "광고비": st.column_config.NumberColumn("광고비(원)", format="localized"),
                                 "상품URL": st.column_config.LinkColumn("상품 페이지", display_text="열기")})
            st.caption("점검을 새로 하려면 `python product_page_audit.py` (약 30분). "
                       "품절은 쇼핑몰 페이지에서 선택 가능한 옵션이 하나도 없는 상품입니다.")

    # ── 견적형 설정 ──
    all_groups = sorted(df["광고그룹"].unique())
    default_quote = [x for x in all_groups if any(kw in x for kw in QUOTE_GROUP_KEYWORDS)]
    with st.container(border=True):
        st.markdown("**견적형 상품 설정** · 기업 고객은 견적서 요청 게시판·네이버 메일로 진행해 네이버 '구매완료'에 잡히지 않습니다. "
                    "견적형은 구매 0건이어도 줄이지 않고 '견적 확인 필요'로 표시합니다.")
        q1, q2 = st.columns([4, 1])
        quote_groups = q1.multiselect("견적형 광고그룹", all_groups, default=default_quote, key="shop_quote_groups",
                                      help="기본값: 그룹 이름에 " + ", ".join(QUOTE_GROUP_KEYWORDS) + "이(가) 들어간 그룹")
        quote_price = q2.number_input("이 가격 이상 상품도 견적형(원)", 100_000, 50_000_000, QUOTE_PRICE_DEFAULT, 100_000,
                                      key="shop_quote_price")
    df["유형"] = ((df["광고그룹"].isin(quote_groups)) | (df["상품가격"] >= quote_price)).map({True: "견적형", False: "일반"})

    # ── 광고그룹 집계 ──
    g = df.groupby("광고그룹", as_index=False)[["노출수", "클릭수", "광고비", "구매완료수", "구매매출"]].sum()
    g["유형"] = g["광고그룹"].isin(quote_groups).map({True: "견적형", False: "일반"})
    g["비용비중"] = g["광고비"] / max(cost, 1)
    g["CPC"] = (g["광고비"] / g["클릭수"]).where(g["클릭수"] > 0, 0)
    g["클릭률"] = (g["클릭수"] / g["노출수"] * 100).where(g["노출수"] > 0, 0)
    g["ROAS"] = (g["구매매출"] / g["광고비"] * 100).where(g["광고비"] > 0, 0)
    g["판정"] = g.apply(_group_verdict, axis=1)
    g = g.sort_values("광고비", ascending=False)

    zero = g[(g["구매완료수"] == 0) & (g["광고비"] > 0)]
    zg, zq = zero[zero["유형"] == "일반"], zero[zero["유형"] == "견적형"]
    st.markdown(
        f"**구매 0건 광고그룹 {len(zero)}개가 광고비의 {zero['광고비'].sum() / max(cost, 1):.1%}"
        f"({zero['광고비'].sum():,.0f}원)를 썼습니다.** 그중 일반 그룹 {len(zg)}개가 "
        f"{zg['광고비'].sum() / max(cost, 1):.1%}({zg['광고비'].sum():,.0f}원), 견적형 그룹 {len(zq)}개가 "
        f"{zq['광고비'].sum() / max(cost, 1):.1%}({zq['광고비'].sum():,.0f}원)입니다. "
        f"견적형은 견적 게시판·메일 문의 건수로 따로 판단해야 합니다.")

    c1, c2 = st.columns([3, 2])
    with c1:
        _card("광고그룹별 광고비와 구매매출", "광고비 상위 15개 그룹 · 막대 색은 판정", card_bg, card_border)
        top = g.head(15).iloc[::-1]
        fig = go.Figure()
        fig.add_trace(go.Bar(
            y=top["광고그룹"], x=top["광고비"], orientation="h", name="광고비",
            marker_color=[VERDICT_COLORS[v] for v in top["판정"]],
            text=[f"{c:,.0f}원 · ROAS {r:,.0f}%" if p else f"{c:,.0f}원 · 구매 0" for c, r, p in
                  zip(top["광고비"], top["ROAS"], top["구매완료수"])],
            textposition="outside", cliponaxis=False,
            customdata=top[["구매완료수", "구매매출", "판정"]].values,
            hovertemplate="<b>%{y}</b><br>광고비 %{x:,.0f}원<br>구매 %{customdata[0]:.0f}건 · 매출 %{customdata[1]:,.0f}원"
                          "<br>판정 %{customdata[2]}<extra></extra>"))
        fig.update_layout(template=plotly_template, plot_bgcolor="rgba(0,0,0,0)", paper_bgcolor="rgba(0,0,0,0)",
                          font=dict(color=text_color, size=11), height=480, showlegend=False,
                          margin=dict(l=10, r=150, t=10, b=10),
                          xaxis=dict(gridcolor=card_border, tickformat=",.0f"), yaxis=dict(tickfont=dict(size=11)))
        st.plotly_chart(fig, use_container_width=True)
        st.caption("판정: " + " · ".join(f"<span style='color:{c}'>■</span> {v}" for v, c in VERDICT_COLORS.items()),
                   unsafe_allow_html=True)

    with c2:
        _card("가격대별 광고비와 구매", "광고비 비중 대비 구매 비중", card_bg, card_border)
        df["가격대"] = df["상품가격"].apply(_price_band)
        order = [b[2] for b in PRICE_BANDS]
        b = df.groupby("가격대")[["클릭수", "광고비", "구매완료수", "구매매출"]].sum().reindex(order).fillna(0)
        fig2 = go.Figure()
        fig2.add_trace(go.Bar(x=order, y=b["광고비"] / max(cost, 1) * 100, name="광고비 비중",
                              marker_color=theme["chart_line_color1"],
                              hovertemplate="%{x}<br>광고비 비중 %{y:.1f}%<extra></extra>"))
        fig2.add_trace(go.Bar(x=order, y=b["구매완료수"] / max(pur, 1) * 100, name="구매 비중",
                              marker_color=theme["chart_line_color2"],
                              hovertemplate="%{x}<br>구매 비중 %{y:.1f}%<extra></extra>"))
        fig2.update_layout(template=plotly_template, plot_bgcolor="rgba(0,0,0,0)", paper_bgcolor="rgba(0,0,0,0)",
                           font=dict(color=text_color, size=11), barmode="group", height=300,
                           margin=dict(l=10, r=10, t=10, b=10), yaxis=dict(ticksuffix="%", gridcolor=card_border),
                           legend=dict(orientation="h", y=1.08, x=1, xanchor="right"))
        st.plotly_chart(fig2, use_container_width=True)
        bt = pd.DataFrame({
            "가격대": order, "광고비": b["광고비"].values, "구매": b["구매완료수"].values,
            "클릭→구매율(%)": (b["구매완료수"] / b["클릭수"].where(b["클릭수"] > 0) * 100).fillna(0).values,
            "ROAS(%)": (b["구매매출"] / b["광고비"].where(b["광고비"] > 0) * 100).fillna(0).values})
        st.dataframe(bt, hide_index=True, use_container_width=True, column_config={
            "광고비": st.column_config.NumberColumn("광고비(원)", format="localized"),
            "구매": st.column_config.NumberColumn(format="%d건"),
            "클릭→구매율(%)": st.column_config.NumberColumn(format="%.2f"),
            "ROAS(%)": st.column_config.NumberColumn("ROAS(%)", format="localized")})

    # ── 광고그룹 표 ──
    _card("광고그룹 효율표", f"광고비 큰 순 · 확대 검토 = 구매 있고 ROAS {ROAS_EXPAND:,}% 이상, "
          f"축소 검토 = 일반 그룹이 구매 0건이고 광고비 {COST_REVIEW:,}원 이상, 견적 확인 필요 = 견적형 그룹이 구매 0건",
          card_bg, card_border)
    fv1, fv2 = st.columns([3, 1])
    verdict_pick = fv1.multiselect("판정 필터", list(VERDICT_COLORS), default=[], key="shop_verdict_filter",
                                   placeholder="전체 보기")
    type_pick = fv2.selectbox("유형", ["전체", "일반", "견적형"], key="shop_type_filter")
    gv = g[g["판정"].isin(verdict_pick)] if verdict_pick else g
    if type_pick != "전체":
        gv = gv[gv["유형"] == type_pick]
    st.dataframe(gv[["광고그룹", "유형", "판정", "광고비", "비용비중", "클릭수", "클릭률", "CPC", "구매완료수", "구매매출", "ROAS"]],
                 hide_index=True, use_container_width=True, height=420, column_config={
                     "광고비": st.column_config.NumberColumn("광고비(원)", format="localized"),
                     "비용비중": st.column_config.ProgressColumn("비용 비중", format="percent", min_value=0,
                                                                max_value=float(g["비용비중"].max() or 1)),
                     "클릭수": st.column_config.NumberColumn("클릭수", format="localized"),
                     "클릭률": st.column_config.NumberColumn("클릭률(%)", format="%.2f"),
                     "CPC": st.column_config.NumberColumn("평균 CPC(원)", format="localized"),
                     "구매완료수": st.column_config.NumberColumn("구매", format="%d건"),
                     "구매매출": st.column_config.NumberColumn("구매매출(원)", format="localized"),
                     "ROAS": st.column_config.NumberColumn("ROAS(%)", format="localized")})

    # ── 입찰가 조정안 ──
    st.write("")
    _card("입찰가 조정안 (제안, 미적용)", "구매가 나는 소재는 유지하고, 일반 상품 중 구매 없이 클릭 비용만 쓰는 소재의 입찰가를 낮춥니다. "
          "견적형 소재는 하향하지 않고 보류합니다. 아래 기준을 바꾸면 바로 다시 계산됩니다.", card_bg, card_border)
    p = st.columns(5)
    clk_high = p[0].number_input("강한 하향 기준 클릭수", 5, 200, 20, 1, key="shop_clk_high")
    cut_high = p[1].slider("강한 하향률", 0.0, 0.7, 0.30, 0.05, key="shop_cut_high", format="%.2f")
    clk_mid = p[2].number_input("약한 하향 기준 클릭수", 1, 199, 10, 1, key="shop_clk_mid")
    cut_mid = p[3].slider("약한 하향률", 0.0, 0.7, 0.20, 0.05, key="shop_cut_mid", format="%.2f")
    min_bid = p[4].number_input("최저 입찰가(원)", 50, 500, 50, 10, key="shop_min_bid")
    if clk_mid >= clk_high:
        st.warning("약한 하향 기준 클릭수는 강한 하향 기준보다 작아야 합니다.")
        return

    plan = build_bid_plan(df, cut_high, cut_mid, int(clk_high), int(clk_mid), df["유형"] == "견적형", min_bid)
    changed = plan[plan["제안입찰가"] < plan["입찰가"]]
    s = plan.groupby("조정안", as_index=False).agg(소재수=("소재ID", "count"), 광고비=("광고비", "sum"),
                                                예상절감=("예상절감", "sum")).sort_values("광고비", ascending=False)
    s["비용비중"] = s["광고비"] / max(cost, 1) * 100

    m = st.columns(3)
    m[0].metric("입찰가를 낮추는 소재", f"{len(changed):,}개")
    m[1].metric("대상 소재 광고비", f"{changed['광고비'].sum():,.0f}원", help="조정 대상 소재들이 이 기간에 쓴 광고비")
    m[2].metric("예상 절감 (상한)", f"{changed['예상절감'].sum():,.0f}원",
                help="클릭 수가 그대로라고 가정한 최대치입니다. 입찰가를 낮추면 노출과 클릭도 줄어듭니다.")
    st.dataframe(s[["조정안", "소재수", "광고비", "비용비중", "예상절감"]], hide_index=True, use_container_width=True,
                 column_config={"광고비": st.column_config.NumberColumn("광고비(원)", format="localized"),
                                "비용비중": st.column_config.NumberColumn("비용 비중(%)", format="%.1f"),
                                "예상절감": st.column_config.NumberColumn("예상 절감(상한, 원)", format="localized")})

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
    st.dataframe(view[cols], hide_index=True, use_container_width=True, height=420, column_config={
        "광고비": st.column_config.NumberColumn("광고비(원)", format="localized"),
        "실제CPC": st.column_config.NumberColumn("실제 CPC(원)", format="localized"),
        "입찰가": st.column_config.NumberColumn("현재 입찰가(원)", format="localized"),
        "제안입찰가": st.column_config.NumberColumn("제안 입찰가(원)", format="localized"),
        "예상절감": st.column_config.NumberColumn("예상 절감(원)", format="localized"),
        "상품가격": st.column_config.NumberColumn("상품가격(원)", format="localized")})
    st.download_button(f"⬇️ 조정안 CSV 내려받기 ({len(view):,}건)", view[cols].to_csv(index=False).encode("utf-8-sig"),
                       file_name=f"naver_shop_bid_plan_{(period or 'period').replace(' ', '')}.csv", mime="text/csv",
                       key="shop_bid_csv")

    with st.expander("기준과 용어 설명"):
        st.markdown(f"""
- **구매완료 / 구매매출**: 네이버 쇼핑광고의 구매완료 전환수와 전환매출입니다. 판단은 이 값으로 합니다.
- **ROAS (구매 기준)**: 구매매출 ÷ 광고비 × 100.
- **광고그룹 판정**: 구매가 있고 ROAS {ROAS_EXPAND:,}% 이상이면 '확대 검토', 구매가 있으나 그보다 낮으면 '유지·점검',
  구매 0건이고 광고비 {COST_REVIEW:,}원 이상이면 '축소 검토', 그보다 적으면 '관찰'.
- **제안 입찰가**: max(최저 입찰가, min(현재 입찰가, 실제 CPC) × (1 − 하향률)), 10원 단위. 입찰가를 올리는 제안은 하지 않습니다.
- **견적형**: 기업 고객이 견적서 요청 게시판(board_no=1002)·네이버 메일로 진행하는 상품. 네이버 '구매완료'에 잡히지 않아
  구매 0건만으로 판단하지 않습니다. '견적형 상품 설정'에서 고른 광고그룹과 기준 가격 이상 상품이 해당합니다.
- **조정 순서**: 중지·연동 오류 소재는 제외 → 구매가 난 소재는 유지 → 견적형이고 구매 0건이면 하향 보류
  → 클릭 수 기준에 따라 강한/약한 하향 → 나머지는 클릭이 적어 판단 보류(유지).
- **표본 주의**: 구매 건수가 적으면 소재 하나하나보다 광고그룹·가격대 단위로 판단하는 것이 안전합니다.
  기간을 늘리려면 `python naver_shopping_collector.py 시작일 종료일 --overwrite` 로 다시 수집하세요.
""")
