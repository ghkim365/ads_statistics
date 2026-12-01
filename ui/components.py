# -*- coding: utf-8 -*-
"""
ui/components.py
================
리뉴얼 공통 UI 조각: 테마 주입, 사이드바 브랜드, 상단 필터 바, 페이지 제목, 카드, KPI, 배너, 빈 상태, 목록.
시안 기준: renewal/03rd_대시보드 홈
"""

import datetime
import html
import os
from contextlib import contextmanager
from dataclasses import dataclass

import pandas as pd
import streamlit as st

from core.data import SPREADSHEET_ID, AdData

_CSS_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "theme.css")

# 필터 위젯 키 — app.py가 페이지 이동 때도 값이 유지되도록 매 실행마다 다시 써 준다
FILTER_KEYS = ["f_channel", "f_period", "f_range", "f_campaigns"]
PERIODS = ["7일", "30일", "90일", "이번 달", "지난 달", "전체", "직접"]
CHANNELS = ["전체 매체", "네이버 광고", "구글 광고"]


def esc(x):
    return html.escape(str(x))


_DARK_CSS_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "theme_dark.css")


def is_dark() -> bool:
    """현재 화면 테마가 다크인지 (오른쪽 위 ⋮ 메뉴의 System / Light / Dark)"""
    try:
        return getattr(st.context.theme, "type", None) == "dark"
    except Exception:
        return False


def inject_theme():
    css = open(_CSS_PATH, encoding="utf-8").read()
    if is_dark():
        css += "\n" + open(_DARK_CSS_PATH, encoding="utf-8").read()
    st.html(f"<style>{css}</style>")


def _flag_search():
    st.session_state["_am_go_search"] = True


def search_header():
    """모든 페이지 오른쪽 위 통합 검색창 (시안 03rd 상단 헤더의 '키워드·캠페인 통합검색').
    Enter 또는 [검색] → '통합 검색' 페이지로 이동하고 검색어를 넘긴다."""
    with st.container(key="am_searchbar"):
        _, c1, c2 = st.columns([6, 2.8, 0.75], vertical_alignment="center")
        c1.text_input("통합 검색", key="am_q_input", placeholder="🔍 키워드·캠페인·상품·메뉴 통합검색",
                      label_visibility="collapsed", on_change=_flag_search)
        go = c2.button("검색", key="am_q_btn", width="stretch")
    if go or st.session_state.pop("_am_go_search", False):
        q = (st.session_state.get("am_q_input") or "").strip()
        if q:
            from ui import nav
            st.session_state["search_q"] = q
            if nav.page("search") is not None:
                st.switch_page(nav.page("search"))


def theme_watcher():
    """⋮ 메뉴에서 테마를 바꿔도 Streamlit은 앱을 다시 실행하지 않아, 카드·차트 색이 다음 클릭 때까지 그대로 남는다.
    브라우저에 저장된 테마 선택(localStorage 'stActiveTheme…', System이면 OS 설정)을 0.5초마다 보고,
    지금 화면을 그린 테마와 다르면 숨겨 둔 버튼을 눌러 화면만 다시 그린다(필터 등 선택 값은 유지)."""
    rendered = "dark" if is_dark() else "light"
    st.sidebar.button("theme-sync", key="am_theme_sync")  # 화면에는 안 보임 (theme.css에서 숨김)
    import streamlit.components.v1 as components
    with st.sidebar:
        components.html(f"""<script>
(function () {{
  const rendered = "{rendered}";
  const doc = window.parent.document, ls = window.parent.localStorage;
  let fired = false;
  function current() {{
    const k = Object.keys(ls).find(x => x.startsWith("stActiveTheme"));
    let v = k ? ls.getItem(k) : null;
    try {{ v = JSON.parse(v); }} catch (e) {{}}
    if (v === "Dark") return "dark";
    if (v === "Light") return "light";
    return window.parent.matchMedia("(prefers-color-scheme: dark)").matches ? "dark" : "light";
  }}
  setInterval(function () {{
    if (fired || current() === rendered) return;
    const btn = doc.querySelector(".st-key-am_theme_sync button");
    if (btn) {{ fired = true; btn.click(); }}
  }}, 500);
}})();
</script>""", height=0)


def keep_filter_state():
    """멀티페이지에서 위젯이 안 그려진 페이지를 거쳐도 필터 값이 지워지지 않게 한다."""
    for k in FILTER_KEYS:
        if k in st.session_state:
            st.session_state[k] = st.session_state[k]


def sidebar_brand():
    with st.sidebar:
        if st.button("데이터 새로고침", key="am_refresh", help="구글 시트·분석 파일을 다시 읽습니다 (캐시 10분)"):
            st.cache_data.clear()
            st.rerun()


def sidebar_sources(data: AdData):
    """사이드바 하단: 데이터 범위 표시 (수집 시각 기록이 없어 최신 데이터 날짜를 보여준다)"""
    def last(df):
        d = df["날짜"].dropna() if "날짜" in df else pd.Series(dtype="datetime64[ns]")
        return f"{d.max():%m/%d}까지" if not d.empty else "데이터 없음"
    st.sidebar.markdown(
        '<div class="am-sources">'
        f'<div><span>네이버 검색광고</span><span class="t">{last(data.naver)}</span></div>'
        f'<div><span>네이버 키워드</span><span class="t">{last(data.keyword)}</span></div>'
        f'<div><span>구글 Ads</span><span class="t">{last(data.google)}</span></div>'
        '</div>', unsafe_allow_html=True)
    # 업무 리소스 (기존 dashboard.py 사이드바와 같은 링크) — 관리자에게만 (대행업체에는 내부 시트 링크를 보이지 않음)
    from ui import nav
    links = [] if not nav.is_admin() else [("광고 성과 스프레드시트", f"https://docs.google.com/spreadsheets/d/{SPREADSHEET_ID}"),
             ("루커 스튜디오", "https://lookerstudio.google.com")]
    if links:
        st.sidebar.markdown(
            '<div class="am-links"><div class="h">업무 리소스</div>'
            + "".join(f'<a href="{u}" target="_blank" rel="noopener">{esc(t)}<span>↗</span></a>' for t, u in links)
            + '</div>', unsafe_allow_html=True)
    # 테마 전환 안내 (Streamlit은 앱 코드로 테마를 바꿀 수 없어 메뉴 위치를 알려 준다)
    st.sidebar.markdown(
        f'<div class="am-links"><div class="h">화면 테마 · 지금 {"다크" if is_dark() else "라이트"}</div>'
        '<div class="h" style="line-height:1.5">오른쪽 위 ⋮ 메뉴에서<br>System / Light / Dark 선택</div></div>',
        unsafe_allow_html=True)


# ─────────────────────────────────────────────
# 필터
# ─────────────────────────────────────────────
@dataclass
class Filters:
    channel: str
    start: datetime.date
    end: datetime.date
    campaigns: list
    days: int
    prev_start: datetime.date
    prev_end: datetime.date
    has_prev: bool

    @property
    def period_txt(self):
        return f"{self.start:%Y/%m/%d} - {self.end:%Y/%m/%d} ({self.days}일간)"

    @property
    def cmp_txt(self):
        if self.has_prev:
            return f"{self.period_txt}, 비교기간은 이전 {self.days}일"
        return f"{self.period_txt}, 이전 {self.days}일 데이터가 없어 증감 미표시"


def _period_range(period, data: AdData):
    mx, mn = data.data_max, data.data_min
    n = {"7일": 7, "30일": 30, "90일": 90}.get(period)
    if n:
        return max(mn, mx - datetime.timedelta(days=n - 1)), mx
    # 이번 달 / 지난 달: 기존 dashboard.py와 같은 기준 (최신 수집일이 속한 달 기준)
    if period == "이번 달":
        return mx.replace(day=1), mx
    if period == "지난 달":
        last_end = mx.replace(day=1) - datetime.timedelta(days=1)
        return max(mn, last_end.replace(day=1)), last_end
    if period == "직접":
        rng = st.session_state.get("f_range")
        if isinstance(rng, (list, tuple)) and len(rng) == 2:
            return rng[0], rng[1]
        return max(mn, mx - datetime.timedelta(days=29)), mx
    return mn, mx  # 전체


def filter_bar(data: AdData, export_df=None, export_name="ad_monitor") -> Filters:
    """페이지 상단 필터 바: 매체 / 기간(7·30·90일·이번 달·지난 달·전체·직접) / 캠페인 / 보고서 내보내기.
    시안의 '디바이스' 선택은 광고 데이터에 기기 구분이 없어 넣지 않았다."""
    st.session_state.setdefault("f_channel", CHANNELS[0])
    st.session_state.setdefault("f_period", "30일")

    with st.container(key="am_filterbar"):
        # 기간 버튼 7개가 좁은 화면(1280px)에서도 한 줄에 들어가도록, 날짜 범위는 '기간' 제목 옆 글자로 보여 주고
        # 날짜 입력칸은 '직접'을 골랐을 때만 만든다.
        period = st.session_state.get("f_period") or "30일"
        custom = period == "직접"
        c1, c2, c4, c5 = st.columns([1.45, 3.8, 1.6, 1.25], vertical_alignment="bottom")
        start, end = _period_range(period, data)
        with c1:
            channel = st.selectbox("매체", CHANNELS, key="f_channel")
        with c2:
            st.markdown(f'<div class="am-plabel">기간 <span>{start:%Y.%m.%d} ~ {end:%Y.%m.%d}</span></div>',
                        unsafe_allow_html=True)
            period = st.segmented_control("기간", PERIODS, key="f_period", label_visibility="collapsed") or "30일"
            if custom:  # '직접'일 때만 기간 버튼 아래에 날짜 입력칸
                st.session_state.setdefault("f_range", (start, end))
                rng = st.date_input("조회 기간 (시작일 – 종료일)", key="f_range", min_value=data.data_min,
                                    max_value=data.data_max, format="YYYY.MM.DD", width=260)
                if isinstance(rng, (list, tuple)) and len(rng) == 2:
                    start, end = rng

        src = _source(data, channel)
        all_camps = sorted(src["캠페인명"].dropna().unique().tolist())
        with c4:
            sel = [c for c in st.session_state.get("f_campaigns", []) if c in all_camps]
            label = f"캠페인 {'전체' if not sel else f'{len(sel)}개'} ({len(all_camps)})"
            with st.popover(label, width="stretch"):
                st.session_state["f_campaigns"] = sel
                st.multiselect("캠페인 (비우면 전체)", all_camps, key="f_campaigns")
        if start > end:
            start, end = end, start
        days = (end - start).days + 1
        prev_end = start - datetime.timedelta(days=1)
        prev_start = prev_end - datetime.timedelta(days=days - 1)
        f = Filters(channel, start, end, list(st.session_state.get("f_campaigns", [])), days,
                    prev_start, prev_end, prev_start >= data.data_min)

        with c5:
            # 보고서 내보내기: 넘겨받은 표가 없으면 현재 필터의 광고 원본 행을 CSV로 내려받는다
            out = export_df if export_df is not None else apply_filters(data, f)[0]
            st.download_button("보고서 내보내기", out.to_csv(index=False).encode("utf-8-sig"),
                               file_name=f"{export_name}_{start:%Y%m%d}_{end:%Y%m%d}.csv",
                               mime="text/csv", width="stretch", key="am_export", disabled=out.empty)
    return f


def _source(data: AdData, channel):
    if channel == "네이버 광고":
        return data.naver
    if channel == "구글 광고":
        return data.google
    return data.all


def apply_filters(data: AdData, f: Filters):
    """→ (현재 기간 광고, 비교 기간 광고, 현재 기간 키워드 또는 None)"""
    src = _source(data, f.channel)
    if f.campaigns:
        src = src[src["캠페인명"].isin(f.campaigns)]
    def cut(df, a, b):
        return df[(df["날짜"] >= pd.Timestamp(a)) & (df["날짜"] <= pd.Timestamp(b))]
    cur = cut(src, f.start, f.end)
    prev = cut(src, f.prev_start, f.prev_end)
    kw = None
    if f.channel != "구글 광고" and not data.keyword.empty:
        kw = cut(data.keyword, f.start, f.end)
        if f.campaigns:
            kw = kw[kw["캠페인명"].isin(f.campaigns)]
    return cur, prev, kw


# ─────────────────────────────────────────────
# 화면 조각
# ─────────────────────────────────────────────
def page_title(title, note="", show_flag=True):
    from core.data import EXCLUDE_GOOGLE_CONVERSIONS
    from ui import nav
    code = " (core/data.py EXCLUDE_GOOGLE_CONVERSIONS)" if nav.is_admin() else ""
    flag = ('<span class="am-pill flat" title="구글 Ads 전환 액션의 전환값 설정 문제로 구글 전환수·전환매출을 집계에서 뺐습니다'
            f'{code}">구글 전환 제외 중</span>') if EXCLUDE_GOOGLE_CONVERSIONS and show_flag else ""
    st.markdown(f'<div class="am-title"><h1>{esc(title)}</h1>{flag}'
                f'<span class="note">{esc(note)}</span></div>', unsafe_allow_html=True)


@contextmanager
def card(key, title, desc="", more=None):
    """흰 카드. more=(라벨, st.Page) 를 주면 우측 상단에 이동 버튼."""
    with st.container(key=f"card_{key}"):
        if more and more[1] is not None:
            h1, h2 = st.columns([4, 1.25], vertical_alignment="center")
            with h1:
                _card_head(title, desc)
            with h2:
                st.page_link(more[1], label=more[0], width="content")
        else:
            _card_head(title, desc)
        yield


def _card_head(title, desc):
    st.markdown(f'<div class="am-card-head"><div class="l"><h2>{esc(title)}</h2>'
                f'<span class="d">{esc(desc)}</span></div></div>', unsafe_allow_html=True)


def delta_pill(cur, prev, good_when_up=True, point=False):
    """증감 배지. prev가 None이면 '비교 없음'."""
    if prev is None:
        return '<span class="am-pill flat">비교 없음</span>'
    if point:
        diff, unit = cur - prev, "%p"
    else:
        if not prev:
            return '<span class="am-pill flat">비교 없음</span>'
        diff, unit = (cur - prev) / prev * 100, "%"
    if abs(diff) < 0.05:
        return f'<span class="am-pill flat">– 0.0{unit}</span>'
    up = diff > 0
    cls = "flat" if good_when_up is None else ("good" if up == good_when_up else "bad")
    return f'<span class="am-pill {cls}">{"↑" if up else "↓"} {abs(diff):,.1f}{unit}</span>'


def kpi_row(items, white=False):
    """items: [dict(label, value, unit, pill='', sub='')]. white=True: 카드 밖(회색 배경)에 놓는 흰 타일."""
    tiles = "".join(
        f'<div class="am-kpi"><span class="l">{esc(k["label"])}</span>'
        f'<span class="v">{k["value"]}<small>{esc(k.get("unit", ""))}</small></span>'
        f'{k.get("pill", "")}'
        + (f'<span class="s">{esc(k["sub"])}</span>' if k.get("sub") else "") + '</div>'
        for k in items)
    st.markdown(f'<div class="am-kpis{" white" if white else ""}" style="--n:{min(len(items), 6)}">{tiles}</div>', unsafe_allow_html=True)


def info_banner(text, link_label=None, href=None):
    btn = f'<a href="{esc(href)}" target="_blank">{esc(link_label)} ›</a>' if link_label and href else ""
    st.markdown(f'<div class="am-banner"><span>{esc(text)}</span>{btn}</div>', unsafe_allow_html=True)


def empty_state(title="데이터 연결 필요", desc="이 화면에 쓸 데이터를 아직 수집하지 않습니다."):
    st.markdown(f'<div class="am-empty"><b>{esc(title)}</b>{esc(desc)}</div>', unsafe_allow_html=True)


def rank_list(title, rows, fmt):
    """rows: [(이름, 값)]"""
    body = ("".join(f'<div class="am-rank"><span class="n">{i}</span><span class="k" title="{esc(k)}">{esc(k)}</span>'
                    f'<span class="m">{fmt(v)}</span></div>' for i, (k, v) in enumerate(rows, 1))
            or '<div class="am-rank"><span class="k" style="color:var(--am-sub)">이 기간에 데이터가 없습니다.</span></div>')
    st.markdown(f'<div class="am-list-h">{esc(title)}</div>{body}', unsafe_allow_html=True)


def summary_table(df: pd.DataFrame, formats: dict = None):
    """차트 아래 상위 N개 요약 표. formats: {열: 포맷 함수}"""
    formats = formats or {}
    head = "".join(f"<th>{esc(c)}</th>" for c in df.columns)
    rows = "".join("<tr>" + "".join(f"<td>{esc(formats.get(c, str)(v))}</td>" for c, v in r.items()) + "</tr>"
                   for _, r in df.iterrows())
    st.markdown(f'<table class="am-tbl"><thead><tr>{head}</tr></thead><tbody>{rows}</tbody></table>',
                unsafe_allow_html=True)
