# -*- coding: utf-8 -*-
"""ui/nav.py — 페이지 레지스트리와 공통 데이터 접근. app.py가 PAGES를 채운다."""

import streamlit as st

from core.data import AdData, collect_stamp, load_ad_data

PAGES = {}


def page(key):
    return PAGES[key]


@st.cache_data(ttl=600, show_spinner="구글 시트 데이터를 불러오는 중...")
def _cached(stamp: float) -> AdData:
    return load_ad_data(stamp)


def data() -> AdData:
    # 수집이 끝나 logs/collector_done.txt 시각이 바뀌면 캐시를 건너뛰고 새로 읽는다
    return _cached(collect_stamp())
