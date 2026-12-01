# -*- coding: utf-8 -*-
"""
views/agency_guide.py — 이용 안내 (광고 대행업체용 'AD MONITOR 운영' 메뉴 설명서)

원본: manual/ads_statistics_manual_AD_MONITOR_운영_이용안내.html (+ manual/img/guide_*.jpg 화면 캡처)
- 대시보드에서는 상자(iframe) 없이 본문 폭 전체로 펼친다 → 스크롤 한 겹, 다른 화면과 같은 폭
- 원본의 스타일은 .guide 안으로 한정돼 있어 대시보드의 다른 부분에 영향을 주지 않는다
- 이미지는 data URI로 바꿔 넣는다 (Streamlit이 manual 폴더를 직접 내보내지 않으므로)
화면을 바꾸면 이 안내서와 캡처도 함께 고친다.
"""

import base64
import os
import re

import streamlit as st

from core.data import BASE_DIR
from ui.components import empty_state, page_title

MANUAL_DIR = os.path.join(BASE_DIR, "manual")
GUIDE_PATH = os.path.join(MANUAL_DIR, "ads_statistics_manual_AD_MONITOR_운영_이용안내.html")


def _inline_images(html: str) -> str:
    def repl(m):
        path = os.path.join(MANUAL_DIR, m.group(1).replace("/", os.sep))
        try:
            with open(path, "rb") as f:
                return f'src="data:image/jpeg;base64,{base64.b64encode(f.read()).decode()}"'
        except OSError:
            return m.group(0)
    return re.sub(r'src="(img/[^"]+)"', repl, html)


@st.cache_data(show_spinner=False)
def _load(mtime: float):
    with open(GUIDE_PATH, encoding="utf-8") as f:
        full = _inline_images(f.read())
    style = re.search(r"<style>(.*?)</style>", full, re.S)
    body = re.search(r"<!--GUIDE-->(.*?)<!--/GUIDE-->", full, re.S)
    return full, (style.group(1) if style else ""), (body.group(1) if body else "")


def render():
    page_title("이용 안내", "AD MONITOR 운영 메뉴 사용법 · 접속 방법 · 함께 일하는 방식", show_flag=False)
    if not os.path.exists(GUIDE_PATH):
        empty_state("안내서 없음", "manual 폴더에 이용 안내 파일이 없습니다.")
        return
    full, style, body = _load(os.path.getmtime(GUIDE_PATH))
    st.download_button("안내서 내려받기 (HTML · 그림 포함 · 인쇄 가능)", full.encode("utf-8"),
                       file_name=os.path.basename(GUIDE_PATH), mime="text/html")
    st.html(f"<style>{style}</style>{body}")
