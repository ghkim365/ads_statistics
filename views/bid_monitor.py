# -*- coding: utf-8 -*-
"""
views/bid_monitor.py — 파워링크 입찰 모니터링 (기존 '⚡ 파워링크 입찰가 모니터링 & 대응' 탭을 옮김)

바뀐 점
- 기존 탭의 키워드 카드 4개는 숫자가 코드에 고정돼 있었다 → 구글 시트 bid_monitor_log의 키워드별 최신 기록으로 만든다.
- 기존 저장 버튼은 datetime.now() 호출 오류로 항상 실패했다 → datetime.datetime.now()로 고쳤다.
"""

import datetime
import os

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from core.data import CREDENTIALS_PATHS, SPREADSHEET_ID
from ui import charts, nav
from ui.components import card, empty_state, esc, info_banner, kpi_row, page_title

LOG_TAB = "bid_monitor_log"
COLS = ["기록일시", "키워드", "현재설정가", "4위예상가", "연관지수", "상한가(Cap)", "상태/경쟁도", "실행조치", "비고"]
KEYWORDS = ["퍼시스", "퍼시스책상", "FURSYS", "퍼시스의자", "퍼시스캐비닛", "퍼시스책장", "퍼시스비콘"]
SUMMARY_KW = "전체(비즈머니 모니터링)"


@st.cache_resource
def _worksheet():
    key_file = next((p for p in CREDENTIALS_PATHS if os.path.exists(p)), None)
    if not key_file:
        return None
    import gspread
    from google.oauth2 import service_account
    creds = service_account.Credentials.from_service_account_file(
        key_file, scopes=["https://www.googleapis.com/auth/spreadsheets"])
    return gspread.authorize(creds).open_by_key(SPREADSHEET_ID).worksheet(LOG_TAB)


@st.cache_data(ttl=120)
def _load_log() -> pd.DataFrame:
    ws = _worksheet()
    if ws is None:
        return pd.DataFrame(columns=COLS)
    v = ws.get_all_values()
    if len(v) < 2:
        return pd.DataFrame(columns=COLS)
    df = pd.DataFrame(v[1:], columns=v[0])
    for c in ["현재설정가", "4위예상가", "상한가(Cap)"]:
        if c in df:
            df[c] = pd.to_numeric(df[c].astype(str).str.replace(",", ""), errors="coerce").fillna(0)
    df["기록일시"] = pd.to_datetime(df["기록일시"], errors="coerce")
    return df


def _tone(status):
    s = str(status)
    if "위험" in s or "극심" in s or "패널티" in s:
        return "bad"
    if "안정" in s or "유지" in s or "사수" in s:
        return "good"
    return "flat"


def render():
    admin = nav.is_admin()
    page_title("파워링크 입찰 모니터링", "출처: 구글 시트 ads_statistics_data › bid_monitor_log" if admin
               else "핵심 키워드 입찰가 · 4위 예상가 · 변경 이력")
    try:
        log = _load_log()
    except Exception as e:
        empty_state("구글 시트 연동 오류", str(e))
        return

    if log.empty:
        empty_state("데이터 연결 필요", "bid_monitor_log 탭에 기록이 없습니다. 아래 양식으로 첫 기록을 남기세요.")
    else:
        last_at = log["기록일시"].max()
        age = (datetime.datetime.now() - last_at).days if pd.notna(last_at) else None
        info_banner(f"마지막 기록 {last_at:%Y-%m-%d %H:%M}" + (f" ({age}일 전)" if age else "") +
                    " · 아래 수치는 이 시점에 직접 기록한 값이며 실시간 입찰가가 아닙니다.",
                    *(("구글 시트 열기", f"https://docs.google.com/spreadsheets/d/{SPREADSHEET_ID}/edit") if admin else ()))

        kw_log = log[log["키워드"] != SUMMARY_KW].sort_values("기록일시")
        latest = kw_log.groupby("키워드").tail(1).set_index("키워드")
        order = [k for k in KEYWORDS if k in latest.index] + [k for k in latest.index if k not in KEYWORDS]
        latest = latest.loc[order]

        # ── 키워드별 최신 현황 ──
        with card("bid_cards", "핵심 키워드 입찰 현황", "키워드별 가장 최근 기록"):
            items = []
            for kw, r in latest.iterrows():
                cap = f"Cap {r['상한가(Cap)']:,.0f}원" if r["상한가(Cap)"] else "Cap 미설정"
                items.append(dict(label=f"{kw} · 연관지수 {r['연관지수']}", value=f"{r['현재설정가']:,.0f}", unit="원",
                                  pill=f'<span class="am-pill {_tone(r["상태/경쟁도"])}">{esc(r["상태/경쟁도"])}</span>',
                                  sub=f"{cap} · {r['기록일시']:%m/%d %H:%M}"))
            for i in range(0, len(items), 4):
                kpi_row(items[i:i + 4])
                st.write("")

        c1, c2 = st.columns([1.6, 1])
        with c1, card("bid_chart", "현재 설정가 vs 4위 예상가 vs 상한가", "키워드별 최신 기록 · 0원은 기록 없음"):
            charts.show(charts.group_bar(latest.index, [
                ("현재 설정가", latest["현재설정가"], charts.BAR),
                ("4위 예상가", latest["4위예상가"], charts.WARN),
                ("상한가(Cap)", latest["상한가(Cap)"], charts.PURPLE)]), key="bid_group")
        with c2, card("bid_money", "비즈머니 모니터링", "'전체(비즈머니 모니터링)' 기록"):
            money = log[log["키워드"] == SUMMARY_KW].sort_values("기록일시", ascending=False)
            if money.empty:
                empty_state("기록 없음", "비즈머니 잔액·소진 기록이 없습니다.")
            else:
                for _, r in money.head(3).iterrows():
                    st.markdown(f'<div class="am-row" style="margin-bottom:8px"><span class="name">{esc(r["상태/경쟁도"])}'
                                f'<br><small>{esc(r["실행조치"])}</small><br><small>{esc(r["비고"])}</small></span>'
                                f'<span class="metric"><span>{r["기록일시"]:%m/%d %H:%M}</span></span></div>',
                                unsafe_allow_html=True)

        # ── 입찰가 변경 이력 ──
        with card("bid_hist", "입찰가 변경 이력", "현재 설정가의 기록 시점별 변화"):
            pick = st.multiselect("키워드", order, default=order[:3], key="bid_hist_kw")
            hist = kw_log[kw_log["키워드"].isin(pick)]
            if hist.empty:
                empty_state("선택한 키워드의 기록이 없습니다", "")
            else:
                fig = go.Figure()
                end = hist["기록일시"].max()
                for i, (kw, h) in enumerate(hist.groupby("키워드", sort=False)):
                    h = h.sort_values("기록일시")
                    color = charts.SERIES[i % len(charts.SERIES)]
                    fig.add_scatter(x=h["기록일시"], y=h["현재설정가"], name=kw, mode="lines+markers", line_shape="hv",
                                    line=dict(color=color, width=2), legendgroup=kw,
                                    hovertemplate=f"{kw}<br>%{{x|%m/%d %H:%M}}<br>%{{y:,.0f}}원<extra></extra>")
                    # 마지막 기록 이후에도 그 값이 유지 중이라는 뜻으로 오른쪽 끝까지 점선을 잇는다
                    # (기록이 1건뿐인 키워드가 점 하나로만 보여 헷갈리던 문제)
                    last = h.iloc[-1]
                    if last["기록일시"] < end:
                        fig.add_scatter(x=[last["기록일시"], end], y=[last["현재설정가"]] * 2, mode="lines",
                                        line=dict(color=color, width=1.5, dash="dot"), legendgroup=kw,
                                        showlegend=False, hoverinfo="skip")
                charts._base(fig, 260, legend=dict(orientation="h", y=-0.25, x=0.5, xanchor="center"),
                             xaxis=dict(showgrid=False, tickformat="%m/%d %H:%M", linecolor="#D3D7DE"),
                             yaxis=dict(tickformat=",.0f", gridcolor=charts.GRID, griddash="dash", ticksuffix="원"))
                charts.show(fig, key="bid_hist")
                n1 = [kw for kw, h in hist.groupby("키워드") if len(h) == 1]
                st.markdown('<div class="am-foot">점은 기록 시점, 실선은 기록 사이의 변화, 점선은 마지막 기록 이후 유지 중인 값입니다. '
                            + (f'기록이 1건뿐인 키워드({", ".join(n1)})는 점과 점선으로만 보이며, 입찰가를 바꿔 기록하면 선으로 이어집니다.'
                               if n1 else '') + '</div>', unsafe_allow_html=True)
            st.dataframe(log.sort_values("기록일시", ascending=False), hide_index=True, width="stretch", height=260,
                         column_config={"기록일시": st.column_config.DatetimeColumn(format="YYYY-MM-DD HH:mm"),
                                        "현재설정가": st.column_config.NumberColumn(format="localized"),
                                        "4위예상가": st.column_config.NumberColumn(format="localized"),
                                        "상한가(Cap)": st.column_config.NumberColumn(format="localized")})

    # ── 기록 양식 ──
    with card("bid_form", "입찰가 변경 기록", "저장하면 구글 시트 bid_monitor_log에 한 줄이 추가됩니다" if admin
              else "입찰가를 바꾼 뒤 기록하면 위 이력과 차트에 바로 반영됩니다"):
        with st.form("bid_log_form", clear_on_submit=False, border=False):
            f1, f2, f3, f4 = st.columns(4)
            log_kw = f1.selectbox("대상 키워드", KEYWORDS + ["기타 세부키워드"])
            log_curr = f2.number_input("현재 설정 입찰가 (원)", min_value=70, max_value=50000, value=3200, step=10)
            log_4th = f3.number_input("조회된 4위 평균가 (원)", min_value=0, max_value=50000, value=3000, step=10)
            log_cap = f4.number_input("적용 상한가 Cap (원)", min_value=0, max_value=50000, value=2000, step=10)
            g1, g2, g3, g4 = st.columns(4)
            log_qs = g1.selectbox("품질연관지수", ["10/10", "9/10", "8/10", "7/10", "6/10", "5/10", "4/10", "3/10 이하"])
            log_status = g2.selectbox("경쟁도/상태", ["치킨게임 극심 (위험)", "치킨게임 심화", "단가 안정권 유지", "품질지수 패널티"])
            log_action = g3.text_input("실행 조치", value="상한가 Cap 설정 후 5위 이하 관망")
            log_memo = g4.text_input("비고/메모", value="")
            if st.form_submit_button("구글 시트에 기록 저장" if admin else "기록 저장", type="primary"):
                ws = _worksheet()
                if ws is None:
                    st.error("구글 인증 파일을 찾지 못해 저장할 수 없습니다.")
                else:
                    now_str = datetime.datetime.now().strftime("%Y-%m-%d %H:%M")
                    try:
                        ws.append_row([now_str, log_kw, int(log_curr), int(log_4th), log_qs, int(log_cap),
                                       log_status, log_action, log_memo])
                        _load_log.clear()
                        st.toast(f"'{log_kw}' 기록을 저장했습니다 ({now_str}).")
                        st.rerun()
                    except Exception as e:
                        st.error(f"저장 실패: {e}")
