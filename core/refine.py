# -*- coding: utf-8 -*-
"""
core/refine.py — 파워링크 키워드 정제 데이터 처리 (화면과 분리)

대상: analysis/powerlink_refine_result.xlsx  ↔  구글 시트(키워드 정제용, REFINE_SHEET_ID)
네이버 광고 자체는 바꾸지 않는다. 엑셀과 구글 시트의 '목록'만 바꾼다.

기존 dashboard.py '파워링크 키워드 정제' 탭과 달라진 안전장치
1) 수정 전 엑셀 자동 백업 (archive/refine_backup/, 최근 50개 보관)
2) 엑셀은 임시 파일에 쓴 뒤 바꿔치기 → 쓰다가 실패해도 원본이 깨지지 않음
3) 구글 시트는 '바뀐 탭만', '지우지 않고 한 번에 덮어쓰기' → 중간 실패로 빈 탭이 남지 않음
4) 올리기 전에 구글 시트가 마지막 가져오기 이후 바뀌었는지 지문(해시)으로 확인 → 바뀌었으면 아무것도 바꾸지 않고 중단
5) 하위 탭을 통째로 다시 만들지 않고 선택한 키워드 행만 빼고 더함
   (기존 코드는 '추천의견 == "삭제/이동"'으로 다시 만들어, 실제 값 '삭제/이동(상품코드)'와 달라
    '삭제이동대상_상품코드' 탭 1,038행이 사라지는 버그가 있었다)
"""

import datetime
import glob
import hashlib
import json
import os
import shutil
import tempfile

import pandas as pd

from core.data import BASE_DIR, CREDENTIALS_PATHS

REFINE_SHEET_ID = "1S---T7p5Um-vx6zq_BLH5T6tStK1UZRe2RGAjNUC_YY"
REFINE_SHEET_URL = f"https://docs.google.com/spreadsheets/d/{REFINE_SHEET_ID}/edit"
EXCEL_PATH = os.path.join(BASE_DIR, "analysis", "powerlink_refine_result.xlsx")
SYNC_PATH = os.path.join(BASE_DIR, "analysis", "powerlink_refine_sync.json")
BACKUP_DIR = os.path.join(BASE_DIR, "archive", "refine_backup")
KEEP_BACKUPS = 50

ALL = "전체분석결과"
REC = "신규키워드추천"
HOLD_CODE = "Z_보류_비활성_상품코드"
HOLD_GENERAL = "Z_보류_미조회_일반"
# 영구 삭제 시 함께 빼는 탭 (기존 코드가 다시 만들던 탭과 같은 범위)
DELETE_ALSO = ["유지대상", "삭제이동대상_상품코드", "입찰조정대상_미조회일반"]
# 보류로 옮긴 키워드는 더 이상 '유지'·'입찰조정'이 아니므로 이 탭에서 뺀다
MOVE_REMOVE_FROM = ["유지대상", "입찰조정대상_미조회일반"]

SHEET_GUIDE = [
    ("전체분석결과", "수집된 파워링크 키워드 전체의 대조 분석 원본", "전체 검색·현황 대조"),
    ("유지대상", "단가표·사방넷 상태 양호, 실적 우수", "입찰 유지, 계속 집행"),
    ("Z_보류_비활성_코드그룹_OFF", "OFF 처리 확정된 코드 광고그룹(A_코드_1_x, A_코드_2_x, F_코드_X)", "그룹 OFF 완료, 별도 보관"),
    ("Z_보류_비활성_상품코드", "단가표에 없는 구버전 품번", "보류 그룹으로 이동 후 OFF"),
    ("Z_보류_미조회_일반", "월간 검색수 0, 브랜드·실적 이력 없음", "보류 그룹으로 이동 후 PAUSED"),
    ("입찰조정대상_미조회일반", "검색수는 있으나 입찰가가 낮아 노출·클릭 0", "입찰가 소폭 상향 테스트"),
    ("신규키워드추천", "단가표 최신 상품 중 광고에 없는 키워드", "신규 키워드로 등록"),
]


# ─────────────────────────────────────────────
# 엑셀
# ─────────────────────────────────────────────
def read_book(path=EXCEL_PATH) -> dict:
    if not os.path.exists(path):
        return {}
    x = pd.ExcelFile(path)
    return {s: pd.read_excel(x, s, dtype=object) for s in x.sheet_names}


def write_book(book: dict, path=EXCEL_PATH):
    """임시 파일에 다 쓴 뒤 원본과 바꿔치기 (쓰는 중 오류가 나도 원본 유지)"""
    d = os.path.dirname(path)
    fd, tmp = tempfile.mkstemp(suffix=".xlsx", dir=d)
    os.close(fd)
    try:
        with pd.ExcelWriter(tmp, engine="openpyxl") as w:
            for name, df in book.items():
                df.to_excel(w, sheet_name=name, index=False)
        os.replace(tmp, path)
    finally:
        if os.path.exists(tmp):
            os.remove(tmp)


def backup(path=EXCEL_PATH, reason="") -> str:
    """엑셀을 archive/refine_backup/에 복사. 최근 KEEP_BACKUPS개만 남긴다. → 백업 파일 경로"""
    if not os.path.exists(path):
        return ""
    os.makedirs(BACKUP_DIR, exist_ok=True)
    stamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
    tag = f"_{reason}" if reason else ""
    dst = os.path.join(BACKUP_DIR, f"powerlink_refine_result_{stamp}{tag}.xlsx")
    shutil.copy2(path, dst)
    olds = sorted(glob.glob(os.path.join(BACKUP_DIR, "powerlink_refine_result_*.xlsx")))
    for f in olds[:-KEEP_BACKUPS]:
        os.remove(f)
    return dst


def list_backups():
    return sorted(glob.glob(os.path.join(BACKUP_DIR, "powerlink_refine_result_*.xlsx")), reverse=True)


def key_col(df: pd.DataFrame) -> str:
    return "키워드" if "키워드" in df.columns else "추천키워드"


def _norm(s):
    return s.astype(str).str.strip()


ID = "키워드 ID"


def selection(rows: pd.DataFrame) -> dict:
    """화면에서 고른 행 → 맞춰 볼 기준. 같은 키워드가 여러 광고그룹에 있으므로 '키워드 ID'가 있으면 ID로,
    없으면(신규키워드추천 등) 키워드 이름으로 맞춘다."""
    if ID in rows.columns and rows[ID].notna().all() and (_norm(rows[ID]) != "").all():
        return {"ids": set(_norm(rows[ID])), "kws": set(_norm(rows[key_col(rows)]))}
    return {"ids": None, "kws": set(_norm(rows[key_col(rows)]))}


def _match(df: pd.DataFrame, sel: dict) -> pd.Series:
    if sel["ids"] is not None and ID in df.columns:
        return _norm(df[ID]).isin(sel["ids"])
    return _norm(df[key_col(df)]).isin(sel["kws"])


def delete_keywords(book: dict, sheet: str, sel: dict):
    """영구 삭제. 신규추천 탭이면 추천 목록에서만, 그 밖이면 전체분석결과와 DELETE_ALSO 탭에서 뺀다.
    sel: selection() 결과. → (새 book, 바뀐 탭 목록, 지운 행 수 {탭: 수})"""
    book = {k: v.copy() for k, v in book.items()}
    targets = [REC] if sheet == REC else [ALL] + DELETE_ALSO
    changed, counts = [], {}
    for t in targets:
        if t not in book:
            continue
        df = book[t]
        m = _match(df, sel)
        if m.any():
            book[t] = df[~m].reset_index(drop=True)
            changed.append(t)
            counts[t] = int(m.sum())
    return book, changed, counts


def move_keywords(book: dict, sheet: str, sel: dict, target: str):
    """보류 탭으로 이동. 원본(전체분석결과 또는 신규키워드추천)의 행을 target 탭에 붙이고,
    전체분석결과에는 추천의견·상세이유를 기록, 유지·입찰조정 탭에서는 뺀다.
    target 탭에 이미 있는 행(같은 키워드 ID)은 다시 붙이지 않으며, 기존 행은 건드리지 않는다.
    → (새 book, 바뀐 탭, 옮긴 수)"""
    kws = sel["kws"]
    book = {k: v.copy() for k, v in book.items()}
    base_cols = list(book[ALL].columns) if ALL in book else ["키워드"]
    if target not in book:
        book[target] = pd.DataFrame(columns=base_cols)
    changed = []
    if sheet == REC:
        src = book[REC]
        m = _norm(src["추천키워드"]).isin(kws)
        rows = src[m]
        if rows.empty:
            return book, [], 0
        mapped = pd.DataFrame({c: [None] * len(rows) for c in book[target].columns})
        mapped["키워드"] = rows["추천키워드"].values
        if "구분" in mapped:
            mapped["구분"] = "신규추천"
        mapped["추천의견"] = "삭제/이동"
        mapped["상세이유"] = f"대시보드 신규추천에서 [{target}]로 이동"
        book[REC] = src[~m].reset_index(drop=True)
        changed.append(REC)
        n = len(rows)
    else:
        src = book[ALL]
        m = _match(src, sel)
        if not m.any():
            return book, [], 0
        if "추천의견" not in src:
            src["추천의견"] = None
        if "상세이유" not in src:
            src["상세이유"] = None
        src.loc[m, "추천의견"] = "삭제/이동"
        src.loc[m, "상세이유"] = f"대시보드에서 [{target}]로 이동"
        book[ALL] = src
        mapped = src[m].copy()
        changed.append(ALL)
        n = int(m.sum())
        for t in MOVE_REMOVE_FROM:
            if t in book:
                mm = _match(book[t], sel)
                if mm.any():
                    book[t] = book[t][~mm].reset_index(drop=True)
                    changed.append(t)
    # 이미 target에 있는 행은 붙이지 않는다 (기존 행을 지우는 중복 제거는 하지 않음)
    tgt = book[target]
    if ID in mapped.columns and ID in tgt.columns and mapped[ID].notna().all():
        new = mapped[~_norm(mapped[ID]).isin(set(_norm(tgt[ID])))]
    else:
        new = mapped[~_norm(mapped["키워드"]).isin(set(_norm(tgt["키워드"])))]
    if len(new):
        book[target] = pd.concat([tgt, new], ignore_index=True)
    changed.append(target)
    return book, changed, n


def add_recommendation(book: dict, kw: str, item: str, code: str, price: str):
    """신규키워드추천에 한 줄 추가. 이미 있으면 ValueError."""
    kw = kw.strip()
    if not kw:
        raise ValueError("추천 키워드를 입력해 주세요.")
    book = {k: v.copy() for k, v in book.items()}
    rec = book.get(REC, pd.DataFrame(columns=["추천키워드", "연관품목명", "연관코드", "소비자가"]))
    if kw in set(_norm(rec["추천키워드"])):
        raise ValueError(f"'{kw}'는 이미 추천 목록에 있습니다.")
    row = {c: None for c in rec.columns}
    row.update({"추천키워드": kw, "연관품목명": item.strip(), "연관코드": code.strip(), "소비자가": price.strip()})
    book[REC] = pd.concat([rec, pd.DataFrame([row])], ignore_index=True)
    return book, [REC]


# ─────────────────────────────────────────────
# 구글 시트
# ─────────────────────────────────────────────
def _client():
    import gspread
    from google.oauth2 import service_account
    key = next((p for p in CREDENTIALS_PATHS if os.path.exists(p)), None)
    if not key:
        raise RuntimeError("구글 서비스 계정 인증 파일을 찾지 못했습니다.")
    creds = service_account.Credentials.from_service_account_file(
        key, scopes=["https://www.googleapis.com/auth/spreadsheets"])
    return gspread.authorize(creds).open_by_key(REFINE_SHEET_ID)


def _fingerprint(values) -> str:
    """시트 값(2차원 문자열 목록)의 지문. 끝의 빈 행·빈 칸은 무시한다."""
    rows = [list(map(str, r)) for r in values]
    rows = [r[:max((i + 1 for i, v in enumerate(r) if v != ""), default=0)] for r in rows]
    while rows and not rows[-1]:
        rows.pop()
    return hashlib.sha256(json.dumps(rows, ensure_ascii=False).encode("utf-8")).hexdigest()


def load_sync() -> dict:
    if os.path.exists(SYNC_PATH):
        with open(SYNC_PATH, encoding="utf-8") as f:
            return json.load(f)
    return {}


def _save_sync(state: dict):
    with open(SYNC_PATH, "w", encoding="utf-8") as f:
        json.dump(state, f, ensure_ascii=False, indent=2)


def pull_from_sheet(path=EXCEL_PATH) -> dict:
    """구글 시트 전체 → 엑셀. 엑셀은 먼저 백업. 탭별 지문을 기록한다. → {탭: 행 수}"""
    ss = _client()
    book, fps = {}, {}
    for ws in ss.worksheets():
        v = ws.get_all_values()
        fps[ws.title] = _fingerprint(v)
        if v:
            width = len(v[0])
            book[ws.title] = pd.DataFrame([r + [""] * (width - len(r)) for r in v[1:]], columns=v[0])
        else:
            book[ws.title] = pd.DataFrame()
    if not book:
        raise RuntimeError("구글 시트에 탭이 없습니다.")
    if path == EXCEL_PATH:
        backup(path, "before_pull")
    write_book(book, path)
    if path == EXCEL_PATH:
        _save_sync({"pulled_at": datetime.datetime.now().isoformat(timespec="seconds"),
                    "fingerprints": fps, "pending": []})
    return {k: len(v) for k, v in book.items()}


def remote_changed(sheets: list) -> list:
    """마지막 가져오기·올리기 이후 구글 시트에서 바뀐 탭 목록. 기록이 없으면 None(가져오기 필요)."""
    state = load_sync()
    fps = state.get("fingerprints")
    if not fps:
        return None
    ss = _client()
    titles = {ws.title: ws for ws in ss.worksheets()}
    changed = []
    for s in sheets:
        if s not in titles:
            if s in fps:  # 기록에는 있는데 시트에서 사라짐
                changed.append(s)
            continue
        if _fingerprint(titles[s].get_all_values()) != fps.get(s):
            changed.append(s)
    return changed


def _cell(v):
    if v is None or (isinstance(v, float) and pd.isna(v)):
        return ""
    if isinstance(v, float) and v.is_integer():
        return int(v)
    return v


def push_sheets(book: dict, sheets: list):
    """바뀐 탭만 구글 시트에 올린다. 지우지 않고, 기존 범위까지 빈칸으로 채운 한 번의 쓰기로 덮어쓴다."""
    ss = _client()
    state = load_sync()
    fps = state.setdefault("fingerprints", {})
    titles = {ws.title: ws for ws in ss.worksheets()}
    for s in sheets:
        df = book[s]
        values = [list(map(str, df.columns))] + [[_cell(v) for v in row] for row in df.itertuples(index=False)]
        ws = titles.get(s) or ss.add_worksheet(title=s, rows=len(values) + 10, cols=max(len(df.columns), 1) + 2)
        old_rows, old_cols = ws.row_count, ws.col_count
        n_rows, n_cols = max(len(values), old_rows), max(len(df.columns), old_cols)
        if ws.row_count < n_rows or ws.col_count < n_cols:
            ws.resize(rows=max(ws.row_count, n_rows), cols=max(ws.col_count, n_cols))
        grid = [r + [""] * (n_cols - len(r)) for r in values] + [[""] * n_cols for _ in range(n_rows - len(values))]
        ws.update(grid, "A1", value_input_option="RAW")
        fps[s] = _fingerprint(ws.get_all_values())
    state["pending"] = [p for p in state.get("pending", []) if p not in sheets]
    state["pushed_at"] = datetime.datetime.now().isoformat(timespec="seconds")
    _save_sync(state)


def mark_pending(sheets: list):
    state = load_sync()
    state["pending"] = sorted(set(state.get("pending", [])) | set(sheets))
    _save_sync(state)
