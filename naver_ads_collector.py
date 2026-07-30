# -*- coding: utf-8 -*-
"""
naver_ads_collector.py
======================
네이버 검색광고 API → 전일 캠페인 성과 수집 → 구글 스프레드시트(naver_raw_data) 자동 누적 저장

[실행 방법]
  d:\antigravity\.venv_administrator\Scripts\python.exe naver_ads_collector.py

[설정 파일]
  _COMMON\naver_api_config.json 에 customer_id, api_key, secret_key 입력
"""

import os
import sys
import json
import time
import hmac
import hashlib
import base64
import datetime
import requests
import io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

# ─────────────────────────────────────────────
# Google Sheets
# ─────────────────────────────────────────────
from google.oauth2 import service_account
from googleapiclient.discovery import build

# ─────────────────────────────────────────────
# 설정값
# ─────────────────────────────────────────────
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
CONFIG_PATH = os.path.join(BASE_DIR, "_COMMON", "naver_api_config.json")

# 구글 서비스 계정 자격증명 경로 (우선순위 순)
CREDENTIALS_PATHS = [
    r"D:\Antigravity\credentials\ghkim\ghkim_credentials.json",
    r"D:\Antigravity\credentials\ghkim\ghkim_credentials_crawler-hifus_20260221.json",
]

# 구글 스프레드시트
SPREADSHEET_ID = "1U0a_qiRe7128fkV-10FtdqvVk42QQiKrglxH-rIkHxg"
SHEET_NAME = "naver_raw_data"

# 네이버 광고 API
NAVER_API_BASE = "https://api.searchad.naver.com"


# ─────────────────────────────────────────────
# 네이버 API 서명 생성
# ─────────────────────────────────────────────
def make_signature(secret_key: str, method: str, uri: str) -> dict:
    """HMAC-SHA256 기반 네이버 광고 API 인증 헤더 생성"""
    timestamp = str(int(round(time.time() * 1000)))
    message = f"{timestamp}.{method}.{uri}"
    raw_sig = hmac.new(
        secret_key.encode("utf-8"),
        message.encode("utf-8"),
        hashlib.sha256
    ).digest()
    signature = base64.b64encode(raw_sig).decode("utf-8")
    return {
        "X-Timestamp": timestamp,
        "X-Signature": signature,
        "Content-Type": "application/json; charset=UTF-8",
    }


def naver_request(method: str, uri: str, config: dict, params: dict = None) -> dict:
    """네이버 광고 API 공통 호출 함수"""
    headers = make_signature(config["secret_key"], method.upper(), uri)
    headers["X-API-KEY"] = config["api_key"]
    headers["X-Customer"] = str(config["customer_id"])

    url = NAVER_API_BASE + uri
    resp = requests.request(method, url, headers=headers, params=params, timeout=30)
    resp.raise_for_status()
    return resp.json()


# ─────────────────────────────────────────────
# 네이버 광고 데이터 수집
# ─────────────────────────────────────────────
def fetch_campaign_stats(config: dict, date_str: str) -> list[dict]:
    """
    지정 날짜의 캠페인별 성과 수집
    returns: [{"date", "campaign_id", "campaign_name", "impressions", "clicks", "cost"}, ...]
    """
    # 1) 캠페인 목록 조회
    print(f"  [1/3] 캠페인 목록 조회 중...")
    uri_campaigns = "/ncc/campaigns"
    campaigns_data = naver_request("GET", uri_campaigns, config)
    campaigns = campaigns_data if isinstance(campaigns_data, list) else campaigns_data.get("campaigns", [])
    print(f"        → {len(campaigns)}개 캠페인 확인")

    # 2) 보고서 요청 (캠페인 단위, 일별)
    print(f"  [2/3] 성과 데이터 수집 중 (날짜: {date_str})...")
    uri_stat = "/stats"
    
    # 캠페인 ID 목록
    campaign_ids = [c["nccCampaignId"] for c in campaigns]
    
    # 네이버 광고 API: 복수 ID는 ids 파라미터를 반복해서 전달
    params_list = [("ids", cid) for cid in campaign_ids]
    params_list += [
        ("fields", '["clkCnt","impCnt","salesAmt"]'),
        ("timeUnit", "DAY"),
        ("timeRange", json.dumps({"since": date_str, "until": date_str})),
    ]
    
    # 수동으로 서명 생성 후 requests 호출
    timestamp = str(int(round(time.time() * 1000)))
    message = f"{timestamp}.GET.{uri_stat}"
    raw_sig = hmac.new(config["secret_key"].encode("utf-8"), message.encode("utf-8"), hashlib.sha256).digest()
    signature = base64.b64encode(raw_sig).decode("utf-8")
    headers = {
        "X-Timestamp": timestamp,
        "X-Signature": signature,
        "X-API-KEY": config["api_key"],
        "X-Customer": str(config["customer_id"]),
        "Content-Type": "application/json; charset=UTF-8",
    }
    
    resp = requests.get(
        NAVER_API_BASE + uri_stat,
        headers=headers,
        params=params_list,
        timeout=30,
    )
    
    if not resp.ok:
        print(f"  [API 오류] status={resp.status_code}, body={resp.text[:300]}")
        resp.raise_for_status()
    
    stat_data = resp.json()


    # 캠페인 ID → 이름 매핑
    campaign_map = {c["nccCampaignId"]: c.get("name", "알 수 없음") for c in campaigns}

    rows = []
    stat_reports = stat_data if isinstance(stat_data, list) else stat_data.get("data", [])
    for item in stat_reports:
        campaign_id = item.get("id", "")
        rows.append({
            "date": date_str,
            "campaign_id": campaign_id,
            "campaign_name": campaign_map.get(campaign_id, "알 수 없음"),
            "impressions": int(item.get("impCnt", 0)),
            "clicks": int(item.get("clkCnt", 0)),
            "cost": int(item.get("salesAmt", 0)),
        })

    print(f"        → {len(rows)}개 데이터 행 수집 완료")
    return rows


# ─────────────────────────────────────────────
# 구글 스프레드시트 연동
# ─────────────────────────────────────────────
def get_sheets_service():
    """서비스 계정 JSON을 이용한 구글 시트 API 클라이언트 생성"""
    key_file = None
    for path in CREDENTIALS_PATHS:
        if os.path.exists(path):
            key_file = path
            break

    if not key_file:
        raise FileNotFoundError(
            "구글 서비스 계정 자격증명 파일을 찾을 수 없습니다.\n"
            f"확인 경로: {CREDENTIALS_PATHS}"
        )

    print(f"  [자격증명] 사용 파일: {key_file}")
    creds = service_account.Credentials.from_service_account_file(
        key_file,
        scopes=["https://www.googleapis.com/auth/spreadsheets"]
    )
    return build("sheets", "v4", credentials=creds)


def ensure_sheet_exists(service, spreadsheet_id: str, sheet_name: str):
    """지정 시트 탭이 없으면 자동 생성"""
    meta = service.spreadsheets().get(spreadsheetId=spreadsheet_id).execute()
    existing = [s["properties"]["title"] for s in meta.get("sheets", [])]

    if sheet_name not in existing:
        print(f"  [시트] '{sheet_name}' 탭이 없어 자동 생성합니다...")
        service.spreadsheets().batchUpdate(
            spreadsheetId=spreadsheet_id,
            body={"requests": [{"addSheet": {"properties": {"title": sheet_name}}}]}
        ).execute()
        print(f"  [시트] '{sheet_name}' 탭 생성 완료")
    else:
        print(f"  [시트] '{sheet_name}' 탭 확인 완료")


def get_existing_dates(service, spreadsheet_id: str, sheet_name: str) -> set:
    """시트에 이미 저장된 날짜 목록 반환 (중복 방지)"""
    result = service.spreadsheets().values().get(
        spreadsheetId=spreadsheet_id,
        range=f"'{sheet_name}'!A2:A"
    ).execute()
    values = result.get("values", [])
    return {row[0] for row in values if row}


def write_header_if_empty(service, spreadsheet_id: str, sheet_name: str):
    """시트가 비어있으면 헤더 행 자동 삽입"""
    result = service.spreadsheets().values().get(
        spreadsheetId=spreadsheet_id,
        range=f"'{sheet_name}'!A1:F1"
    ).execute()
    existing = result.get("values", [])
    if not existing:
        headers = [["날짜", "캠페인ID", "캠페인명", "노출수", "클릭수", "광고비(원)"]]
        service.spreadsheets().values().update(
            spreadsheetId=spreadsheet_id,
            range=f"'{sheet_name}'!A1",
            valueInputOption="RAW",
            body={"values": headers}
        ).execute()
        print("  [시트] 헤더 행 삽입 완료")


def append_rows(service, spreadsheet_id: str, sheet_name: str, rows: list[dict]):
    """새 데이터 행을 시트 하단에 누적 추가"""
    values = [
        [r["date"], r["campaign_id"], r["campaign_name"],
         r["impressions"], r["clicks"], r["cost"]]
        for r in rows
    ]
    service.spreadsheets().values().append(
        spreadsheetId=spreadsheet_id,
        range=f"'{sheet_name}'!A1",
        valueInputOption="RAW",
        insertDataOption="INSERT_ROWS",
        body={"values": values}
    ).execute()
    print(f"  [시트] {len(values)}개 행 추가 완료 ✅")


# ─────────────────────────────────────────────
# 메인 실행
# ─────────────────────────────────────────────
def main():
    print("=" * 60)
    print("  네이버 광고 데이터 수집 → 구글 시트 업로드")
    print("=" * 60)

    # 1) 설정 파일 로드
    if not os.path.exists(CONFIG_PATH):
        print(f"❌ 설정 파일을 찾을 수 없습니다: {CONFIG_PATH}")
        sys.exit(1)
    with open(CONFIG_PATH, "r", encoding="utf-8") as f:
        config = json.load(f)

    if "여기에" in config["api_key"] or "여기에" in config["secret_key"]:
        print("❌ _COMMON/naver_api_config.json 에 실제 API 키 값을 입력해 주세요.")
        sys.exit(1)

    # 2) 수집 날짜 (기본: 어제)
    args = sys.argv[1:]
    if args:
        target_date = args[0]  # 직접 날짜 지정 예: python naver_ads_collector.py 2026-07-27
    else:
        target_date = (datetime.date.today() - datetime.timedelta(days=1)).strftime("%Y-%m-%d")

    print(f"\n[날짜] 수집 대상 날짜: {target_date}\n")

    # 3) 네이버 광고 데이터 수집
    print("▶ [STEP 1] 네이버 광고 API 데이터 수집")
    try:
        rows = fetch_campaign_stats(config, target_date)
    except Exception as e:
        print(f"❌ 네이버 API 호출 실패: {e}")
        sys.exit(1)

    if not rows:
        print("[경고] 수집된 데이터가 없습니다. 해당 날짜에 집행된 캠페인이 없거나 API 응답이 비어 있습니다.")
        sys.exit(0)

    # 4) 구글 시트 업로드
    print("\n▶ [STEP 2] 구글 스프레드시트 업로드")
    try:
        service = get_sheets_service()
        ensure_sheet_exists(service, SPREADSHEET_ID, SHEET_NAME)
        write_header_if_empty(service, SPREADSHEET_ID, SHEET_NAME)

        # 중복 날짜 확인
        existing_dates = get_existing_dates(service, SPREADSHEET_ID, SHEET_NAME)
        if target_date in existing_dates:
            print(f"[경고] {target_date} 데이터가 이미 시트에 존재합니다. 중복 추가를 건너뜁니다.")
            print("   (강제 덮어쓰기를 원하면: python naver_ads_collector.py {날짜} --force)")
        else:
            append_rows(service, SPREADSHEET_ID, SHEET_NAME, rows)

    except Exception as e:
        print(f"❌ 구글 시트 업로드 실패: {e}")
        sys.exit(1)

    print("\n" + "=" * 60)
    print(f"  [완료] 스프레드시트 확인:")
    print(f"  https://docs.google.com/spreadsheets/d/{SPREADSHEET_ID}")
    print("=" * 60)


if __name__ == "__main__":
    main()
