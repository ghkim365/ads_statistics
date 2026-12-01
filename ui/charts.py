# -*- coding: utf-8 -*-
"""
ui/charts.py
============
카페24 애널리틱스형 Plotly 차트 헬퍼. (인계서 5장 '차트 형태' 규칙)
- combo_chart : 세로 막대 + 부드러운 곡선(spline), 좌우 이중 축, x축 라벨 -35°
- donut_chart : 도넛 + 바깥 콜아웃 라벨, 가운데 최대 항목
- hbar_chart  : 가로 막대 + 회색 트랙
- funnel_chart: 단계별 % 막대
"""

import plotly.graph_objects as go
import streamlit as st

BAR = "#4F9BF7"
BAR_SOFT = "#8EC3F7"
LINE = "#2F7BE6"
PINK = "#E05BC8"
PURPLE = "#7A5AF0"
WARN = "#F08A4B"
TRACK = "#EEF0F3"
GRID = "#E1E4E9"
AXIS = "#6B7380"
SERIES = ["#4BA3F2", "#F26D6D", "#8C7AE6", "#F0B44B", "#3CC3A5", "#9AA3B2"]

_FONT = dict(family="Noto Sans KR, Malgun Gothic, sans-serif", size=11, color=AXIS)
_CFG = {"displayModeBar": False}


def _base(fig, height, **kw):
    kw.setdefault("margin", dict(l=8, r=8, t=28, b=8))
    fig.update_layout(height=height, font=_FONT,
                      paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
                      hoverlabel=dict(font=dict(family=_FONT["family"], size=12)), **kw)
    return fig


# 다크 테마: 라이트용 중립색(글자·축·격자·트랙·흰 바탕)을 다크용으로 바꾼다. 데이터 색(막대·곡선)은 그대로.
_DARK_MAP = {
    "#1F2633": "#E3E8F0",  # 진한 글자
    "#4A5361": "#AEB7C6",  # 보조 글자
    "#6B7380": "#8B95A7",  # 축 글자
    "#E1E4E9": "#2C3546",  # 격자
    "#D3D7DE": "#3A4458",  # 축 선
    "#EEF0F3": "#273041",  # 가로 막대 회색 트랙
    "#FFFFFF": "#171D29",  # 흰 바탕(곡선 점 속·도넛 경계선)
    "#F2F7FE": "#1C2A40",  # 히트맵 가장 낮은 값
    "#CBD2DC": "#4A5670",  # 연회색 계열
    "#9AA3B2": "#6E7A8E",
}


def _remap(o):
    if isinstance(o, dict):
        return {k: _remap(v) for k, v in o.items()}
    if isinstance(o, list):
        return [_remap(v) for v in o]
    if isinstance(o, str) and o.upper() in _DARK_MAP:
        return _DARK_MAP[o.upper()]
    return o


def show(fig, key=None):
    from ui.components import is_dark
    if is_dark():
        fig = go.Figure(_remap(fig.to_dict()))
    st.plotly_chart(fig, width="stretch", config=_CFG, key=key)


def combo_chart(x, bars, lines, bar_name, bar_unit="원", line_unit="건", note="", height=300,
                bar_color=BAR_SOFT, x_is_date=True):
    """bars: 왼쪽 축 막대 값 목록. lines: [(이름, 값 목록, 색)] — 오른쪽 축 곡선 1~2개."""
    fig = go.Figure()
    xl = [f"{d:%m-%d}" for d in x] if x_is_date else list(x)
    fig.add_bar(x=xl, y=bars, name=bar_name, marker_color=bar_color, width=0.42,
                hovertemplate=f"%{{x}}<br>{bar_name} %{{y:,.0f}}{bar_unit}<extra></extra>")
    for name, ys, color in lines:
        # smoothing을 낮춰 0 근처 값에서 곡선이 축 아래로 튀어나가지 않게 한다
        fig.add_scatter(x=xl, y=ys, name=name, yaxis="y2", mode="lines+markers", line_shape="spline",
                        line=dict(color=color, width=2, smoothing=0.5),
                        marker=dict(size=6, color="#FFFFFF", line=dict(color=color, width=1.5)),
                        hovertemplate=f"%{{x}}<br>{name} %{{y:,.0f}}{line_unit}<extra></extra>")
    ann = [dict(text=f"단위({bar_unit})", x=0, y=1.07, xref="paper", yref="paper", showarrow=False,
                xanchor="left", font=dict(size=11, color=AXIS)),
           dict(text=f"단위({line_unit})", x=1, y=1.07, xref="paper", yref="paper", showarrow=False,
                xanchor="right", font=dict(size=11, color=AXIS))][:2 if lines else 1]  # 선이 없으면 오른쪽 단위 생략
    if note:
        ann.append(dict(text=note, x=1, y=1.17, xref="paper", yref="paper", showarrow=False, xanchor="right",
                        font=dict(size=11, color="#4A5361")))
    _base(fig, height, hovermode="x unified", bargap=0.5, annotations=ann,
          margin=dict(l=8, r=8, t=44 if note else 30, b=8),
          legend=dict(orientation="h", y=-0.28, x=0.5, xanchor="center", font=dict(size=12, color="#4A5361")),
          # 날짜가 많으면 라벨을 건너뛰어 표시 (막대는 전부 그림)
          xaxis=dict(tickangle=-35, showgrid=False, linecolor="#D3D7DE", type="category",
                     tickmode="array", tickvals=xl[::max(1, -(-len(xl) // 12))]),
          yaxis=dict(tickformat=",.0f", gridcolor=GRID, griddash="dash", zeroline=False, rangemode="tozero"),
          yaxis2=dict(overlaying="y", side="right", tickformat=",.0f", showgrid=False, zeroline=False,
                      rangemode="tozero"))
    return fig


def donut_chart(labels, values, colors=None, center_title=None, unit="원", height=290):
    """도넛 + 바깥 콜아웃(라벨·비중). 가운데에는 최대 항목 이름과 비중."""
    colors = colors or SERIES[:len(labels)]
    total = float(sum(values)) or 1.0
    i_max = max(range(len(values)), key=lambda i: values[i]) if values else 0
    fig = go.Figure(go.Pie(
        labels=labels, values=values, hole=0.6, sort=False, direction="clockwise", rotation=0, automargin=True,
        marker=dict(colors=colors, line=dict(color="#FFFFFF", width=2)),
        textinfo="label+percent", textposition="outside", texttemplate="%{label}<br><b>%{percent:.1%}</b>",
        textfont=dict(size=11, color="#4A5361"), outsidetextfont=dict(size=11, color="#1F2633"),
        hovertemplate=f"%{{label}}<br>%{{value:,.0f}}{unit} (%{{percent}})<extra></extra>"))
    if values:
        name = center_title or labels[i_max]
        fig.add_annotation(text=name, x=0.5, y=0.56, xref="paper", yref="paper", showarrow=False,
                           font=dict(size=12, color="#1F2633"))
        fig.add_annotation(text=f"{values[i_max] / total * 100:.1f}%", x=0.5, y=0.44, xref="paper",
                           yref="paper", showarrow=False, font=dict(size=17, color="#1F2633"))
    return _base(fig, height, showlegend=False, margin=dict(l=20, r=20, t=30, b=30))


def hbar_chart(labels, values, fmt=lambda v: f"{v:,.0f}", color=BAR, height=None, texts=None):
    """가로 막대 + 회색 트랙(최댓값 길이의 배경 막대). 위에서부터 큰 순서.
    color: 한 색 또는 막대별 색 목록. texts: 막대 끝 글자(없으면 fmt(값))."""
    labels, values = list(labels)[::-1], list(values)[::-1]
    if isinstance(color, (list, tuple)):
        color = list(color)[::-1]
    texts = list(texts)[::-1] if texts is not None else [fmt(v) for v in values]
    mx = max(values) if values else 0
    fig = go.Figure()
    fig.add_bar(y=labels, x=[mx] * len(values), orientation="h", marker_color=TRACK, hoverinfo="skip",
                showlegend=False, width=0.5)
    fig.add_bar(y=labels, x=values, orientation="h", marker_color=color, width=0.5, showlegend=False,
                text=texts, textposition="outside", cliponaxis=False,
                textfont=dict(size=11, color="#1F2633"), hovertemplate="%{y}<br>%{text}<extra></extra>")
    right = max(60, min(200, 6 * max((len(t) for t in texts), default=0)))
    return _base(fig, height or max(160, 36 * len(values) + 30), barmode="overlay",
                 margin=dict(l=8, r=right, t=8, b=8),
                 xaxis=dict(visible=False, range=[0, mx * 1.02 if mx else 1]),
                 yaxis=dict(showgrid=False, ticks="", tickfont=dict(size=12, color="#1F2633"), automargin=True))


def group_bar(x, series, height=290, ticksuffix=""):
    """묶음 세로 막대. series: [(이름, 값 목록, 색)]"""
    fig = go.Figure()
    for name, ys, color in series:
        fig.add_bar(x=list(x), y=list(ys), name=name, marker_color=color,
                    hovertemplate=f"%{{x}}<br>{name} %{{y:,.1f}}{ticksuffix}<extra></extra>")
    return _base(fig, height, barmode="group", bargap=0.35, bargroupgap=0.08,
                 margin=dict(l=8, r=8, t=36, b=8),
                 legend=dict(orientation="h", y=1.12, x=1, xanchor="right", font=dict(size=12, color="#4A5361")),
                 xaxis=dict(showgrid=False, linecolor="#D3D7DE", tickangle=0 if sum(len(str(v)) for v in x) <= 40 else -30),
                 yaxis=dict(ticksuffix=ticksuffix, gridcolor=GRID, griddash="dash", zeroline=False))


def heatmap(z, x, y, fmt=",.0f", unit="", height=300):
    """연파랑 → 진파랑 히트맵. z: 2차원 목록(y행 × x열), 값 없음은 None."""
    fig = go.Figure(go.Heatmap(
        z=z, x=list(x), y=list(y), colorscale=[[0, "#F2F7FE"], [0.5, BAR_SOFT], [1, "#2F6FE4"]],
        xgap=3, ygap=3, hoverongaps=False, showscale=False,
        hovertemplate=f"%{{y}} · %{{x}}<br>%{{z:{fmt}}}{unit}<extra></extra>"))
    return _base(fig, height, xaxis=dict(showgrid=False, side="top", tickfont=dict(size=11)),
                 yaxis=dict(showgrid=False, autorange="reversed", tickfont=dict(size=12, color="#1F2633")),
                 margin=dict(l=8, r=8, t=30, b=8))


def funnel_chart(steps, height=270, color=BAR_SOFT):
    """steps: [(단계, 값)] — 첫 단계 대비 도달률(%) 막대. 아주 작은 값도 보이게 최소 높이를 둔다."""
    base = steps[0][1] if steps and steps[0][1] else 0
    pct = [(v / base * 100) if base else 0 for _, v in steps]
    shown = [max(p, 1.2) for p in pct]
    txt = [f"{p:.0f}%" if p >= 10 else f"{p:.2f}%" for p in pct]
    fig = go.Figure(go.Bar(
        x=[s for s, _ in steps], y=shown, marker_color=color, width=0.36, text=txt, textposition="outside",
        textfont=dict(size=11, color="#1F2633"), cliponaxis=False,
        customdata=[[v, p] for (_, v), p in zip(steps, pct)],
        hovertemplate="%{x} %{customdata[0]:,.0f}<br>첫 단계 대비 %{customdata[1]:.2f}%<extra></extra>"))
    return _base(fig, height, showlegend=False,
                 annotations=[dict(text="단위 / %", x=0, y=1.08, xref="paper", yref="paper", showarrow=False,
                                   xanchor="left", font=dict(size=11, color=AXIS))],
                 xaxis=dict(tickangle=-30, showgrid=False, linecolor="#D3D7DE"),
                 yaxis=dict(range=[0, 112], ticksuffix="%", tickvals=[0, 25, 50, 75, 100], gridcolor=GRID,
                            griddash="dash", zeroline=False))
