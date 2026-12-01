# -*- coding: utf-8 -*-
"""ui/nav.py — 페이지 레지스트리와 공통 데이터 접근. app.py가 PAGES를 채운다."""

import streamlit as st

from core.data import AdData, collect_stamp, load_ad_data

PAGES = {}
ALLOWED = None          # 접속자에게 허용된 페이지 key 집합 (app.py가 채움, None이면 전체)
USER = {"kind": "local", "email": "", "name": ""}
SECTION_NAMES = []      # 전체 카테고리 이름 (권한 관리 화면용)
ADMIN_SECTION = "관리자"


def is_admin() -> bool:
    """관리자(이 PC 또는 관리자 이메일)인가. 미리보기·대행업체 등은 False → 내부 파일·시트 이름과 링크를 숨긴다."""
    from core import access
    return access.is_admin(USER, access.load_config())


def page(key):
    """허용된 페이지면 st.Page, 권한 밖이면 None (링크를 숨기는 데 쓴다)."""
    if ALLOWED is not None and key not in ALLOWED:
        return None
    return PAGES[key]


def link(container, key, **kw):
    """권한이 있는 페이지일 때만 page_link를 그린다."""
    pg = page(key)
    if pg is not None:
        container.page_link(pg, **kw)


@st.cache_data(ttl=600, show_spinner="구글 시트 데이터를 불러오는 중...")
def _cached(stamp: float) -> AdData:
    return load_ad_data(stamp)


def data() -> AdData:
    # 수집이 끝나 logs/collector_done.txt 시각이 바뀌면 캐시를 건너뛰고 새로 읽는다
    return _cached(collect_stamp())
