# -*- coding: utf-8 -*-
"""
views/access_admin.py — 접속자별 권한 관리 (관리자 전용)
사용자(이메일)마다 볼 수 있는 메뉴 카테고리를 체크해 저장한다 → 사이드바 메뉴가 그만큼만 보인다.
"""

import pandas as pd
import streamlit as st

from core import access
from ui import nav
from ui.components import card, info_banner, page_title


def _matrix(cfg, sections):
    rows = []
    for email, u in cfg.get("users", {}).items():
        allow = u.get("sections") or []
        rows.append({"이메일": email, "이름": u.get("name", ""), **{s: s in allow for s in sections}})
    return pd.DataFrame(rows, columns=["이메일", "이름", *sections])


def render():
    page_title("접속자 권한 관리", "사용자별로 볼 수 있는 메뉴 카테고리를 정합니다")
    cfg = access.load_config()
    user = nav.USER
    if not access.is_admin(user, cfg):  # 메뉴에 안 보이지만 혹시 모를 직접 접근 차단
        st.error("관리자만 볼 수 있는 화면입니다.")
        return
    sections = [s for s in nav.SECTION_NAMES if s != nav.ADMIN_SECTION]

    domain = (cfg.get("cf_access_domain") or "").strip()
    info_banner(
        f"지금 접속: {user['name']} · "
        + ("이메일 구분 켜짐 (" + domain + ")" if domain else
           "이메일 구분 꺼짐 — 외부 접속자는 모두 '미인증 방문자'로 보고 아래 기본 메뉴만 보여 줍니다. "
           "Cloudflare Access(이메일 로그인)를 켠 뒤 아래 '인증 도메인'을 넣으면 사용자별 권한이 적용됩니다."))

    with card("ac_users", "사용자별 허용 카테고리",
              "행 추가(+)로 사용자를 넣고 볼 수 있는 카테고리에 체크 · 행을 지우면 사용자 삭제"):
        edited = st.data_editor(
            _matrix(cfg, sections), key="ac_matrix", num_rows="dynamic", hide_index=True, width="stretch",
            column_config={"이메일": st.column_config.TextColumn(required=True, width="medium"),
                           "이름": st.column_config.TextColumn(width="small"),
                           **{s: st.column_config.CheckboxColumn(s, default=False) for s in sections}})

    with card("ac_default", "미인증 방문자 · 미등록 이메일", "로그인 정보가 없거나 위 표에 없는 접속자에게 보여 줄 카테고리"):
        cur = cfg.get("default_sections")
        all_default = st.checkbox("전체 메뉴 보여 주기 (지금까지와 같은 동작)", value=cur is None, key="ac_def_all")
        default_sel = None if all_default else st.multiselect(
            "허용 카테고리 (아무것도 고르지 않으면 '접근 권한 없음' 화면만 보임)", sections,
            default=[s for s in (cur or []) if s in sections], key="ac_def_sel")

    with card("ac_admin", "관리자 · 인증 설정", "관리자는 모든 메뉴와 이 화면을 봅니다 (이 PC에서 localhost로 열면 항상 관리자)"):
        admins_txt = st.text_area("관리자 이메일 (한 줄에 하나)", "\n".join(cfg.get("admins", [])), key="ac_admins", height=90)
        domain_in = st.text_input("인증 도메인 (Cloudflare Access를 켠 외부 주소, 예: fursys-ads.ramines.com)",
                                  domain, key="ac_domain")

    with card("ac_preview", "미리보기 (데모 모드)",
              "저장하지 않아도 됩니다 — 지금 표에 체크한 대로 그 사람에게 메뉴가 어떻게 보이는지 이 화면에서 바로 확인"):
        targets = {"미인증 방문자 (기본 메뉴)": {"name": "미인증 방문자", "sections": default_sel}}
        for r in edited.to_dict("records"):
            email = str(r.get("이메일") or "").strip().lower()
            if email:
                nm = str(r.get("이름") or "").strip()
                targets[f"{nm} ({email})" if nm else email] = {
                    "name": nm or email, "sections": [s for s in sections if bool(r.get(s))]}
        c1, c2 = st.columns([3, 1], vertical_alignment="bottom")
        pick = c1.selectbox("누구의 화면으로 볼까요?", list(targets), key="ac_preview_pick")
        if c2.button("미리보기 시작", key="ac_preview_go", width="stretch"):
            st.session_state["am_preview"] = targets[pick]
            st.rerun()
        st.markdown('<div class="am-foot">미리보기 중에는 사이드바가 그 사람 기준으로 바뀝니다. '
                    '사이드바의 [미리보기 끝내기]를 누르면 관리자 화면으로 돌아옵니다.</div>', unsafe_allow_html=True)

    if st.button("저장", type="primary", key="ac_save"):
        users, bad = {}, []
        for r in edited.to_dict("records"):
            email = str(r.get("이메일") or "").strip().lower()
            if not email:
                continue
            if "@" not in email:
                bad.append(email)
                continue
            users[email] = {"name": str(r.get("이름") or "").strip(),
                            "sections": [s for s in sections if bool(r.get(s))]}
        if bad:
            st.error("이메일 형식이 아닌 값이 있어 저장하지 않았습니다: " + ", ".join(bad))
            return
        cfg.update(users=users, default_sections=default_sel,
                   admins=[a.strip().lower() for a in admins_txt.splitlines() if a.strip()],
                   cf_access_domain=domain_in.strip().removeprefix("https://").removeprefix("http://").strip("/"))
        access.save_config(cfg)
        st.success(f"저장했습니다 (사용자 {len(users)}명). 각 접속자가 새로고침하면 메뉴가 바뀝니다.")
