# -*- coding: utf-8 -*-
"""
core/cafe24.py — 카페24 API 연결 상태 확인 + 카페24 애널리틱스 조회 (읽기 전용)
analytics()는 토큰이 만료(401)되면 갱신 토큰으로 새 토큰을 받아 _COMMON/cafe24_api_config.json 에 저장한다.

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


# ─────────────────────────────────────────────
# 카페24 애널리틱스 API (실시간 값) — 2026-12-01 재연결 후 추가
#   https://ca-api.cafe24data.com/<endpoint>?mall_id&start_date&end_date&limit&offset
#   쓸 수 있는 endpoint: visitors/view·unique·pageview, pages/view, visitpaths/domains·domainsales·adsales·
#   keywords·keywordsales, sales/times·orderdetails, members/sales, products/view·sales, carts/action
#   (체류시간·연령·지역·분류별 집계 API는 없음)
# ─────────────────────────────────────────────
CA_BASE = "https://ca-api.cafe24data.com"


@st.cache_data(ttl=600, show_spinner="카페24 데이터를 불러오는 중...")
def analytics(endpoint: str, start: str, end: str) -> tuple:
    """→ (rows: list[dict], error: str). 401이면 갱신 토큰으로 한 번 다시 시도한다(설정 파일의 토큰이 바뀜)."""
    import time
    from cafe24_analytics_collector import refresh_access_token
    cfg = load_cafe24_config()
    token, mall = cfg.get("access_token"), cfg.get("mall_id")
    if not token:
        return [], "카페24 토큰이 없습니다. 재인증이 필요합니다."
    rows, offset = [], 0
    while True:
        params = {"mall_id": mall, "start_date": start, "end_date": end, "limit": 1000, "offset": offset}
        r = None
        for attempt in range(4):
            try:
                r = requests.get(f"{CA_BASE}/{endpoint}", params=params, timeout=30,
                                 headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json"})
            except requests.RequestException as e:
                return rows, f"카페24 애널리틱스에 연결하지 못했습니다 ({type(e).__name__})."
            if r.status_code == 401 and attempt == 0:
                token = refresh_access_token()
                if not token:
                    return rows, "카페24 토큰이 만료됐고 갱신에도 실패했습니다. 재인증이 필요합니다."
                continue
            if r.status_code == 429:
                time.sleep(1.5)
                continue
            break
        if r.status_code != 200:
            return rows, f"카페24 애널리틱스 응답 오류 (HTTP {r.status_code})."
        body = r.json()
        batch = next(iter(body.values()), []) if body else []
        rows += batch
        if len(batch) < 1000:
            return rows, ""
        offset += 1000


def frame(endpoint: str, start, end, num=()):
    """analytics() 결과를 (DataFrame, 오류문구)로. num: 숫자로 바꿀 열."""
    import pandas as pd
    rows, err = analytics(endpoint, str(start), str(end))
    df = pd.DataFrame(rows)
    for c in num:
        if c in df:
            df[c] = pd.to_numeric(df[c], errors="coerce").fillna(0)
    return df, err


def engine_of(domain: str) -> str:
    """유입 도메인 → 검색엔진/채널 이름"""
    d = (domain or "").lower()
    if "google" in d:
        return "구글"
    if "naver" in d:
        return "네이버"
    if "daum" in d or "kakao" in d:
        return "다음·카카오"
    if "bing" in d:
        return "빙"
    if "chatgpt" in d or "openai" in d:
        return "ChatGPT"
    if "참조" in d or not d:
        return "직접 방문(참조 없음)"
    return "기타 사이트"


PAGE_NAMES = {"/": "메인", "/index.html": "메인", "/product/list.html": "상품 목록", "/product/detail.html": "상품 상세",
              "/product/search.html": "상품 검색", "/order/basket.html": "장바구니", "/order/orderform.html": "주문서 작성",
              "/order/order_result.html": "주문 완료", "/member/login.html": "로그인", "/member/join.html": "회원가입",
              "/myshop/index.html": "마이쇼핑", "/board/index.html": "게시판",
              "/product/image_zoom2.html": "상품 이미지 확대", "/product/image_zoom.html": "상품 이미지 확대",
              "/order/basket_result.html": "장바구니 담기 완료", "/myshop/order/list.html": "주문 조회",
              "/member/agreement.html": "회원가입 약관"}


def page_name(url: str) -> str:
    u = (url or "").split("?")[0]
    if u in PAGE_NAMES:
        return PAGE_NAMES[u]
    parts = u.strip("/").split("/")
    if u.startswith("/category/") and len(parts) > 1:
        return f"분류 · {parts[1]}"
    if u.startswith("/board/") and len(parts) > 1:
        return f"게시판 · {parts[1]}"
    if u.startswith("/product/") and len(parts) > 2 and parts[-1].isdigit():
        return f"상품 상세 · {parts[1]}"
    return PAGE_NAMES.get(u, u)
