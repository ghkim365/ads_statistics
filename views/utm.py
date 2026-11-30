# -*- coding: utf-8 -*-
"""
views/utm.py — UTM 분석 (시안: renewal/11th_UTM 분석)

- utm_source/medium/campaign/term/content별 매출·유입은 카페24 애널리틱스 데이터가 필요해 '데이터 연결 필요'.
- 대신 네이버 소재의 UTM 적용 현황을 보여 준다: 구글 시트 naver_utm_backup (naver_utm_helper.py backup 결과).
  UTM이 소재 URL에 붙어 있지 않으면 카페24를 연결해도 utm_* 분석에 잡히지 않으므로 이 현황이 먼저다.
"""

import urllib.parse

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from core import cafe24
from core.data import SPREADSHEET_ID, get_sheets_service
from ui import charts
from ui.components import card, empty_state, info_banner, kpi_row, page_title

BACKUP_TAB = "naver_utm_backup"
COLS = ["캠페인명", "광고그룹명", "소재ID", "소재타입", "PC 원본 URL", "PC 변경 예정 URL", "모바일 원본 URL",
        "모바일 변경 예정 URL", "업데이트 상태"]
STATUS_COLORS = {"적용됨": "#16a34a", "대기 (변경 예정)": "#3A6FE2", "오류": "#dc2626",
                 "제외 (랜딩 URL 없음)": "#9AA3B2", "제외 (비활성)": "#CBD2DC", "기타": "#F0B44B"}


def _status(s, orig):
    s = str(s)
    if "utm_" in str(orig) or "완료" in s or "성공" in s:
        return "적용됨"
    if s.startswith("오류"):
        return "오류"
    if s.startswith("대기"):
        return "대기 (변경 예정)"
    if "랜딩" in s:
        return "제외 (랜딩 URL 없음)"
    if "비활성" in s:
        return "제외 (비활성)"
    return "기타"


@st.cache_data(ttl=600)
def _load_backup() -> pd.DataFrame:
    service = get_sheets_service()
    if not service:
        return pd.DataFrame(columns=COLS)
    v = service.spreadsheets().values().get(spreadsheetId=SPREADSHEET_ID, range=f"'{BACKUP_TAB}'!A1:I").execute()
    v = v.get("values", [])
    if len(v) < 2:
        return pd.DataFrame(columns=COLS)
    df = pd.DataFrame([r + [""] * (len(COLS) - len(r)) for r in v[1:]], columns=COLS)
    df["상태"] = [_status(s, o) for s, o in zip(df["업데이트 상태"], df["PC 원본 URL"])]
    q = df["PC 변경 예정 URL"].map(lambda u: urllib.parse.parse_qs(urllib.parse.urlparse(str(u)).query))
    for k in ["utm_source", "utm_medium", "utm_campaign", "utm_term"]:
        df[k] = q.map(lambda p, k=k: p.get(k, [""])[0])
    return df


def render():
    page_title("UTM 분석", "UTM별 매출·유입은 카페24 연결 후 표시 · UTM 적용 현황은 실데이터")

    ok = cafe24.notice("UTM 파라미터별 매출·유입 분석")
    with card("utm_dims", "채널 · 유형 · 캠페인 · 키워드 · 세부항목별 분석",
              "utm_source / utm_medium / utm_campaign / utm_term / utm_content 기준 매출액·유입수·구매전환율"):
        empty_state("데이터 연결 필요" if not ok else "화면 구현 예정",
                    "카페24 애널리틱스의 UTM 유입·매출 데이터가 있어야 합니다. 아래 적용 현황처럼 소재에 UTM이 붙어 있어야 집계됩니다.")

    try:
        df = _load_backup()
    except Exception as e:
        empty_state("UTM 백업 시트를 읽지 못했습니다", f"{BACKUP_TAB}: {e}")
        return
    if df.empty:
        empty_state("데이터 연결 필요", f"구글 시트 {BACKUP_TAB} 탭이 비어 있습니다. naver_utm_helper.py backup 을 먼저 실행하세요.")
        return

    cnt = df["상태"].value_counts()
    applied, pending, err = cnt.get("적용됨", 0), cnt.get("대기 (변경 예정)", 0), cnt.get("오류", 0)
    excluded = cnt.get("제외 (랜딩 URL 없음)", 0) + cnt.get("제외 (비활성)", 0)
    if applied == 0:
        info_banner(f"네이버 소재 {len(df):,}개 중 UTM이 적용된 소재가 없습니다. 적용 대기 {pending:,}개, "
                    f"적용 중 오류 {err:,}개(HTTP 400)를 먼저 정리해야 UTM 분석이 가능합니다.")

    with card("utm_status", "네이버 소재 UTM 적용 현황", f"출처: 구글 시트 {BACKUP_TAB} (naver_utm_helper.py backup 결과)"):
        kpi_row([dict(label="전체 소재", value=f"{len(df):,}", unit="개"),
                 dict(label="UTM 적용됨", value=f"{applied:,}", unit="개",
                      pill=f'<span class="am-pill {"good" if applied else "bad"}">{applied / len(df) * 100:.1f}%</span>'),
                 dict(label="적용 대기", value=f"{pending:,}", unit="개"),
                 dict(label="적용 오류", value=f"{err:,}", unit="개",
                      pill='<span class="am-pill bad">HTTP 400</span>' if err else ""),
                 dict(label="제외", value=f"{excluded:,}", unit="개", sub="랜딩 URL 없음·비활성")])
        st.write("")
        by = df.groupby(["캠페인명", "상태"]).size().unstack(fill_value=0)
        by = by.loc[by.sum(axis=1).sort_values(ascending=False).index].head(10)
        order = [s for s in STATUS_COLORS if s in by.columns]
        fig = go.Figure()
        for s in order:
            fig.add_bar(y=by.index[::-1], x=by[s][::-1], name=s, orientation="h", marker_color=STATUS_COLORS[s],
                        hovertemplate=f"%{{y}}<br>{s} %{{x:,}}개<extra></extra>")
        charts._base(fig, 380, barmode="stack",
                     legend=dict(orientation="h", y=1.08, x=0, font=dict(size=12, color="#4A5361")),
                     xaxis=dict(gridcolor=charts.GRID, griddash="dash"),
                     yaxis=dict(tickfont=dict(size=12, color="#1F2633"), automargin=True),
                     margin=dict(l=8, r=8, t=40, b=8))
        charts.show(fig, key="utm_stack")

    c1, c2 = st.columns(2)
    with c1, card("utm_err", "적용 오류 소재", f"{err:,}개 · naver_utm_helper.py apply 단계에서 HTTP 400"):
        e = df[df["상태"] == "오류"]
        if e.empty:
            empty_state("오류 없음", "")
        else:
            st.dataframe(e[["캠페인명", "광고그룹명", "소재ID", "소재타입", "PC 원본 URL"]], hide_index=True,
                         width="stretch", height=300)
            st.download_button(f"오류 소재 CSV ({len(e)}건)", e[COLS].to_csv(index=False).encode("utf-8-sig"),
                               file_name="naver_utm_errors.csv", mime="text/csv", key="utm_err_csv")
    with c2, card("utm_plan", "적용 예정 UTM 값", "대기·오류 소재의 변경 예정 URL에서 읽은 파라미터"):
        p = df[df["상태"].isin(["대기 (변경 예정)", "오류"])]
        if p.empty:
            empty_state("적용 예정 소재 없음", "")
        else:
            t = (p.groupby(["utm_source", "utm_medium", "utm_campaign"]).size().rename("소재 수")
                 .reset_index().sort_values("소재 수", ascending=False))
            st.dataframe(t, hide_index=True, width="stretch", height=300)
            st.markdown('<div class="am-foot">utm_term은 {keyword} 치환자로 들어갑니다(네이버가 클릭 시 실제 키워드로 바꿈).</div>',
                        unsafe_allow_html=True)

    st.markdown('<div class="am-foot">참고: naver_utm_helper.py의 구글 인증 파일 경로가 D:\\Antigravity\\credentials 로 적혀 있어 '
                '현재 PC(E: 드라이브)에서는 시트 연결이 안 될 수 있습니다.</div>', unsafe_allow_html=True)
