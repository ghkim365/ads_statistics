# -*- coding: utf-8 -*-
"""
naver_utm_powerlink_helper.py
=============================
네이버 파워링크 키워드 URL UTM 자동 태깅 스크립트 (구글 시트 naver_mas_powerlink 직접 갱신)
"""

import os
import sys
import json
import time
import hmac
import hashlib
import base64
import urllib.parse
import requests
import io

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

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

# 대상 구글 스프레드시트 (ads_naver_mas_data)
SPREADSHEET_ID = "1_VktJZiaeF23MHR2erFPNeNS0A2CGTQxjMmsZngjQ0o"
# 처리할 시트 목록 (명령행 인수로 지정하거나 기본값 사용)
DEFAULT_SHEETS = ["naver_mas_powerlink", "naver_mas_shopping", "naver_mas_contents"]
SHEET_NAME = "naver_mas_powerlink"  # 단일 시트 실행 시 사용

# 네이버 광고 API 베이스 URL
NAVER_API_BASE = "https://api.searchad.naver.com"

# ─────────────────────────────────────────────
# Google Sheets 연결 및 인증
# ─────────────────────────────────────────────
from google.oauth2 import service_account
from googleapiclient.discovery import build

def get_sheets_service():
    key_file = None
    for path in CREDENTIALS_PATHS:
        if os.path.exists(path):
            key_file = path
            break
    if not key_file:
        raise FileNotFoundError(f"Google credentials not found in: {CREDENTIALS_PATHS}")
    creds = service_account.Credentials.from_service_account_file(
        key_file,
        scopes=["https://www.googleapis.com/auth/spreadsheets"]
    )
    return build("sheets", "v4", credentials=creds)

# ─────────────────────────────────────────────
# 네이버 API 서명 및 공통 요청
# ─────────────────────────────────────────────
def make_signature(secret_key: str, method: str, uri: str) -> dict:
    timestamp = str(int(round(time.time() * 1000)))
    message = f"{timestamp}.{method}.{uri}"
    raw_sig = hmac.new(secret_key.encode("utf-8"), message.encode("utf-8"), hashlib.sha256).digest()
    signature = base64.b64encode(raw_sig).decode("utf-8")
    return {
        "X-Timestamp": timestamp,
        "X-Signature": signature,
        "Content-Type": "application/json; charset=UTF-8",
    }

def naver_request(method: str, uri: str, config: dict, params: dict = None, json_body: dict = None) -> dict:
    headers = make_signature(config["secret_key"], method.upper(), uri)
    headers["X-API-KEY"] = config["api_key"]
    headers["X-Customer"] = str(config["customer_id"])
    url = NAVER_API_BASE + uri
    
    resp = requests.request(method, url, headers=headers, params=params, json=json_body, timeout=30)
    if not resp.ok:
        print(f"❌ [네이버 API 오류] status={resp.status_code}, response={resp.text[:300]}")
    resp.raise_for_status()
    return resp.json()

# ─────────────────────────────────────────────
# UTM 파라미터 빌더
# ─────────────────────────────────────────────
def build_utm_url(base_url: str, campaign_name: str, adgroup_name: str) -> str:
    if not base_url:
        return ""
    
    parsed = urllib.parse.urlparse(base_url)
    query = urllib.parse.parse_qs(parsed.query)
    
    # 이미 UTM이 있으면 제거 후 덮어쓰거나, 그대로 둘지 여부 -> 덮어씌움
    # 정제된 쿼리 스트링 빌드 (기존 UTM 파라미터 제외)
    clean_params = []
    for k, v in query.items():
        if k not in ["utm_source", "utm_medium", "utm_campaign", "utm_content", "utm_term"]:
            for val in v:
                clean_params.append(f"{k}={urllib.parse.quote(val)}")
                
    # 새 UTM 파라미터 생성
    enc_campaign = urllib.parse.quote(campaign_name)
    enc_adgroup = urllib.parse.quote(adgroup_name)
    utm_string = f"utm_source=naver&utm_medium=cpc&utm_campaign={enc_campaign}&utm_content={enc_adgroup}&utm_term={{keyword}}"
    
    clean_params.append(utm_string)
    new_query = "&".join(clean_params)
    
    parts = list(parsed)
    parts[4] = new_query
    return urllib.parse.urlunparse(parts)

# ─────────────────────────────────────────────
# 메인 자동화 로직
# ─────────────────────────────────────────────
def process_sheet(sheet_name: str, config: dict, service, adgroup_landing_map: dict):
    """단일 시트에 대해 UTM URL 기입 작업을 수행합니다."""
    print(f"\n{'─' * 50}")
    print(f" 📄 [{sheet_name}] 처리 시작")
    print(f"{'─' * 50}")
    
    range_to_read = f"'{sheet_name}'!A1:K"
    result = service.spreadsheets().values().get(
        spreadsheetId=SPREADSHEET_ID,
        range=range_to_read
    ).execute()
    rows = result.get("values", [])
    
    if len(rows) < 3:
        print(f"   ⚠️ [{sheet_name}] 처리할 행이 없습니다. 건너뜁니다.")
        return 0
        
    print(f"   - {len(rows)}개 행 로드 완료")
    
    updated_count = 0
    skipped_count = 0
    
    for idx in range(2, len(rows)):
        row = rows[idx]
        while len(row) < 11:
            row.append("")
        
        camp_name = row[3]
        group_id = row[4]
        group_name = row[5]
        
        landing_info = adgroup_landing_map.get(group_id)
        if not landing_info:
            skipped_count += 1
            continue
            
        pc_base = landing_info.get("pc", "")
        mo_base = landing_info.get("mobile", "")
        
        row[8] = build_utm_url(pc_base, camp_name, group_name) if pc_base else ""
        row[9] = build_utm_url(mo_base, camp_name, group_name) if mo_base else ""
        updated_count += 1
    
    service.spreadsheets().values().update(
        spreadsheetId=SPREADSHEET_ID,
        range=f"'{sheet_name}'!A1",
        valueInputOption="RAW",
        body={"values": rows}
    ).execute()
    
    print(f"   ✅ {updated_count}개 키워드 URL 갱신 완료! (스킵: {skipped_count}개)")
    return updated_count


def main():
    print("=" * 60)
    print(" 🚀 네이버 광고 키워드 URL UTM 자동 태깅 시작")
    print("=" * 60)
    
    # 명령행 인수로 시트 목록 지정 가능 (없으면 DEFAULT_SHEETS 전체 처리)
    target_sheets = sys.argv[1:] if len(sys.argv) > 1 else DEFAULT_SHEETS
    
    # 1) 설정 파일 읽기
    if not os.path.exists(CONFIG_PATH):
        print(f"❌ 설정 파일을 찾을 수 없습니다: {CONFIG_PATH}")
        sys.exit(1)
        
    with open(CONFIG_PATH, "r", encoding="utf-8") as f:
        config = json.load(f)
        
    # 2) 네이버 광고 API에서 광고그룹별 소재의 기본 랜딩 URL 조회
    print(f"1. 처리 대상 시트: {', '.join(target_sheets)}")
    print("2. 네이버 Ads API로부터 광고그룹별 기본 랜딩 URL 수집 중...")
    try:
        campaigns = naver_request("GET", "/ncc/campaigns", config)
        print(f"   - 총 {len(campaigns)}개 캠페인 확인")
    except Exception as e:
        print(f"❌ 네이버 API 통신 실패: {e}")
        sys.exit(1)
        
    adgroup_landing_map = {} # {adgroup_id: {"pc": "...", "mobile": "..."}}
    
    for camp in campaigns:
        camp_id = camp["nccCampaignId"]
        try:
            adgroups = naver_request("GET", "/ncc/adgroups", config, params={"nccCampaignId": camp_id})
            for group in adgroups:
                group_id = group["nccAdgroupId"]
                ads = naver_request("GET", "/ncc/ads", config, params={"nccAdgroupId": group_id})
                pc_url = ""
                mo_url = ""
                for ad in ads:
                    if ad.get("enable", True):
                        ad_content = ad.get("ad", {})
                        pc_url = ad_content.get("pc", {}).get("final", "")
                        mo_url = ad_content.get("mobile", {}).get("final", "")
                        if pc_url or mo_url:
                            break
                adgroup_landing_map[group_id] = {"pc": pc_url, "mobile": mo_url}
        except Exception as e:
            print(f"   ⚠️ 캠페인 {camp_id} 처리 중 오류: {e}")
            
    print(f"   → 총 {len(adgroup_landing_map)}개 광고그룹 랜딩 페이지 맵 완성")
    
    # 3) 구글 시트 서비스 준비
    print("3. 구글 시트 서비스 연결 중...")
    try:
        service = get_sheets_service()
    except Exception as e:
        print(f"❌ 구글 시트 연결 실패: {e}")
        sys.exit(1)
    
    # 4) 각 시트별로 UTM 기입 처리
    print("\n4. 시트별 키워드 UTM URL 생성 및 업데이트 중...")
    total_updated = 0
    for sheet_name in target_sheets:
        try:
            cnt = process_sheet(sheet_name, config, service, adgroup_landing_map)
            total_updated += cnt
        except Exception as e:
            print(f"   ❌ [{sheet_name}] 처리 중 오류 발생: {e}")
        
    print("\n" + "=" * 60)
    print(" 🎉 전체 UTM 일괄 태깅 완료!")
    print(f"   - 처리된 시트: {', '.join(target_sheets)}")
    print(f"   - 총 업데이트된 키워드: {total_updated} 개")
    print(f"   - 구글 시트 링크: https://docs.google.com/spreadsheets/d/{SPREADSHEET_ID}")
    print("=" * 60)

if __name__ == "__main__":
    main()
