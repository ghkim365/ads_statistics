# -*- coding: utf-8 -*-
"""
overview_tab.py
===============
대시보드 '🏠 대시보드' 탭 — 카페24 애널리틱스 대시보드와 같은 구성(요약 카드 → 섹션별 요약)으로
광고 성과를 한 화면에 보여준다.

- 데이터: dashboard.py가 사이드바 필터(기간·매체·캠페인)를 적용해 넘겨주는 광고 일별 데이터와 네이버 키워드 데이터.
- 비교 기간: 선택 기간 바로 앞의 같은 일수. 그 기간 데이터가 다 갖춰져 있지 않으면 증감을 표시하지 않는다.
- 고객 비교·상품 요약처럼 수집하지 않는 데이터는 만들어 넣지 않는다.
"""

import html

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

NUM_COLS = ["노출수", "클릭수", "광고비(원)", "전환수", "전환매출액"]
MEDIA_COLORS = {"네이버 광고": "#03c75a", "구글 광고": "#4285f4"}  # 매체 고유 색


def summarize(df):
    """광고 데이터 → 합계·비율 지표"""
    s = {c: float(df[c].sum()) if c in df and len(df) else 0.0 for c in NUM_COLS}
    imp, clk, cost, conv, rev = (s[c] for c in NUM_COLS)
    s["ROAS"] = rev / cost * 100 if cost else 0.0
    s["CPC"] = cost / clk if clk else 0.0
    s["CTR"] = clk / imp * 100 if imp else 0.0
    s["CVR"] = conv / clk * 100 if clk else 0.0
    return s


def pct_change(cur, prev):
    """증감률(%). 비교 값이 없거나 0이면 None"""
    if prev is None or prev == 0:
        return None
    return (cur - prev) / prev * 100


def delta_pill(cur, prev, good_when_up=True, unit="%", point=False):
    """카페24식 증감 배지 HTML. point=True면 %p 차이로 표시(비율 지표용)."""
    if prev is None:
        return '<span class="ov-pill ov-flat">비교 없음</span>'
    if point:
        diff = cur - prev
        if abs(diff) < 0.005:
            return '<span class="ov-pill ov-flat">– 0.0%p</span>'
        txt = f"{abs(diff):,.1f}%p"
    else:
        diff = pct_change(cur, prev)
        if diff is None:
            return '<span class="ov-pill ov-flat">비교 없음</span>'
        if abs(diff) < 0.05:
            return '<span class="ov-pill ov-flat">– 0.0%</span>'
        txt = f"{abs(diff):,.1f}{unit}"
    up = diff > 0
    cls = "ov-good" if up == good_when_up else "ov-bad"
    if good_when_up is None:
        cls = "ov-flat"
    return f'<span class="ov-pill {cls}">{"▲" if up else "▼"} {txt}</span>'


def _css(t):
    dark = t.get("dark", False)
    tile = "rgba(255,255,255,.04)" if dark else "#f8fafc"
    sub = "#8f9095" if dark else "#64748b"
    line = t["card_border"]
    return f"""
<style>
  .ov-head {{ display:flex; align-items:baseline; gap:10px; flex-wrap:wrap; margin:2px 0 14px; }}
  .ov-title {{ font-size:17px; font-weight:800; color:{t['text_color']}; }}
  .ov-period {{ font-size:12.5px; color:{sub}; }}
  .ov-tiles {{ display:grid; grid-template-columns:repeat(auto-fit, minmax(170px, 1fr)); gap:12px; }}
  .ov-tile {{ background:{tile}; border-radius:10px; padding:16px 12px 14px; text-align:center; }}
  .ov-tile .l {{ font-size:13px; color:{sub}; }}
  .ov-tile .v {{ font-size:23px; font-weight:800; color:{t['text_color']}; margin:4px 0 6px;
                 font-variant-numeric:tabular-nums; line-height:1.3; }}
  .ov-tile .v small {{ font-size:13px; font-weight:600; color:{sub}; margin-left:2px; }}
  .ov-tile .p {{ font-size:12px; color:{sub}; margin-top:6px; }}
  .ov-pill {{ display:inline-block; font-size:12px; font-weight:700; padding:2px 9px; border-radius:999px;
              font-variant-numeric:tabular-nums; }}
  .ov-good {{ background:rgba(37,99,235,.12); color:#2563eb; }}
  .ov-bad  {{ background:rgba(220,38,38,.12); color:#dc2626; }}
  .ov-flat {{ background:rgba(100,116,139,.12); color:{sub}; }}
  .ov-best {{ background:{tile}; border-radius:10px; padding:12px 14px; text-align:center; margin-bottom:10px; }}
  .ov-best .l {{ font-size:12.5px; color:{sub}; }}
  .ov-best .v {{ font-size:18px; font-weight:800; color:{t['text_color']}; margin:2px 0 6px; }}
  .ov-rank-h {{ background:{tile}; border-radius:8px; text-align:center; font-size:13px; font-weight:700;
                color:{t['text_color']}; padding:7px; margin-bottom:4px; }}
  .ov-rank {{ display:flex; align-items:center; gap:10px; padding:9px 10px; font-size:14px; color:{t['text_color']};
              border-bottom:1px solid {line}; }}
  .ov-rank:last-child {{ border-bottom:none; }}
  .ov-rank .n {{ width:18px; color:{sub}; font-weight:700; text-align:center; }}
  .ov-rank .k {{ flex:1; overflow:hidden; text-overflow:ellipsis; white-space:nowrap; }}
  .ov-rank .m {{ font-variant-numeric:tabular-nums; font-weight:600; }}
  .ov-empty {{ color:{sub}; font-size:13px; text-align:center; padding:18px 0; }}
  .ov-funnel {{ display:grid; grid-template-columns:1fr auto 1fr auto 1fr; align-items:center; gap:8px; }}
  .ov-stage {{ background:{tile}; border-radius:10px; padding:14px 10px; text-align:center; }}
  .ov-stage .l {{ font-size:13px; color:{sub}; }}
  .ov-stage .v {{ font-size:20px; font-weight:800; color:{t['text_color']}; font-variant-numeric:tabular-nums; }}
  .ov-arrow {{ text-align:center; font-size:12px; color:{sub}; line-height:1.4; }}
  .ov-arrow b {{ display:block; font-size:15px; color:{t['text_color']}; }}
  .ov-arrow.worst b {{ color:#dc2626; }}
  .ov-path {{ display:flex; align-items:center; gap:14px; flex-wrap:wrap; border:1px solid {line}; border-radius:10px;
              padding:12px 16px; margin-bottom:8px; font-size:14px; color:{t['text_color']}; }}
  .ov-path .n {{ width:18px; font-weight:800; color:{sub}; }}
  .ov-path .name {{ flex:1; min-width:180px; font-weight:700; }}
  .ov-path .ch {{ font-size:11.5px; font-weight:700; padding:2px 8px; border-radius:6px; margin-right:6px; }}
  .ov-path .ch.naver {{ background:rgba(3,199,90,.14); color:#03a14b; }}
  .ov-path .ch.google {{ background:rgba(66,133,244,.14); color:#3b78e7; }}
  .ov-path .stat {{ font-size:12.5px; color:{sub}; font-variant-numeric:tabular-nums; }}
  .ov-path .stat b {{ color:{t['text_color']}; margin-left:3px; }}
  .ov-note {{ font-size:12px; color:{sub}; margin-top:8px; }}
  @media (max-width: 760px) {{
    .ov-funnel {{ grid-template-columns:1fr; }}
    .ov-arrow {{ padding:2px 0; }}
  }}
</style>"""


def _head(title, period_txt):
    st.markdown(f'<div class="ov-head"><span class="ov-title">{title}</span>'
                f'<span class="ov-period">{period_txt}</span></div>', unsafe_allow_html=True)


def _tile(label, value, unit, pill, sub=""):
    sub_html = f'<div class="p">{sub}</div>' if sub else ""
    return (f'<div class="ov-tile"><div class="l">{label}</div>'
            f'<div class="v">{value}<small>{unit}</small></div>{pill}{sub_html}</div>')


def _rank_list(title, rows, fmt):
    """rows: [(이름, 값), ...]"""
    if not rows:
        body = '<div class="ov-empty">이 기간에 데이터가 없습니다.</div>'
    else:
        body = "".join(f'<div class="ov-rank"><span class="n">{i}</span><span class="k" title="{html.escape(k)}">'
                       f'{html.escape(k)}</span><span class="m">{fmt(v)}</span></div>'
                       for i, (k, v) in enumerate(rows, 1))
    return f'<div class="ov-rank-h">{title}</div>{body}'


def render(df_cur, df_prev, kw_cur, start_date, end_date, prev_start, prev_end, has_prev, theme):
    t = theme
    st.markdown(_css(t), unsafe_allow_html=True)

    days = (end_date - start_date).days + 1
    period_txt = f"{start_date:%Y/%m/%d} - {end_date:%Y/%m/%d} ({days}일간)"
    cmp_txt = (f"{period_txt}, 비교기간은 이전 {days}일 ({prev_start:%m/%d} - {prev_end:%m/%d})" if has_prev
               else f"{period_txt}, 이전 {days}일 데이터가 다 갖춰져 있지 않아 증감은 표시하지 않습니다")

    if df_cur.empty:
        st.info("선택한 기간·매체·캠페인에 해당하는 광고 데이터가 없습니다. 사이드바 필터를 바꿔 보세요.")
        return

    cur = summarize(df_cur)
    prev = summarize(df_prev) if has_prev else None
    p = (lambda k: prev[k]) if prev else (lambda k: None)

    # ── 1. 광고 성과 요약 ──
    with st.container(border=True):
        _head("광고 성과 요약", cmp_txt)
        st.markdown('<div class="ov-tiles">' +
                    _tile("광고비", f"{cur['광고비(원)']:,.0f}", "원", delta_pill(cur["광고비(원)"], p("광고비(원)"), None),
                          f"CPC {cur['CPC']:,.0f}원") +
                    _tile("전환 매출", f"{cur['전환매출액']:,.0f}", "원", delta_pill(cur["전환매출액"], p("전환매출액"))) +
                    _tile("ROAS", f"{cur['ROAS']:,.0f}", "%", delta_pill(cur["ROAS"], p("ROAS"), point=True)) +
                    _tile("전환수", f"{cur['전환수']:,.0f}", "건", delta_pill(cur["전환수"], p("전환수")),
                          f"전환율 {cur['CVR']:.2f}%") +
                    '</div>', unsafe_allow_html=True)

        daily = df_cur.groupby("날짜", as_index=False)[["광고비(원)", "전환매출액"]].sum().sort_values("날짜")
        unit_label = "일별"
        if days > 62:  # 긴 기간은 막대가 너무 가늘어져 주 단위로 묶는다
            daily = daily.set_index("날짜").resample("W-MON", label="left", closed="left").sum().reset_index()
            unit_label = "주별(월요일 시작)"
        fig = go.Figure()
        fig.add_bar(x=daily["날짜"], y=daily["전환매출액"], name="전환 매출", marker_color=t["chart_line_color2"],
                    opacity=.55, hovertemplate="%{x|%Y-%m-%d}<br>전환 매출 %{y:,.0f}원<extra></extra>")
        fig.add_scatter(x=daily["날짜"], y=daily["광고비(원)"], name="광고비", yaxis="y2", mode="lines+markers",
                        line=dict(color=t["chart_line_color1"], width=2.5, shape="spline"), marker=dict(size=5),
                        hovertemplate="%{x|%Y-%m-%d}<br>광고비 %{y:,.0f}원<extra></extra>")
        fig.update_layout(template=t["plotly_template"], height=320, margin=dict(l=10, r=10, t=30, b=10),
                          paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)", hovermode="x unified",
                          legend=dict(orientation="h", y=-0.18, x=0.5, xanchor="center"),
                          title=dict(text=f"{unit_label} 전환 매출(막대) · 광고비(선)", font=dict(size=13), x=0),
                          yaxis=dict(title=None, tickformat=",.0f", gridcolor="rgba(148,163,184,.2)"),
                          yaxis2=dict(overlaying="y", side="right", tickformat=",.0f", showgrid=False),
                          xaxis=dict(tickformat="%m-%d", showgrid=False))
        st.plotly_chart(fig, use_container_width=True, config={"displayModeBar": False})

    # ── 2. 매체 요약 / 3. 키워드 요약 ──
    c1, c2 = st.columns(2)
    with c1, st.container(border=True):
        _head("매체 요약", period_txt)
        by = df_cur.groupby("매체", as_index=False)[["광고비(원)", "전환매출액"]].sum()
        by = by[by["광고비(원)"] > 0]
        if by.empty:
            st.markdown('<div class="ov-empty">광고비가 쓰인 매체가 없습니다.</div>', unsafe_allow_html=True)
        else:
            by["ROAS"] = by["전환매출액"] / by["광고비(원)"] * 100
            top_cost = by.loc[by["광고비(원)"].idxmax()]
            top_rev = by.loc[by["전환매출액"].idxmax()]
            top_roas = by.loc[by["ROAS"].idxmax()]
            share = top_cost["광고비(원)"] / by["광고비(원)"].sum() * 100
            d1, d2 = st.columns([1.1, 1])
            with d1:
                pie = go.Figure(go.Pie(labels=by["매체"], values=by["광고비(원)"], hole=.68, sort=False,
                                       marker=dict(colors=[MEDIA_COLORS.get(m, "#94a3b8") for m in by["매체"]]),
                                       textinfo="none",
                                       hovertemplate="%{label}<br>광고비 %{value:,.0f}원 (%{percent})<extra></extra>"))
                pie.update_layout(template=t["plotly_template"], height=250, margin=dict(l=0, r=0, t=0, b=0),
                                  paper_bgcolor="rgba(0,0,0,0)", showlegend=True,
                                  legend=dict(orientation="h", y=-0.05, x=0.5, xanchor="center"),
                                  annotations=[dict(text=f"{html.escape(top_cost['매체'])}<br><b>{share:.1f}%</b>",
                                                    showarrow=False, font=dict(size=15))])
                st.plotly_chart(pie, use_container_width=True, config={"displayModeBar": False})
                st.markdown('<div class="ov-note" style="text-align:center">광고비 비중</div>', unsafe_allow_html=True)
            with d2:
                rev_txt = (f'전환 매출 {top_rev["전환매출액"]:,.0f}원' if top_rev["전환매출액"] > 0 else "전환 매출 없음")
                st.markdown(
                    f'<div class="ov-best"><div class="l">광고비 가장 많은 매체</div><div class="v">'
                    f'{html.escape(top_cost["매체"])}</div><span class="ov-pill ov-good">광고비 {top_cost["광고비(원)"]:,.0f}원'
                    f'</span></div>'
                    f'<div class="ov-best"><div class="l">전환 매출 가장 높은 매체</div><div class="v">'
                    f'{html.escape(top_rev["매체"]) if top_rev["전환매출액"] > 0 else "-"}</div>'
                    f'<span class="ov-pill ov-good">{rev_txt}</span></div>'
                    f'<div class="ov-best"><div class="l">ROAS 가장 높은 매체</div><div class="v">'
                    f'{html.escape(top_roas["매체"]) if top_roas["ROAS"] > 0 else "-"}</div>'
                    f'<span class="ov-pill ov-good">ROAS {top_roas["ROAS"]:,.0f}%</span></div>',
                    unsafe_allow_html=True)

    with c2, st.container(border=True):
        _head("키워드 요약", period_txt + " · 네이버 파워링크")
        if kw_cur is None or kw_cur.empty:
            st.markdown('<div class="ov-empty">이 기간의 키워드 데이터가 없습니다. '
                        '(키워드는 네이버만 수집하며, 매체를 \'구글 광고\'로 고르면 표시되지 않습니다)</div>',
                        unsafe_allow_html=True)
        else:
            kw = kw_cur.groupby("키워드", as_index=False)[["클릭수", "광고비(원)"]].sum()
            top_clk = kw[kw["클릭수"] > 0].nlargest(3, "클릭수")
            top_cost = kw[kw["광고비(원)"] > 0].nlargest(3, "광고비(원)")
            st.markdown(_rank_list("클릭 많은 키워드 TOP3", list(zip(top_clk["키워드"], top_clk["클릭수"])),
                                   lambda v: f"{v:,.0f}회"), unsafe_allow_html=True)
            st.write("")
            st.markdown(_rank_list("광고비 많은 키워드 TOP3", list(zip(top_cost["키워드"], top_cost["광고비(원)"])),
                                   lambda v: f"{v:,.0f}원"), unsafe_allow_html=True)

    # ── 4. 광고 퍼널 요약 ──
    with st.container(border=True):
        _head("광고 퍼널 요약", cmp_txt)
        steps = [("노출", cur["노출수"]), ("클릭", cur["클릭수"]), ("전환", cur["전환수"])]
        rates = [(steps[i + 1][1] / steps[i][1] * 100) if steps[i][1] else 0.0 for i in range(2)]
        worst = rates.index(min(rates))
        prev_rates = [prev["CTR"], prev["CVR"]] if prev else [None, None]
        parts = []
        for i, (name, val) in enumerate(steps):
            parts.append(f'<div class="ov-stage"><div class="l">{name}</div><div class="v">{val:,.0f}</div></div>')
            if i < 2:
                label = "클릭률" if i == 0 else "전환율"
                parts.append(f'<div class="ov-arrow{" worst" if i == worst else ""}">→ {label}<b>{rates[i]:.2f}%</b>'
                             f'{delta_pill(rates[i], prev_rates[i], point=True)}</div>')
        st.markdown('<div class="ov-funnel">' + "".join(parts) + '</div>', unsafe_allow_html=True)
        st.markdown(f'<div class="ov-note">최대 이탈 구간: <b>{steps[worst][0]} → {steps[worst + 1][0]}</b> '
                    f'(통과율 {rates[worst]:.2f}%). 네이버 전환수는 대시보드 공통 보정값(원 전환수 × 0.0823)입니다.</div>',
                    unsafe_allow_html=True)

    # ── 5. 전환 매출 높은 캠페인 TOP3 ──
    with st.container(border=True):
        _head("전환 매출 높은 캠페인 TOP3", period_txt)
        camp = df_cur.groupby(["캠페인명", "매체"], as_index=False)[["전환수", "전환매출액", "광고비(원)"]].sum()
        total_rev = camp["전환매출액"].sum()
        camp = camp[camp["전환매출액"] > 0].nlargest(3, "전환매출액")
        if camp.empty:
            st.markdown('<div class="ov-empty">이 기간에 전환 매출이 난 캠페인이 없습니다.</div>', unsafe_allow_html=True)
        else:
            rows = []
            for i, (_, r) in enumerate(camp.iterrows(), 1):
                ch = "naver" if "네이버" in r["매체"] else "google"
                roas = r["전환매출액"] / r["광고비(원)"] * 100 if r["광고비(원)"] else 0
                rows.append(
                    f'<div class="ov-path"><span class="n">{i}</span><span class="name">'
                    f'<span class="ch {ch}">{html.escape(str(r["매체"]))}</span>{html.escape(str(r["캠페인명"]))}</span>'
                    f'<span class="stat">전환 수<b>{r["전환수"]:,.0f}건</b></span>'
                    f'<span class="stat">전환 매출<b>{r["전환매출액"]:,.0f}원</b></span>'
                    f'<span class="stat">ROAS<b>{roas:,.0f}%</b></span>'
                    f'<span class="stat">전체 매출 대비<b>{r["전환매출액"] / total_rev * 100:.1f}%</b></span></div>')
            st.markdown("".join(rows), unsafe_allow_html=True)

    st.caption("고객 비교(첫 구매·재구매)와 상품 요약은 해당 데이터를 아직 수집하지 않아 표시하지 않습니다. "
               "상품별 광고 효율은 '🛒 네이버 쇼핑 효율' 탭에서 볼 수 있습니다.")
