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

import hashlib
import hmac
import json
import os
import secrets
import tempfile
import time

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
    # 이 PC(localhost) 로그인 계정: {"id", "salt", "hash"}. 없으면 첫 접속 때 만들게 한다. 비밀번호 원문은 저장하지 않는다.
    "local_login": None,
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
        lg = cfg.get("local_login")
        if not lg:
            return {"kind": "local_setup", "email": "", "name": "계정 만들기 필요"}
        if st.session_state.get("local_authed") != lg["id"] and _cookie_ok(lg["id"]):
            st.session_state["local_authed"] = lg["id"]
        if st.session_state.get("local_authed") != lg["id"]:
            return {"kind": "local_locked", "email": "", "name": "로그인 필요"}
        return {"kind": "local", "email": "", "name": f"{lg['id']} (관리자)"}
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


# ── 이 PC(localhost) 아이디/비밀번호 로그인 ──
def _hash_pw(pw: str, salt: str) -> str:
    return hashlib.pbkdf2_hmac("sha256", pw.encode("utf-8"), bytes.fromhex(salt), 200_000).hex()


_COOKIE = "am_local_auth"
_REMEMBER_SEC = 12 * 3600  # 로그인 유지 시간 (새로고침해도 유지, 서버를 재시작하면 다시 로그인)


@st.cache_resource
def _remembered() -> dict:
    return {}  # {토큰: 만료 시각} — 서버 메모리에만 있고 파일에는 남기지 않는다


def _cookie_ok(login_id: str) -> bool:
    tok = st.context.cookies.get(_COOKIE) or ""
    mem = _remembered()
    exp = mem.get(tok)
    if exp and exp > time.time() and tok.split(".", 1)[0] == hashlib.sha256(login_id.encode()).hexdigest()[:8]:
        return True
    return False


def _remember_js() -> str:
    login_id = st.session_state["local_authed"]
    tok = hashlib.sha256(login_id.encode()).hexdigest()[:8] + "." + secrets.token_urlsafe(24)
    _remembered()[tok] = time.time() + _REMEMBER_SEC
    return (f"<script>window.parent.document.cookie='{_COOKIE}={tok}; max-age={_REMEMBER_SEC}; path=/; SameSite=Strict';</script>")


@st.cache_resource
def _fail_state() -> dict:
    return {"n": 0, "until": 0.0}  # 프로세스 전체 공용 (새로고침해도 초기화되지 않음)


_GATE_CSS = """<style>
[data-testid="stAppViewContainer"] { background: radial-gradient(circle at 30% 20%, #1e4565 0%, #0f172a 70%); }
[data-testid="stHeader"], [data-testid="stSidebar"], [data-testid="stSidebarCollapsedControl"] { display: none; }
div[data-testid="stModal"] > div:first-child, div[role="dialog"] ~ div { backdrop-filter: blur(6px); }
</style>"""


def _finish_login():
    import streamlit.components.v1 as components
    components.html(_remember_js(), height=0)
    time.sleep(1.0)  # 브라우저가 쿠키를 심을 시간
    st.rerun()


@st.dialog("AD MONITOR 관리자 인증", dismissible=False)
def _login_dialog(user: dict, cfg: dict):
    setup = user["kind"] == "local_setup"
    if setup:
        st.caption("처음 접속입니다. 이 PC용 관리자 아이디와 비밀번호(숫자 4자리)를 만들어 주세요. 비밀번호는 암호화되어 저장됩니다.")
    else:
        st.caption("대시보드 조회를 위해 관리자 로그인을 진행해 주세요.")
    fs = _fail_state()
    with st.form("local_gate", border=False):
        uid = st.text_input("관리자 아이디", placeholder="아이디 입력")
        pw = st.text_input("비밀번호", type="password", max_chars=4, placeholder="숫자 4자리")
        pw2 = st.text_input("비밀번호 확인", type="password", max_chars=4, placeholder="다시 입력") if setup else None
        go = st.form_submit_button("계정 만들기" if setup else "로그인", type="primary", use_container_width=True)
    if not go:
        return
    if setup:
        if not uid.strip() or not (len(pw) == 4 and pw.isdigit()):
            st.error("아이디를 입력하고 비밀번호는 숫자 4자리로 해 주세요.")
        elif pw != pw2:
            st.error("비밀번호 확인이 다릅니다.")
        else:
            salt = secrets.token_hex(16)
            cfg["local_login"] = {"id": uid.strip(), "salt": salt, "hash": _hash_pw(pw, salt)}
            save_config(cfg)
            st.session_state["local_authed"] = uid.strip()
            _finish_login()
        return
    wait = fs["until"] - time.time()
    if wait > 0:
        st.error(f"실패가 반복되어 잠겼습니다. {int(wait) + 1}초 뒤에 다시 시도해 주세요.")
        return
    lg = cfg["local_login"]
    ok = hmac.compare_digest(uid.strip(), lg["id"]) & hmac.compare_digest(_hash_pw(pw, lg["salt"]), lg["hash"])
    if ok:
        fs["n"] = 0
        st.session_state["local_authed"] = lg["id"]
        _finish_login()
    fs["n"] += 1
    if fs["n"] >= 5:  # 4자리 비밀번호 대비: 연속 5회 실패 시 60초 잠금
        fs["n"], fs["until"] = 0, time.time() + 60
        st.error("5회 연속 실패했습니다. 60초 동안 잠깁니다.")
    else:
        st.error("아이디 또는 비밀번호가 올바르지 않습니다.")


def render_local_login(user: dict, cfg: dict):
    """로그인(또는 최초 계정 만들기) 팝업. 통과하기 전에는 호출한 쪽이 st.stop()으로 멈춘다."""
    st.markdown(_GATE_CSS, unsafe_allow_html=True)
    _login_dialog(user, cfg)


def local_logout():
    tok = st.context.cookies.get(_COOKIE) or ""
    _remembered().pop(tok, None)
    st.session_state.pop("local_authed", None)
