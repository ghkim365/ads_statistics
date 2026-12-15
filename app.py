# -*- coding: utf-8 -*-
"""
app.py — AD MONITOR 리뉴얼 진입점 (카페24 애널리틱스형 멀티페이지)
실행: python -m streamlit run app.py --server.port 8508

- 기존 dashboard.py는 그대로 두고 '기존 AD MONITOR' 메뉴로 연결한다 (삭제하지 않음).
- 인계서: renewal/renewal_handoff_for_claude_code.md
"""

import os
import sys

import streamlit as st

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from ui import nav  # noqa: E402
from ui.components import (inject_theme, keep_filter_state, sidebar_brand, sidebar_sources,  # noqa: E402
                           search_header, theme_watcher)
from core import access  # noqa: E402
from views import (access_admin, agency_guide, attribution, bid_monitor, cafe24_pages, channel_path, custom, funnel, home,  # noqa: E402
                   keyword_refine, keyword_trend, monthly_report, reports, sales, search, settings_pages, shopping,
                   utm, waste_keywords)

_BRAND = os.path.join(os.path.dirname(os.path.abspath(__file__)), "ui", "brand")
st.set_page_config(page_title="AD MONITOR", page_icon=os.path.join(_BRAND, "admonitor-favicon.png"), layout="wide", initial_sidebar_state="expanded")
keep_filter_state()
# 좌측 상단 로고 (사이드바 펼침: 로고+글자 / 접힘: 심볼만)
st.logo(os.path.join(_BRAND, "admonitor-lockup-new-on-dark.svg"), size="large",
        icon_image=os.path.join(_BRAND, "admonitor-favicon.png"))


def C(key, title, fn):
    page = st.Page(fn, title=title, url_path=key)
    nav.PAGES[key] = page
    return page


home_page = st.Page(home.render, title="대시보드", url_path="home", default=True)
legacy_page = st.Page("dashboard.py", title="기존 AD MONITOR (전체 탭)", url_path="legacy")
sales_page = st.Page(sales.render, title="매출 분석", url_path="sales")
shop_page = st.Page(shopping.render, title="쇼핑 효율", url_path="shopping")
bid_page = st.Page(bid_monitor.render, title="파워링크 입찰 모니터링", url_path="bid_monitor")
waste_page = st.Page(waste_keywords.render, title="비효율 키워드 제어", url_path="waste_keywords")
channel_page = st.Page(channel_path.render, title="채널 경로 분석", url_path="channel_path")
attribution_page = st.Page(attribution.render, title="기여 모델 분석", url_path="attribution")
utm_page = st.Page(utm.render, title="UTM 분석", url_path="utm")
nav.PAGES.update(home=home_page, legacy=legacy_page, sales=sales_page, shopping=shop_page,
                 bid_monitor=bid_page, waste=waste_page, channel_path=channel_page,
                 attribution=attribution_page, utm=utm_page)

sections = {
    "AD MONITOR 운영": [C("guide", "이용 안내", agency_guide.render),
                        C("monthly_report", "월간 성과 보고서", monthly_report.render),
                        shop_page, bid_page, waste_page,
                        C("keyword_trend", "키워드 트렌드", keyword_trend.render),
                        C("keyword_refine", "파워링크 키워드 정제", keyword_refine.render)],
    "광고 애널리틱스": [home_page, C("search", "통합 검색", search.render)],
    "리포트": [
        C("realtime", "실시간 리포트", reports.realtime),
        C("daily", "데일리 리포트", reports.daily),
        C("ai_report", "AI 리포트 (BETA)", reports.ai_report),
    ],
    "맞춤 분석": [C("custom", "맞춤 분석", custom.render)],
    "광고 채널 분석": [
        channel_page, attribution_page, utm_page,
    ],
    "구매 · 매출 · 유입": [
        C("funnel", "구매 퍼널 분석", funnel.render),
        sales_page,
        C("inflow", "유입 분석", cafe24_pages.inflow),
    ],
    "고객 분석": [
        C("visitors", "방문자 분석", cafe24_pages.visitors),
        C("buyers", "구매자 분석", cafe24_pages.buyers),
    ],
    "상품 분석": [
        C("products", "상품 분석", cafe24_pages.products),
        C("categories", "상품분류 분석", cafe24_pages.categories),
    ],
    "사이트 분석": [
        C("flow", "이동 경로 분석", cafe24_pages.flow),
        C("dwell", "체류 분석 · API 미제공", cafe24_pages.dwell),
    ],
    "설정": [
        C("plan", "서비스 플랜", settings_pages.plan),
        C("utm_manager", "UTM 매니저", settings_pages.utm_manager),
        C("exclude_ip", "제외 IP 관리", settings_pages.exclude_ip),
    ],
    "기타 채널": [
        C("brand_app", "브랜드앱 분석 · 미운영", settings_pages.brand_app),
        C("google_yt", "구글 & 유튜브", settings_pages.google_yt),
    ],
    # 옛 대시보드 전체(모든 탭)가 한 페이지에 있어 별도 카테고리로 분리 — 권한 관리에서 사람별로 따로 허용
    "기존 화면": [legacy_page],
}

# ── 접속자별 메뉴 권한 (core/access.py · 설정은 관리자 > 접속자 권한 관리) ──
_acfg = access.load_config()
_real_user = access.current_user(_acfg)
if _real_user["kind"] in ("local_setup", "local_locked"):  # 이 PC 접속도 로그인해야 열린다
    access.render_local_login(_real_user, _acfg)
    st.stop()
nav.SECTION_NAMES = list(sections)
# 미리보기(데모 모드): 관리자가 권한 관리 화면에서 고른 사람 기준으로 메뉴를 보여 준다 (설정 파일은 안 바뀜)
_preview = st.session_state.get("am_preview") if access.is_admin(_real_user, _acfg) else None
if _preview:
    nav.USER = {"kind": "preview", "email": "", "name": _preview["name"]}
    _allowed = [k for k in sections if _preview["sections"] is None or k in _preview["sections"]]
else:
    nav.USER = _real_user
    _allowed = access.allowed_sections(nav.USER, _acfg, list(sections))
sections = {k: v for k, v in sections.items() if k in _allowed}
if not _preview and access.is_admin(nav.USER, _acfg):
    sections[nav.ADMIN_SECTION] = [C("access_admin", "접속자 권한 관리", access_admin.render)]
_visible = {id(p) for pages in sections.values() for p in pages}
nav.ALLOWED = {k for k, p in nav.PAGES.items() if id(p) in _visible}
if not sections:
    def _no_access():
        st.title("접근 권한 없음")
        st.info(f"{nav.USER['name']} 계정에 열람이 허용된 메뉴가 없습니다. 관리자에게 권한을 요청해 주세요.")
    sections = {"": [st.Page(_no_access, title="접근 권한 없음", url_path="no_access", default=True)]}
# 기본 화면(대시보드)이 권한 밖이면 Streamlit이 첫 허용 메뉴를 기본 화면으로 쓴다

pg = st.navigation(sections, position="sidebar", expanded=True)

# 접속 계정 표시 (외부 로그인 사용자는 로그아웃 링크도)
with st.sidebar:
    if _real_user["kind"] == "email":
        st.caption(f"👤 {_real_user['name']} · {_real_user['email']}  \n"
                   "[로그아웃](/cdn-cgi/access/logout)")
    else:
        st.caption(f"👤 {_real_user['name']}")
        if _real_user["kind"] == "local" and st.button("로그아웃", key="local_logout"):
            access.local_logout()
            st.rerun()

if _preview:
    with st.sidebar:
        st.warning(f"👀 미리보기 중: {_preview['name']}")
        if st.button("미리보기 끝내기", key="am_preview_exit"):
            del st.session_state["am_preview"]
            st.rerun()  # 관리자 메뉴가 다시 생긴다 (관리자 > 접속자 권한 관리)

if pg.url_path not in ("legacy", "no_access"):  # 기존 화면은 자체 테마(다크/라이트)를 그대로 쓴다
    inject_theme()
    sidebar_brand()
    sidebar_sources(nav.data())
    theme_watcher()
    search_header()

pg.run()
