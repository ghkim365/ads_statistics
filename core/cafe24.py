# -*- coding: utf-8 -*-
"""
core/cafe24.py — 카페24 API 연결 상태 확인 (읽기 전용, 토큰 갱신·저장 없음)

주의: cafe24_analytics_collector.fetch_cafe24_channel_breakdown()은 주문이 0건이면 고정 벤치마크 값을,
매체 구분이 안 되면 고정 비율(49.1% / 46.5% / 4.4%)로 나눈 값을 돌려준다. 리뉴얼 화면에서는 이 함수를 쓰지 않는다.
"""

import datetime

import requests
import streamlit as st

from cafe24_analytics_collector import load_cafe24_config


@st.cache_data(ttl=600, show_spinner=False)
def token_status() -> dict:
    """→ dict(ok: bool, code: 'ok'|'no_config'|'invalid_token'|'http_XXX'|'error', msg: str)"""
    cfg = load_cafe24_config()
    if not (cfg.get("mall_id") and cfg.get("access_token")):
        return dict(ok=False, code="no_config", msg="_COMMON/cafe24_api_config.json 에 토큰이 없습니다.")
    today = datetime.date.today().isoformat()
    try:
        r = requests.get(f"https://{cfg['mall_id']}.cafe24api.com/api/v2/admin/orders",
                         headers={"Authorization": f"Bearer {cfg['access_token']}", "Content-Type": "application/json"},
                         params={"start_date": today, "end_date": today, "limit": 1}, timeout=8)
    except Exception as e:
        return dict(ok=False, code="error", msg=f"카페24 API에 연결하지 못했습니다 ({type(e).__name__}).")
    if r.status_code == 200:
        return dict(ok=True, code="ok", msg="연결됨")
    if r.status_code == 401:
        return dict(ok=False, code="invalid_token",
                    msg="카페24 접근 토큰이 만료됐습니다. cafe24_token_exchange.py로 다시 인증해야 합니다.")
    return dict(ok=False, code=f"http_{r.status_code}", msg=f"카페24 API 응답 오류 (HTTP {r.status_code}).")


@st.cache_data(ttl=600)
def snapshot() -> dict:
    """data/cafe24_snapshot_*.json 중 최신 파일 (캡처 화면에서 옮긴 고정값). 없으면 {}."""
    import glob
    import json
    import os
    base = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data")
    files = sorted(glob.glob(os.path.join(base, "cafe24_snapshot_*.json")))
    if not files:
        return {}
    with open(files[-1], encoding="utf-8") as f:
        return json.load(f)


def snapshot_section(key: str) -> dict:
    """스냅샷의 한 페이지 분량 + 안내 배너. 없으면 {}."""
    from ui.components import info_banner
    snap = snapshot()
    sec = snap.get(key, {})
    if sec:
        info_banner(f"아래 '카페24 스냅샷' 카드는 카페24 화면 캡처({snap.get('captured_at', '')})에서 옮긴 고정값입니다 · "
                    f"조회 기간 {sec.get('period', '')} · 상단 기간 필터와 무관 · API 재연결 후 실시간 값으로 바뀝니다.")
    return sec


def premium_note(sec: dict):
    from ui.components import esc
    locked = sec.get("premium_locked") or []
    if locked:
        st.markdown('<div class="am-foot">카페24 Premium 전용이라 현재 요금제에서는 볼 수 없는 항목: '
                    + ", ".join(esc(x) for x in locked) + "</div>", unsafe_allow_html=True)


def notice(what: str):
    """카페24 데이터가 필요한 카드 위에 띄우는 안내. 연결돼 있으면 아무것도 표시하지 않는다."""
    from ui.components import info_banner
    s = token_status()
    if not s["ok"]:
        info_banner(f"{what}은(는) 카페24 애널리틱스 데이터가 필요합니다. 현재 상태: {s['msg']}")
    return s["ok"]
