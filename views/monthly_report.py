# -*- coding: utf-8 -*-
"""
views/monthly_report.py — 월간 성과 보고서 (광고 대행업체와 같은 보고서를 화면에서 함께 본다)

report/ 폴더의 공유용 보고서만 보여 준다 (이름 규칙으로 고른다).
- 성과 보고 슬라이드:  *광고성과보고.html   (인쇄용 · 방향키로 넘김)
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
    ("광고성과보고.html", "슬라이드", 660, False),
    ("온라인광고현황.html", "문서", 1400, True),
]

# 대시보드 안에서 열 때만 덧입히는 스타일 (ui/theme.css와 같은 글꼴·글자 크기·카드 모양).
# 보고서 파일은 그대로 두므로 인쇄·PDF·파일로 열 때는 원래 발표용 크기가 유지된다.
_EMBED_COMMON = """
@import url('https://fonts.googleapis.com/css2?family=Noto+Sans+KR:wght@400;500;700&display=swap');
body { font-family: 'Noto Sans KR', 'Apple SD Gothic Neo', 'Malgun Gothic', sans-serif !important;
       background: #F4F6F9 !important; color: #1F2633; }
:root { --surface-0: #F4F6F9; --text-primary: #1F2633; --text-secondary: #5F6878; --line: #E3E6EB; }
"""
EMBED_CSS = {
    # 슬라이드: 대시보드 안에서는 1280×720 캔버스 확대·축소를 끄고(글자가 화면 폭 따라 커지지 않게)
    # 본문 폭에 맞춰 다시 배치한 뒤, 글자는 대시보드 기준(제목 20 · 카드 제목 15 · 본문 12~13px)으로 고정한다.
    "슬라이드": _EMBED_COMMON + """
.stage { inset: 0 64px 48px 64px !important; }
.deck { left: 0 !important; top: 0 !important; width: 100% !important; height: 100% !important; transform: none !important; }
.slide { box-shadow: none !important; border: 1px solid #E3E6EB; border-radius: 10px !important; padding: 26px 32px 20px !important; }
.arrow-btn { width: 40px !important; height: 40px !important; font-size: 22px !important; top: calc(50% - 44px) !important; }
.arrow-btn.prev { left: 10px !important; } .arrow-btn.next { right: 10px !important; }
.pager { bottom: 10px !important; } .pager .hint { display: none; }
.eyebrow { font-size: 12px; margin-bottom: 6px; } h2 { font-size: 20px; } .sub { font-size: 13px; }
.body { margin-top: 18px !important; gap: 24px !important; }
.cover { padding: 40px 48px !important; } .cover h1 { font-size: 30px; margin: 4px 0 12px; } .cover p { font-size: 14px; }
.cover .meta { margin-top: 32px; font-size: 12px; } .cover .meta b { font-size: 14px; }
.cover-next { margin-top: 28px; font-size: 13px; padding: 8px 18px; }
.kpis { gap: 12px; } .kpi { padding: 14px 16px 12px; } .kpi .l { font-size: 12px; } .kpi .v { font-size: 22px; margin: 4px 0 2px; }
.kpi .v small { font-size: 12px; } .kpi .d { font-size: 12px; }
.takeaways { margin-top: 18px; gap: 8px; } .take { font-size: 13.5px; gap: 10px; } .take i { width: 22px; height: 22px; font-size: 12px; }
.card h3 { font-size: 15px; } .card .cap, .legend { font-size: 12px; }
.side { width: 280px; gap: 10px; } .point b { font-size: 13.5px; } .point p, .note { font-size: 12.5px; }
.node { padding: 12px; } .node .t { font-size: 13.5px; } .node .s { font-size: 12px; } .rowlab { font-size: 13px; width: 70px; }
.acts { gap: 12px; } .act { padding: 14px; } .act .n { font-size: 22px; } .act .t { font-size: 13.5px; } .act .s { font-size: 12px; }
.decide { margin-top: 16px; padding: 14px 18px; } .decide h4 { font-size: 14px; } .decide ol { font-size: 13px; }
table { font-size: 12.5px; } th, td { padding: 6px 8px; } .foot { font-size: 11px; padding-top: 10px; }
""",
    "문서": _EMBED_COMMON + """
.page { max-width: none !important; margin: 0 !important; box-shadow: none !important;
        border: 1px solid #E3E6EB; border-radius: 10px; padding: 32px 40px !important; }
h1 { font-size: 22px !important; } h2 { font-size: 17px !important; margin-top: 30px !important; }
.lead, p { font-size: 13.5px !important; } .kicker, .meta { font-size: 12.5px !important; }
.summary ul, .summary h3 { font-size: 13.5px !important; } .kpi .v { font-size: 22px !important; }
.kpi .l, .kpi .d { font-size: 12px !important; } .figure h3 { font-size: 15px !important; }
table { font-size: 13px !important; }
""",
}


def _embed(html, kind):
    css = EMBED_CSS.get(kind)
    return html.replace("</head>", f"<style>{css}</style></head>", 1) if css else html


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
                            height=height, scroll=scroll, kind=kind))
    return sorted(out, key=lambda r: r["name"], reverse=True)


def render():
    page_title("월간 성과 보고서", "월간 성과 보고 · 전 직원 공유 자료")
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
    components.html(_embed(html, pick["kind"]), height=pick["height"], scrolling=pick["scroll"])
