# -*- coding: utf-8 -*-
"""
views/agency_guide.py — 이용 안내 (광고 대행업체용 'AD MONITOR 운영' 메뉴 설명서)

원본: manual/ads_statistics_manual_AD_MONITOR_운영_이용안내.html (A4 인쇄 가능, 대시보드와 같은 글꼴·카드 스타일)
화면을 바꾸면 이 안내서도 함께 고친다.
"""

import os

import streamlit as st
import streamlit.components.v1 as components

from core.data import BASE_DIR
from ui.components import empty_state, page_title

GUIDE_PATH = os.path.join(BASE_DIR, "manual", "ads_statistics_manual_AD_MONITOR_운영_이용안내.html")


def render():
    page_title("이용 안내", "AD MONITOR 운영 메뉴 사용법 · 접속 방법 · 함께 일하는 방식")
    if not os.path.exists(GUIDE_PATH):
        empty_state("안내서 없음", "manual 폴더에 이용 안내 파일이 없습니다.")
        return
    with open(GUIDE_PATH, encoding="utf-8") as f:
        html = f.read()
    st.download_button("안내서 내려받기 (HTML · 인쇄 가능)", html.encode("utf-8"),
                       file_name=os.path.basename(GUIDE_PATH), mime="text/html")
    components.html(html, height=1500, scrolling=True)
