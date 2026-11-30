# -*- coding: utf-8 -*-
"""
core/data.py
============
리뉴얼 앱(app.py)용 광고 데이터 로딩·정제 모듈.

dashboard.py의 '2. 데이터 연동 모듈'과 '3. 데이터 로딩 및 전처리'를 그대로 옮긴 것이다.
(dashboard.py는 import 시 화면을 그리는 스크립트라 함수만 가져다 쓸 수 없어 같은 로직을 분리했다.
 계산 규칙 — 네이버 전환수 × 0.0823 보정 등 — 은 dashboard.py와 반드시 같게 유지할 것.)

자격증명 파일은 기존 위치(E:\\Antigravity\\credentials\\ghkim)를 경로로만 참조하고 복사하지 않는다.
"""

import datetime
import glob
import os
from dataclasses import dataclass

import pandas as pd
import streamlit as st

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))  # ads_statistics
ANALYSIS_DIR = os.path.join(BASE_DIR, "analysis")
CREDENTIALS_DIR = os.path.join(os.path.dirname(BASE_DIR), "credentials", "ghkim")
CREDENTIALS_PATHS = [
    os.path.join(CREDENTIALS_DIR, "ghkim_credentials.json"),
    os.path.join(CREDENTIALS_DIR, "ghkim_credentials_crawler-hifus_20260221.json"),
]
SPREADSHEET_ID = "1U0a_qiRe7128fkV-10FtdqvVk42QQiKrglxH-rIkHxg"

RAW_COLS = ["날짜", "캠페인ID", "캠페인명", "노출수", "클릭수", "광고비(원)", "전환수", "전환매출액"]
KEYWORD_COLS = ["날짜", "캠페인명", "광고그룹명", "키워드ID", "키워드", "노출수", "클릭수", "광고비(원)"]
NUM_COLS = ["노출수", "클릭수", "광고비(원)", "전환수", "전환매출액"]
NAVER_CONV_FACTOR = 0.0823  # dashboard.py와 동일: 네이버 미세 이벤트 → 카페24 실제 구매건수 보정

# 구글 Ads 전환 제외 (2026-11-27 결정)
# google_raw_data의 전환수와 전환매출액이 같은 값(전환값 1원)으로 들어오고 전환율이 93%라 구매 전환으로 볼 수 없다.
# 구글 Ads 전환 액션 설정을 고칠 때까지 구글의 전환수·전환매출을 0으로 두고, 원래 값은 '전환수_원본'·'전환매출액_원본'에 남긴다.
# 설정을 고친 뒤 False로 바꾸면 원래대로 합산된다.
EXCLUDE_GOOGLE_CONVERSIONS = True


@st.cache_resource
def get_sheets_service():
    from google.oauth2 import service_account
    from googleapiclient.discovery import build

    key_file = next((p for p in CREDENTIALS_PATHS if os.path.exists(p)), None)
    if not key_file:
        return None
    creds = service_account.Credentials.from_service_account_file(
        key_file, scopes=["https://www.googleapis.com/auth/spreadsheets"])
    return build("sheets", "v4", credentials=creds)


COLLECT_DONE = os.path.join(BASE_DIR, "logs", "collector_done.txt")


def collect_stamp() -> float:
    """수집 완료 표시 파일의 수정 시각. run_ads_dashboard_hidden.bat가 수집을 마치면 다시 쓴다.
    이 값이 바뀌면 시트 캐시 키가 달라져 10분을 기다리지 않고 새 데이터를 읽는다."""
    try:
        return os.path.getmtime(COLLECT_DONE)
    except OSError:
        return 0.0


@st.cache_data(ttl=600)
def load_data_from_sheet(sheet_name: str, range_name: str, col_names: list, stamp: float = 0.0) -> pd.DataFrame:
    try:
        service = get_sheets_service()
        if not service:
            return pd.DataFrame(columns=col_names)
        result = service.spreadsheets().values().get(
            spreadsheetId=SPREADSHEET_ID, range=f"'{sheet_name}'!{range_name}").execute()
        values = result.get("values", [])
        if len(values) < 2:
            return pd.DataFrame(columns=col_names)
        padded = [row + [""] * (len(col_names) - len(row)) for row in values[1:]]
        return pd.DataFrame(padded, columns=col_names)
    except Exception:
        return pd.DataFrame(columns=col_names)


def _num(s):
    return pd.to_numeric(s.astype(str).str.replace(",", "", regex=False), errors="coerce").fillna(0)


@dataclass
class AdData:
    naver: pd.DataFrame
    google: pd.DataFrame
    all: pd.DataFrame
    keyword: pd.DataFrame
    data_min: datetime.date
    data_max: datetime.date


def load_ad_data(stamp: float = 0.0) -> AdData:
    """시트 3종을 읽어 dashboard.py와 같은 방식으로 정제한다. stamp: collect_stamp() 값(캐시 키)"""
    df_raw = load_data_from_sheet("naver_raw_data", "A1:H", RAW_COLS, stamp).copy()
    df_google = load_data_from_sheet("google_raw_data", "A1:H", RAW_COLS, stamp).copy()
    df_keyword = load_data_from_sheet("naver_keyword_raw_data", "A1:H", KEYWORD_COLS, stamp).copy()

    if not df_raw.empty:
        df_raw["날짜"] = pd.to_datetime(df_raw["날짜"], errors="coerce")
        for c in ["광고비(원)", "클릭수", "노출수", "전환매출액", "전환수"]:
            df_raw[c] = _num(df_raw[c])
        df_raw["전환수"] = (df_raw["전환수"] * NAVER_CONV_FACTOR).round().astype(int)
    df_raw["매체"] = "네이버 광고"

    if not df_google.empty:
        df_google["날짜"] = pd.to_datetime(df_google["날짜"], errors="coerce")
        for c in ["광고비(원)", "클릭수", "노출수", "전환수", "전환매출액"]:
            df_google[c] = _num(df_google[c])
        df_google["매체"] = "구글 광고"
        df_google["전환수_원본"] = df_google["전환수"]
        df_google["전환매출액_원본"] = df_google["전환매출액"]
        if EXCLUDE_GOOGLE_CONVERSIONS:
            df_google["전환수"] = 0
            df_google["전환매출액"] = 0
    else:
        df_google = pd.DataFrame(columns=RAW_COLS + ["매체"])

    df_all = pd.concat([df_raw, df_google], ignore_index=True)
    df_all["날짜"] = pd.to_datetime(df_all["날짜"], errors="coerce")

    if not df_keyword.empty:
        for c in ["광고비(원)", "클릭수", "노출수"]:
            df_keyword[c] = _num(df_keyword[c])
        df_keyword["날짜"] = pd.to_datetime(df_keyword["날짜"], errors="coerce")

    valid = df_all["날짜"].dropna()
    data_max = valid.max().date() if not valid.empty else datetime.date.today()
    data_min = valid.min().date() if not valid.empty else data_max - datetime.timedelta(days=30)
    return AdData(df_raw, df_google, df_all, df_keyword, data_min, data_max)


def summarize(df: pd.DataFrame) -> dict:
    """합계·비율 지표 (overview_tab.summarize와 같은 정의)"""
    s = {c: float(df[c].sum()) if c in df and len(df) else 0.0 for c in NUM_COLS}
    imp, clk, cost, conv, rev = (s[c] for c in NUM_COLS)
    s["ROAS"] = rev / cost * 100 if cost else 0.0
    s["CPC"] = cost / clk if clk else 0.0
    s["CTR"] = clk / imp * 100 if imp else 0.0
    s["CVR"] = conv / clk * 100 if clk else 0.0
    return s


def campaign_summary(df: pd.DataFrame) -> pd.DataFrame:
    """캠페인(매체 포함)별 합계 + 비율 지표. 표시 이름 예: '퍼시스_PC (네이버)'"""
    g = df.groupby(["캠페인명", "매체"], as_index=False)[NUM_COLS].sum()
    g["표시"] = g["캠페인명"] + g["매체"].map({"네이버 광고": " (네이버)", "구글 광고": " (구글)"}).fillna("")
    g["CTR"] = (g["클릭수"] / g["노출수"] * 100).where(g["노출수"] > 0, 0)
    g["CPC"] = (g["광고비(원)"] / g["클릭수"]).where(g["클릭수"] > 0, 0).round()
    g["CVR"] = (g["전환수"] / g["클릭수"] * 100).where(g["클릭수"] > 0, 0)
    g["ROAS"] = (g["전환매출액"] / g["광고비(원)"] * 100).where(g["광고비(원)"] > 0, 0)
    return g


def by_period(df: pd.DataFrame, cols, days: int):
    """일별 합계. 기간이 45일을 넘으면 막대가 너무 가늘어지므로 주(월요일 시작) 단위로 묶는다.
    → (DataFrame[날짜, cols...], '일별' | '주별')"""
    d = df.groupby("날짜", as_index=False)[list(cols)].sum().sort_values("날짜")
    if days > 45 and not d.empty:
        d = d.set_index("날짜").resample("W-MON", label="left", closed="left").sum().reset_index()
        return d, "주별"
    return d, "일별"


# ─────────────────────────────────────────────
# 분석 결과 파일 (오늘 처리할 작업)
# ─────────────────────────────────────────────
def _latest(pattern):
    files = sorted(glob.glob(os.path.join(ANALYSIS_DIR, pattern)))
    return files[-1] if files else None


def _stamp(path):
    d = os.path.basename(path).rsplit("_", 1)[-1].split(".")[0]
    return f"{d[:4]}/{d[4:6]}/{d[6:8]}" if len(d) == 8 and d.isdigit() else ""


@st.cache_data(ttl=600)
def load_action_items() -> list:
    """analysis/ 의 최신 분석 CSV에서 작업 건수를 센다. 파일이 없으면 그 항목은 빼고 돌려준다."""
    items = []
    f = _latest("soldout_keyword_candidates_*.csv")
    if f:
        df = pd.read_csv(f)
        rec = int((df["판정"] == "제외 권장").sum())
        hold = int(df["판정"].astype(str).str.startswith("제외 보류").sum())
        items.append(dict(count=rec, title="품절·단종 상품 키워드 제외",
                          desc=f"같은 계열 판매 중 {hold}건은 보류", where="비효율 키워드 제어", asof=_stamp(f)))
    f = _latest("naver_shop_bid_plan_*.csv")
    if f:
        df = pd.read_csv(f)
        save = pd.to_numeric(df.get("예상절감(상한)"), errors="coerce").fillna(0).sum()
        items.append(dict(count=len(df), title="쇼핑 소재 입찰가 조정",
                          desc=f"예상 절감 최대 {save:,.0f}원", where="쇼핑 효율", asof=_stamp(f)))
    f = _latest("product_page_audit_*.csv")
    if f:
        df = pd.read_csv(f)
        so = int((df["판정"] == "품절").sum())
        gone = int((df["판정"] == "단종/삭제").sum())
        items.append(dict(count=so + gone, title="상품 페이지 점검",
                          desc=f"광고 중 품절 {so}건, 단종·삭제 {gone}건", where="쇼핑 효율", asof=_stamp(f)))
    return items
