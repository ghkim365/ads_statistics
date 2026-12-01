# -*- coding: utf-8 -*-
"""
views/keyword_refine.py — 파워링크 키워드 정제 (기존 '🔍 파워링크 키워드 정제' 탭을 안전장치와 함께 옮김)

데이터 처리는 core/refine.py. 모든 변경은 확인 창 → (구글 시트 변경 여부 확인 → 엑셀 백업 → 엑셀 저장 → 바뀐 탭만 올리기) 순서.
"""

import datetime
import os

import streamlit as st

from core import access
from core import refine as R
from ui import nav
from ui.components import card, empty_state, esc, info_banner, kpi_row, page_title

KPI_SHEETS = ["전체분석결과", "유지대상", "Z_보류_비활성_코드그룹_OFF", "Z_보류_비활성_상품코드", "Z_보류_미조회_일반",
              "입찰조정대상_미조회일반", "신규키워드추천"]


@st.cache_data(show_spinner="엑셀을 읽는 중...")
def _book(mtime: float):
    return R.read_book()


def _load():
    if not os.path.exists(R.EXCEL_PATH):
        return {}
    return _book(os.path.getmtime(R.EXCEL_PATH))


def _bump():
    st.session_state["kr_ver"] = st.session_state.get("kr_ver", 0) + 1  # 표 체크 상태 초기화


def _diff_lines(old: dict, new: dict, changed: list):
    out = []
    for s in changed:
        a, b = len(old.get(s, [])), len(new.get(s, []))
        d = b - a
        out.append(f"{s}: {a:,}행 → {b:,}행 ({'+' if d > 0 else ''}{d:,})" if d else f"{s}: 행 수 그대로 (내용 표시 변경)")
    return out


def _apply(new_book: dict, changed: list, label: str):
    """구글 시트 변경 확인 → 백업 → 엑셀 저장 → 바뀐 탭 올리기"""
    try:
        rc = R.remote_changed(changed)
    except Exception as e:
        st.error(f"구글 시트를 확인하지 못해 아무것도 바꾸지 않았습니다: {e}")
        return False
    if rc is None:
        st.error("먼저 '구글 시트에서 가져오기'를 해 주세요. 아무것도 바꾸지 않았습니다.")
        return False
    if rc:
        st.error(f"구글 시트의 [{', '.join(rc)}] 탭이 마지막 가져오기 이후 바뀌었습니다. 덮어쓰지 않도록 중단했습니다. "
                 "다시 가져온 뒤 작업하세요.")
        return False
    bk = R.backup(reason=label)
    R.write_book(new_book)
    _book.clear()
    try:
        with st.spinner("구글 시트에 바뀐 탭을 올리는 중..."):
            R.push_sheets(new_book, changed)
    except Exception as e:
        R.mark_pending(changed)
        st.error(f"엑셀은 저장했지만 구글 시트에 올리지 못했습니다({e}). 화면 위의 '대기 중인 변경 올리기'로 다시 시도하세요. "
                 f"백업: {os.path.basename(bk)}")
        return False
    return True


@st.dialog("변경 확인")
def _confirm(title: str, lines: list, new_book: dict, changed: list, label: str, danger: bool = False):
    st.markdown(f"**{esc(title)}**")
    st.markdown("\n".join(f"- {esc(x)}" for x in lines))
    st.caption("확인을 누르면: 구글 시트가 그사이 바뀌었는지 확인 → 엑셀 백업(archive/refine_backup) → 엑셀 저장 → 바뀐 탭만 구글 시트에 올림")
    ok = True
    if danger:
        ok = st.checkbox("되돌릴 수 없는 영구 삭제임을 확인했습니다 (백업에서만 복구 가능)", key=f"kr_danger_ok_{st.session_state.get('kr_ver', 0)}")
    c1, c2 = st.columns(2)
    if c1.button("확인", type="primary", disabled=not ok, width="stretch"):
        if _apply(new_book, changed, label):
            _bump()
            st.toast(f"{title} — 완료")
            st.rerun()
    if c2.button("취소", width="stretch"):
        st.rerun()


@st.dialog("구글 시트에서 가져오기")
def _confirm_pull(pending: list):
    st.markdown("구글 시트의 모든 탭으로 PC 엑셀을 **덮어씁니다**. 덮어쓰기 전에 엑셀을 백업합니다.")
    ok = True
    if pending:
        st.warning(f"아직 구글 시트에 올리지 못한 변경이 있습니다: {', '.join(pending)}. 가져오면 이 변경은 사라집니다(백업에는 남음).")
        ok = st.checkbox("올리지 않은 변경을 버리고 가져옵니다", key=f"kr_pull_ok_{st.session_state.get('kr_ver', 0)}")
    c1, c2 = st.columns(2)
    if c1.button("가져오기", type="primary", disabled=not ok, width="stretch"):
        try:
            with st.spinner("구글 시트를 읽는 중..."):
                rows = R.pull_from_sheet()
            _book.clear()
            _bump()
            st.toast(f"가져오기 완료 · 탭 {len(rows)}개, 전체분석결과 {rows.get(R.ALL, 0):,}행")
            st.rerun()
        except Exception as e:
            st.error(f"가져오기 실패(엑셀은 바뀌지 않음): {e}")
    if c2.button("취소", width="stretch"):
        st.rerun()


def _fmt_time(iso):
    if not iso:
        return "없음"
    try:
        return datetime.datetime.fromisoformat(iso).strftime("%Y-%m-%d %H:%M")
    except ValueError:
        return iso


def _can_edit() -> bool:
    """관리자(이 PC 또는 관리자 이메일)만 삭제·이동·추가·동기화. 대행업체 등은 보기·CSV만 (2026-12-01 결정)."""
    return access.is_admin(nav.USER, access.load_config())


def render():
    can_edit = _can_edit()
    page_title("파워링크 키워드 정제", "엑셀(analysis/powerlink_refine_result.xlsx) ↔ 키워드 정제 구글 시트" if can_edit
               else "파워링크 키워드 분류 목록 (보기 전용)")
    if can_edit:
        info_banner("이 화면은 키워드 정제 '목록'(PC 엑셀과 구글 시트)만 바꿉니다. 네이버 광고의 키워드 상태는 바뀌지 않습니다.",
                    "구글 시트 열기", R.REFINE_SHEET_URL)
    else:
        info_banner("보기 전용 화면입니다. 목록 확인과 CSV 내려받기만 할 수 있으며, 분류 변경 요청은 메신저로 전달해 주세요.")
    state = R.load_sync()
    pending = state.get("pending", [])
    pulled = bool(state.get("fingerprints"))

    # ── 동기화 상태 (관리자만) ──
    if can_edit:
        _sync_card(state, pending, pulled)
    _body(pulled, can_edit)


def _sync_card(state, pending, pulled):
    with card("kr_sync", "동기화 상태", "수정하려면 먼저 구글 시트에서 가져와야 합니다"):
        mtime = os.path.getmtime(R.EXCEL_PATH) if os.path.exists(R.EXCEL_PATH) else None
        backups = R.list_backups()
        kpi_row([
            dict(label="PC 엑셀 마지막 저장", value=f'<span style="font-size:15px">'
                 f'{datetime.datetime.fromtimestamp(mtime):%Y-%m-%d %H:%M}</span>' if mtime else "없음", unit=""),
            dict(label="마지막 가져오기", value=f'<span style="font-size:15px">{_fmt_time(state.get("pulled_at"))}</span>', unit="",
                 pill='' if pulled else '<span class="am-pill bad">가져오기 필요</span>'),
            dict(label="마지막 올리기", value=f'<span style="font-size:15px">{_fmt_time(state.get("pushed_at"))}</span>', unit=""),
            dict(label="엑셀 백업", value=f"{len(backups)}", unit="개", sub="archive/refine_backup"),
        ])
        st.write("")
        b1, b2, b3 = st.columns([1.2, 1.4, 3])
        if b1.button("구글 시트에서 가져오기", type="primary", key="kr_pull", width="stretch"):
            _confirm_pull(pending)
        if pending:
            if b2.button(f"대기 중인 변경 올리기 ({len(pending)})", key="kr_repush", width="stretch"):
                book = _load()
                rc = R.remote_changed(pending)
                if rc:
                    st.error(f"구글 시트의 [{', '.join(rc)}] 탭이 그사이 바뀌어 올리지 않았습니다.")
                else:
                    try:
                        R.push_sheets(book, pending)
                        st.toast("대기 중인 변경을 올렸습니다.")
                        st.rerun()
                    except Exception as e:
                        st.error(f"올리기 실패: {e}")
            st.warning(f"엑셀에는 저장됐지만 구글 시트에 아직 올리지 못한 탭: {', '.join(pending)}")
        if not pulled:
            st.markdown('<div class="am-foot">이 화면에서 아직 가져오기를 한 적이 없습니다. 구글 시트가 PC 엑셀보다 최신일 수 있으니 '
                        '가져오기 후에 삭제·이동·추가 버튼이 켜집니다.</div>', unsafe_allow_html=True)


def _body(pulled, can_edit):
    book = _load()
    if not book:
        empty_state("엑셀 파일 없음", "analysis/powerlink_refine_result.xlsx 가 없습니다. 구글 시트에서 가져오기를 하세요.")
        return

    # ── 요약 (실제 행 수) ──
    with card("kr_kpi", "분류별 키워드 수", "엑셀의 실제 행 수"):
        items = [dict(label=s, value=f"{len(book[s]):,}", unit="개") for s in KPI_SHEETS if s in book]
        for i in range(0, len(items), 4):
            kpi_row(items[i:i + 4])
            st.write("")
        with st.expander("분류 기준 보기"):
            st.markdown("| 분류 | 대상 | 대응 |\n|---|---|---|\n" +
                        "\n".join(f"| {a} | {b} | {c} |" for a, b, c in R.SHEET_GUIDE))

    # ── 목록 · 작업 ──
    with card("kr_list", "키워드 목록", "행을 체크하면 삭제·이동 버튼이 나타납니다" if can_edit else "분류를 고르고 키워드를 검색해 보세요"):
        names = list(book.keys())
        c1, c2 = st.columns([1.4, 2])
        sheet = c1.selectbox("분류", names, index=names.index(R.ALL) if R.ALL in names else 0, key="kr_sheet")
        q = c2.text_input("키워드 검색", placeholder="검색할 키워드", key="kr_q")
        df = book[sheet]
        if df.empty:
            empty_state("이 탭은 비어 있습니다", "")
            return
        kc = R.key_col(df)
        view = df[df[kc].astype(str).str.contains(q.strip(), case=False, na=False, regex=False)] if q.strip() else df
        if not can_edit:
            st.dataframe(view, hide_index=True, width="stretch", height=420)
            st.markdown(f'<div class="am-foot">{len(view):,}행 표시</div>', unsafe_allow_html=True)
            st.download_button(f"{sheet} CSV 내려받기 ({len(view):,}행)", view.to_csv(index=False).encode("utf-8-sig"),
                               file_name=f"{sheet}.csv", mime="text/csv", key="kr_csv")
            return
        show = view.copy()
        show.insert(0, "선택", False)
        ver = st.session_state.get("kr_ver", 0)
        edited = st.data_editor(show, hide_index=True, width="stretch", height=420, key=f"kr_ed_{sheet}_{ver}",
                                disabled=[c for c in show.columns if c != "선택"],
                                column_config={"선택": st.column_config.CheckboxColumn("선택", default=False)})
        picked = edited[edited["선택"]].drop(columns="선택")
        st.markdown(f'<div class="am-foot">{len(view):,}행 표시 · {len(picked):,}행 선택</div>', unsafe_allow_html=True)

        if len(picked):
            sel = R.selection(picked)
            a1, a2, a3 = st.columns(3)
            if a1.button(f"선택 {len(picked)}행 영구 삭제", type="primary", disabled=not pulled, key="kr_del", width="stretch"):
                nb, ch, cnt = R.delete_keywords(book, sheet, sel)
                if ch:
                    _confirm(f"{len(picked)}행 영구 삭제", _diff_lines(book, nb, ch), nb, ch, "delete", danger=True)
                else:
                    st.info("지울 행을 찾지 못했습니다.")
            for col, tgt, k in [(a2, R.HOLD_CODE, "kr_mv_code"), (a3, R.HOLD_GENERAL, "kr_mv_gen")]:
                if col.button(f"[{tgt}]로 이동", disabled=not pulled, key=k, width="stretch"):
                    nb, ch, n = R.move_keywords(book, sheet, sel, tgt)
                    if n:
                        _confirm(f"{n}행을 [{tgt}]로 이동", _diff_lines(book, nb, ch), nb, ch, "move")
                    else:
                        st.info("옮길 행을 찾지 못했습니다(전체분석결과·신규키워드추천에 있는 행만 옮길 수 있습니다).")
            if not pulled:
                st.markdown('<div class="am-foot">가져오기를 한 뒤에 버튼이 켜집니다.</div>', unsafe_allow_html=True)

        st.download_button(f"{sheet} CSV 내려받기 ({len(view):,}행)", view.to_csv(index=False).encode("utf-8-sig"),
                           file_name=f"{sheet}.csv", mime="text/csv", key="kr_csv")

    # ── 신규 추천 키워드 추가 ──
    with card("kr_add", "신규 추천 키워드 추가", "신규키워드추천 탭에 한 줄 추가"):
        with st.form("kr_add_form", clear_on_submit=False, border=False):
            f1, f2, f3, f4 = st.columns([1.4, 1.6, 1, 1])
            kw = f1.text_input("추천 키워드", key="kr_new_kw")
            item = f2.text_input("연관품목명", key="kr_new_item")
            code = f3.text_input("연관코드", key="kr_new_code")
            price = f4.text_input("소비자가", key="kr_new_price")
            go = st.form_submit_button("추가", disabled=not pulled)
        if go:
            try:
                nb, ch = R.add_recommendation(book, kw, item, code, price)
                _confirm(f"추천 키워드 '{kw.strip()}' 추가", _diff_lines(book, nb, ch), nb, ch, "add")
            except ValueError as e:
                st.error(str(e))
