# -*- coding: utf-8 -*-
"""
core/access.py — 접속자별 메뉴(카테고리) 권한

접속자 구분
- 이 PC에서 localhost:8508 로 연 경우 → 관리자 (모든 메뉴 + 권한 관리)
- 외부 주소(Cloudflare Tunnel)로 들어온 경우
    · Cloudflare Access(이메일 로그인)를 켜고 '인증 도메인'을 설정하면 → 로그인한 이메일로 구분
      (머리글을 그대로 믿지 않고 Cloudflare에 토큰을 물어 확인한다: /cdn-cgi/access/get-identity)
    · 그 전까지는 → '미인증 방문자' (기본 허용 메뉴만)

설정 파일: data/access_control.json  (.gitignore의 *.json 규칙으로 GitHub에 올라가지 않음 — 이메일 포함)
"""

import json
import os
import tempfile

import requests
import streamlit as st

from core.data import BASE_DIR

ACCESS_FILE = os.path.join(BASE_DIR, "data", "access_control.json")

DEFAULT_CONFIG = {
    # Cloudflare Access를 켠 외부 주소 (예: fursys-ads.ramines.com). 비워 두면 이메일 구분을 하지 않는다.
    "cf_access_domain": "",
    # 관리자 이메일 (외부에서도 모든 메뉴 + 권한 관리)
    "admins": [],
    # 등록된 사용자: {이메일: {"name": 이름, "sections": [허용 카테고리...]}}
    "users": {},
    # 미인증 방문자·미등록 이메일에게 보여줄 카테고리. None이면 전체(기존과 같은 동작).
    "default_sections": None,
}


def load_config() -> dict:
    cfg = json.loads(json.dumps(DEFAULT_CONFIG))
    try:
        with open(ACCESS_FILE, encoding="utf-8") as f:
            cfg.update(json.load(f))
    except FileNotFoundError:
        pass
    except (OSError, ValueError) as e:
        st.warning(f"권한 설정 파일을 읽지 못해 기본값을 씁니다: {e}")
    return cfg


def save_config(cfg: dict):
    os.makedirs(os.path.dirname(ACCESS_FILE), exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=os.path.dirname(ACCESS_FILE), suffix=".tmp")
    with os.fdopen(fd, "w", encoding="utf-8") as f:
        json.dump(cfg, f, ensure_ascii=False, indent=2)
    os.replace(tmp, ACCESS_FILE)


@st.cache_data(ttl=600, show_spinner=False)
def _cf_identity_email(domain: str, token: str) -> str:
    """Cloudflare Access 토큰이 진짜인지 Cloudflare에 물어 이메일을 받는다 (10분 캐시)."""
    try:
        r = requests.get(f"https://{domain}/cdn-cgi/access/get-identity",
                         cookies={"CF_Authorization": token}, timeout=8)
        if r.ok:
            return str(r.json().get("email") or "").strip().lower()
    except (requests.RequestException, ValueError):
        pass
    return ""


def current_user(cfg: dict) -> dict:
    """{'kind': 'local'|'email'|'anonymous', 'email': str, 'name': str}"""
    h = st.context.headers
    via_cloudflare = bool(h.get("Cf-Ray") or h.get("Cf-Connecting-Ip"))
    host = (h.get("Host") or "").split(":")[0].lower()
    if not via_cloudflare and host in ("localhost", "127.0.0.1", "::1", "[::1]"):
        return {"kind": "local", "email": "", "name": "이 PC (관리자)"}
    domain = (cfg.get("cf_access_domain") or "").strip()
    token = h.get("Cf-Access-Jwt-Assertion") or ""
    if domain and token:
        email = _cf_identity_email(domain, token)
        if email:
            name = (cfg.get("users", {}).get(email) or {}).get("name") or email
            return {"kind": "email", "email": email, "name": name}
    return {"kind": "anonymous", "email": "", "name": "미인증 방문자"}


def is_admin(user: dict, cfg: dict) -> bool:
    return user["kind"] == "local" or (user["kind"] == "email" and user["email"] in
                                       [a.strip().lower() for a in cfg.get("admins", [])])


def allowed_sections(user: dict, cfg: dict, all_sections: list) -> list:
    """허용 카테고리 목록 (all_sections 순서 유지)."""
    if is_admin(user, cfg):
        return list(all_sections)
    allow = None
    if user["kind"] == "email" and user["email"] in cfg.get("users", {}):
        allow = cfg["users"][user["email"]].get("sections") or []
    else:
        allow = cfg.get("default_sections")
    if allow is None:
        return list(all_sections)
    return [s for s in all_sections if s in allow]
