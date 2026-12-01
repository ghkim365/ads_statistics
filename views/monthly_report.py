# -*- coding: utf-8 -*-
"""
views/monthly_report.py — 월간 성과 보고서 (광고 대행업체와 같은 보고서를 화면에서 함께 본다)

report/ 폴더의 공유용 보고서만 보여 준다 (이름 규칙으로 고른다).
- 경영 보고 슬라이드:  *광고성과보고.html   (인쇄용 · 방향키로 넘김)
- 전 직원 공유 문서:    *온라인광고현황.html
설정 안내서 등 내부 문서는 이 화면에 나오지 않는다.
"""

import glob
import os
import re

import streamlit as st
import streamlit.components.v1 as components

from core.data import BASE_DIR
from ui.components import empty_state, info_banner, page_title

REPORT_DIR = os.path.join(BASE_DIR, "report")
KINDS = [  # (파일 이름 끝, 형식, 화면 높이, 스크롤)
    ("광고성과보고.html", "슬라이드", 820, False),
    ("온라인광고현황.html", "문서", 1400, True),
]


def _title(path, fallback):
    """보고서 HTML의 <title>을 표시 이름으로 쓴다 (없으면 파일 이름)."""
    try:
        with open(path, encoding="utf-8") as f:
            m = re.search(r"<title>([^<]+)</title>", f.read(4000))
        return m.group(1).strip() if m else fallback
    except OSError:
        return fallback


def _reports():
    out = []
    for suffix, kind, height, scroll in KINDS:
        for path in glob.glob(os.path.join(REPORT_DIR, f"*{suffix}")):
            name = os.path.basename(path)
            m = re.search(r"_(\d{8})_", name)
            d = m.group(1) if m else ""
            day = f"{d[:4]}. {int(d[4:6])}. {int(d[6:])}." if d else ""
            title = _title(path, name.rsplit("_", 1)[-1].removesuffix(".html"))
            out.append(dict(path=path, name=name, day=day, label=f"{day} · {title} ({kind})",
                            height=height, scroll=scroll))
    return sorted(out, key=lambda r: r["name"], reverse=True)


def render():
    page_title("월간 성과 보고서", "경영 보고 · 전 직원 공유 자료를 같은 화면에서 확인")
    reports = _reports()
    if not reports:
        empty_state("보고서 없음", "report 폴더에 공유용 보고서가 아직 없습니다.")
        return
    c1, c2 = st.columns([4, 1.2], vertical_alignment="bottom")
    labels = [r["label"] for r in reports]
    sel = c1.selectbox("보고서", labels, key="mr_pick")
    pick = reports[labels.index(sel) if sel in labels else 0]
    with open(pick["path"], encoding="utf-8") as f:
        html = f.read()
    c2.download_button("HTML 내려받기", html.encode("utf-8"), file_name=pick["name"], mime="text/html",
                       use_container_width=True)
    if pick["name"].endswith("광고성과보고.html"):
        info_banner("슬라이드 양옆의 ‹ › 버튼이나 아래 점을 눌러 넘깁니다 · 인쇄는 내려받은 파일을 브라우저에서 열고 Ctrl+P")
    components.html(html, height=pick["height"], scrolling=pick["scroll"])
