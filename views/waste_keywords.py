# -*- coding: utf-8 -*-
"""
views/waste_keywords.py — 비효율 키워드 제어 (기존 '🚫 비효율 키워드 제어' 탭을 옮기고 확장)

1) 품절·단종 상품 키워드: analysis/soldout_keyword_candidates_*.csv (soldout_keyword_check.py 결과)
2) 지역명 등 의심 키워드: 기존 탭의 키워드 패턴 + 광고비 기준 필터 (상단 기간·캠페인 필터 적용)

바뀐 점: 기존 탭의 '선택 키워드 광고 일시중지 (Simulated)' 버튼은 실제로 아무것도 보내지 않으면서
성공 메시지를 띄웠다. 여기서는 선택한 키워드를 CSV로 내려받게 하고, 실제 OFF는
naver_ad_onoff.py 등 기존 스크립트로 처리하도록 안내한다.
"""

import glob
import os
import re

import pandas as pd
import streamlit as st

from core.data import ANALYSIS_DIR
from ui import nav
from ui.components import apply_filters, card, empty_state, filter_bar, info_banner, kpi_row, page_title

DEFAULT_PATTERNS = ["마포", "경기", "강남", "서울", "부산"]
NUM = st.column_config.NumberColumn


@st.cache_data(ttl=600)
def _load_soldout():
    files = sorted(glob.glob(os.path.join(ANALYSIS_DIR, "soldout_keyword_candidates_*.csv")))
    if not files:
        return pd.DataFrame(), ""
    d = os.path.basename(files[-1]).rsplit("_", 1)[-1].split(".")[0]
    return pd.read_csv(files[-1], dtype={"키워드ID": str}), f"{d[:4]}-{d[4:6]}-{d[6:]}"


def _soldout_card():
    df, asof = _load_soldout()
    src = "soldout_keyword_check.py 결과 · " if nav.is_admin() else ""
    with card("waste_soldout", "품절·단종 상품 키워드", f"{src}분석일 {asof}" if asof else ""):
        if df.empty:
            empty_state("분석 파일 없음", "analysis/soldout_keyword_candidates_*.csv 가 없습니다. soldout_keyword_check.py 를 실행하세요.")
            return
        rec = df[df["판정"] == "제외 권장"]
        hold = df[df["판정"].astype(str).str.startswith("제외 보류")]
        cost_col = "광고비" if "광고비" in df else None
        kpi_row([
            dict(label="제외 권장", value=f"{len(rec):,}", unit="건",
                 pill='<span class="am-pill bad">판매 불가 상품 연결</span>',
                 sub=f"광고비 {rec[cost_col].sum():,.0f}원" if cost_col else ""),
            dict(label="제외 보류", value=f"{len(hold):,}", unit="건",
                 pill='<span class="am-pill flat">같은 계열 판매 중</span>',
                 sub=f"광고비 {hold[cost_col].sum():,.0f}원" if cost_col else ""),
            dict(label="전체 후보", value=f"{len(df):,}", unit="건"),
        ])
        st.write("")
        pick = st.segmented_control("판정", ["제외 권장", "제외 보류", "전체"], default="제외 권장", key="waste_so_pick")
        view = {"제외 권장": rec, "제외 보류": hold}.get(pick or "전체", df)
        view = view.sort_values(cost_col, ascending=False) if cost_col else view
        st.dataframe(view, hide_index=True, width="stretch", height=380, column_config={
            "광고비": NUM("광고비(원)", format="localized"), "입찰가": NUM("입찰가(원)", format="localized")})
        st.download_button(f"이 목록 CSV 내려받기 ({len(view):,}건)", view.to_csv(index=False).encode("utf-8-sig"),
                           file_name=f"soldout_keywords_{(pick or '전체').replace(' ', '')}_{asof}.csv",
                           mime="text/csv", key="waste_so_csv")


def _pattern_card(kw):
    with card("waste_pattern", "지역명 등 의심 키워드", "단가표와 맞지 않거나 광고비 누수를 만드는 키워드 패턴 · 상단 기간·캠페인 필터 적용"):
        c1, c2 = st.columns([3, 1.2])
        tags = c1.multiselect("키워드에 이 단어가 들어가면 검출", DEFAULT_PATTERNS, default=DEFAULT_PATTERNS,
                              accept_new_options=True, key="waste_tags")
        threshold = c2.number_input("광고비 기준 (원 이상)", 0, 1_000_000, 1000, 500, key="waste_threshold_v2",
                                    help="기존 사이드바 '비효율 탐지 광고비 기준'과 같은 값")
        if kw is None or kw.empty:
            empty_state("키워드 데이터 없음", "키워드는 네이버만 수집합니다. 매체가 '구글 광고'면 표시되지 않습니다.")
            return
        if not tags:
            info_banner("검출할 단어를 하나 이상 고르세요.")
            return
        # 기간 합계 기준으로 판단 (기존 탭은 일별 행 단위였다)
        g = kw.groupby(["캠페인명", "광고그룹명", "키워드ID", "키워드"], as_index=False)[["노출수", "클릭수", "광고비(원)"]].sum()
        pattern = "|".join(re.escape(t) for t in tags)
        hit = g[g["키워드"].str.contains(pattern, na=False, regex=True) & (g["광고비(원)"] >= threshold)]
        hit = hit.sort_values("광고비(원)", ascending=False)
        kpi_row([dict(label="검출 키워드", value=f"{len(hit):,}", unit="개"),
                 dict(label="검출 키워드 광고비", value=f"{hit['광고비(원)'].sum():,.0f}", unit="원"),
                 dict(label="검출 키워드 클릭", value=f"{hit['클릭수'].sum():,.0f}", unit="회")])
        st.write("")
        if hit.empty:
            empty_state("검출된 키워드가 없습니다", "조건에 맞는 광고비 누수 키워드가 없습니다.")
            return
        hit = hit.copy()
        hit.insert(0, "선택", False)
        edited = st.data_editor(hit, hide_index=True, width="stretch", height=360, key="waste_editor",
                                disabled=[c for c in hit.columns if c != "선택"],
                                column_config={"선택": st.column_config.CheckboxColumn("선택", default=False),
                                               "광고비(원)": NUM(format="localized"), "노출수": NUM(format="localized"),
                                               "클릭수": NUM(format="localized")})
        sel = edited[edited["선택"]].drop(columns="선택")
        st.download_button(f"선택한 키워드 CSV 내려받기 ({len(sel)}건)", sel.to_csv(index=False).encode("utf-8-sig"),
                           file_name="waste_keywords_selected.csv", mime="text/csv", key="waste_sel_csv",
                           disabled=sel.empty)
        tail = ("내려받은 키워드ID로 naver_ad_onoff.py 등 기존 스크립트에서 OFF 처리하세요." if nav.is_admin()
                else "내려받은 키워드는 네이버 광고 시스템에서 OFF 처리합니다.")
        st.markdown(f'<div class="am-foot">이 화면은 네이버 광고에 직접 명령을 보내지 않습니다. {tail}</div>',
                    unsafe_allow_html=True)


def render():
    data = nav.data()
    f = filter_bar(data, export_name="waste_keywords")
    _, _, kw = apply_filters(data, f)
    page_title("비효율 키워드 제어", "판매 불가 상품 키워드와 광고비 누수 키워드를 찾아 정리합니다")
    _soldout_card()
    _pattern_card(kw)
