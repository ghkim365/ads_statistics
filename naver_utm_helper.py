# -*- coding: utf-8 -*-
"""
naver_utm_helper.py
===================
네이버 광고 UTM 태깅 자동화 헬퍼 (STEP 1 & STEP 3)

[사용법]
  1) 백업 및 시뮬레이션 (STEP 1)
     d:\antigravity\.venv_administrator\Scripts\python.exe naver_utm_helper.py backup
     
  2) 실제 API 반영 (STEP 3)
     d:\antigravity\.venv_administrator\Scripts\python.exe naver_utm_helper.py apply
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

# 구글 스프레드시트
SPREADSHEET_ID = "1U0a_qiRe7128fkV-10FtdqvVk42QQiKrglxH-rIkHxg"
BACKUP_SHEET_NAME = "naver_utm_backup"

# 네이버 광고 API
NAVER_API_BASE = "https://api.searchad.naver.com"

# ─────────────────────────────────────────────
# Google Sheets Connection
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

def ensure_sheet_exists(service, spreadsheet_id: str, sheet_name: str):
    meta = service.spreadsheets().get(spreadsheetId=spreadsheet_id).execute()
    existing = [s["properties"]["title"] for s in meta.get("sheets", [])]
    if sheet_name not in existing:
        service.spreadsheets().batchUpdate(
            spreadsheetId=spreadsheet_id,
            body={"requests": [{"addSheet": {"properties": {"title": sheet_name}}}]}
        ).execute()
        print(f"  [시트] '{sheet_name}' 탭이 새로 생성되었습니다.")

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
# URL 변환 로직 (UTM 삽입)
# ─────────────────────────────────────────────
def add_utm_to_url(url: str, campaign_name: str) -> str:
    if not url:
        return ""
    parsed = urllib.parse.urlparse(url)
    query = urllib.parse.parse_qs(parsed.query)
    
    # 이미 UTM이 있으면 그대로 반환
    if "utm_source" in query or "utm_medium" in query or "utm_campaign" in query:
        return url
        
    utm_params = f"utm_source=naver&utm_medium=cpc&utm_campaign={urllib.parse.quote(campaign_name)}&utm_term={{keyword}}"
    
    if parsed.query:
        new_query = parsed.query + "&" + utm_params
    else:
        new_query = utm_params
        
    parts = list(parsed)
    parts[4] = new_query
    return urllib.parse.urlunparse(parts)

# ─────────────────────────────────────────────
# STEP 1: 백업 및 시뮬레이션
# ─────────────────────────────────────────────
def run_backup(config: dict):
    print("=" * 60)
    print(" [STEP 1] 네이버 광고 소재 수집 및 시뮬레이션 진행")
    print("=" * 60)
    
    service = get_sheets_service()
    ensure_sheet_exists(service, SPREADSHEET_ID, BACKUP_SHEET_NAME)
    
    # 1) 전체 캠페인 조회
    print("1. 캠페인 목록을 조회합니다...")
    campaigns = naver_request("GET", "/ncc/campaigns", config)
    print(f"   → {len(campaigns)}개 캠페인 확인 완료.")
    
    backup_rows = []
    
    for camp in campaigns:
        camp_id = camp["nccCampaignId"]
        camp_name = camp["name"]
        camp_enabled = camp.get("enable", True)
        
        # 2) 각 캠페인의 광고그룹 조회
        adgroups = naver_request("GET", "/ncc/adgroups", config, params={"nccCampaignId": camp_id})
        for group in adgroups:
            group_id = group["nccAdgroupId"]
            group_name = group["name"]
            group_enabled = group.get("enable", True)
            
            # 3) 각 광고그룹의 소재(Ad) 조회
            ads = naver_request("GET", "/ncc/ads", config, params={"nccAdgroupId": group_id})
            for ad in ads:
                ad_id = ad["nccAdId"]
                ad_type = ad.get("type", "UNKNOWN")
                ad_content = ad.get("ad", {})
                ad_enabled = ad.get("enable", True)
                
                # PC 및 모바일 최종 연결 URL 추출
                pc_final = ad_content.get("pc", {}).get("final", "")
                mo_final = ad_content.get("mobile", {}).get("final", "")
                
                # UTM이 추가될 시뮬레이션 URL 생성
                pc_target = add_utm_to_url(pc_final, camp_name) if pc_final else ""
                mo_target = add_utm_to_url(mo_final, camp_name) if mo_final else ""
                
                # 중복 변경 및 활성화 여부 체크
                status = "대기 (변경 예정)"
                if not camp_enabled or not group_enabled or not ad_enabled:
                    status = "제외 (비활성 캠페인/그룹/소재)"
                elif not pc_final and not mo_final:
                    status = "제외 (랜딩 URL 없음)"
                elif pc_final == pc_target and mo_final == mo_target:
                    status = "제외 (이미 UTM 적용됨)"
                    
                backup_rows.append([
                    camp_name,
                    group_name,
                    ad_id,
                    ad_type,
                    pc_final,
                    pc_target,
                    mo_final,
                    mo_target,
                    status
                ])
                
    # 4) 구글 시트에 백업 내용 저장 (덮어쓰기)
    print(f"2. 구글 시트 '{BACKUP_SHEET_NAME}' 탭에 {len(backup_rows)}개 소재 백업 중...")
    headers = [["캠페인명", "광고그룹명", "소재ID", "소재타입", "PC 원본 URL", "PC 변경 예정 URL", "모바일 원본 URL", "모바일 변경 예정 URL", "업데이트 상태"]]
    
    # 탭 내용 초기화 후 새로 쓰기
    service.spreadsheets().values().clear(
        spreadsheetId=SPREADSHEET_ID,
        range=f"'{BACKUP_SHEET_NAME}'!A:I"
    ).execute()
    
    service.spreadsheets().values().update(
        spreadsheetId=SPREADSHEET_ID,
        range=f"'{BACKUP_SHEET_NAME}'!A1",
        valueInputOption="RAW",
        body={"values": headers + backup_rows}
    ).execute()
    
    print("\n" + "=" * 60)
    print(" ✅ 백업 및 시뮬레이션 완료!")
    print(" 구글 스프레드시트에서 'naver_utm_backup' 탭을 확인하세요.")
    print(f" https://docs.google.com/spreadsheets/d/{SPREADSHEET_ID}")
    print(" [주의] 변경 예정 URL이 올바른지 눈으로 직접 검증한 뒤 'apply'를 진행하세요.")
    print("=" * 60)

# ─────────────────────────────────────────────
# STEP 3: 실제 API 반영
# ─────────────────────────────────────────────
def run_apply(config: dict):
    print("=" * 60)
    print(" [STEP 3] 네이버 광고 실제 UTM 일괄 업데이트 진행")
    print("=" * 60)
    
    service = get_sheets_service()
    
    # 1) 백업 탭 데이터 읽기
    result = service.spreadsheets().values().get(
        spreadsheetId=SPREADSHEET_ID,
        range=f"'{BACKUP_SHEET_NAME}'!A2:I"
    ).execute()
    rows = result.get("values", [])
    
    if not rows:
        print("❌ 백업 데이터가 없습니다. 먼저 'backup' 명령을 통해 백업을 실행하세요.")
        return
        
    print(f"1. 총 {len(rows)}개의 수집 항목 중 대기 중인 항목을 처리합니다...")
    
    updated_count = 0
    skipped_count = 0
    
    for idx, row in enumerate(rows):
        # 행 번호 (1-indexed, 헤더 포함이므로 idx + 2)
        row_num = idx + 2
        
        # 엑셀 컬럼 매핑
        # A:캠페인, B:그룹, C:소재ID, D:타입, E:PC원본, F:PC예정, G:모바일원본, H:모바일예정, I:상태
        if len(row) < 9:
            continue
            
        ad_id = row[2]
        ad_type = row[3]
        pc_target = row[5]
        mo_target = row[7]
        status = row[8]
        
        if status != "대기 (변경 예정)":
            skipped_count += 1
            continue
            
        print(f"   [{updated_count+1}] 소재 ID: {ad_id} 업데이트 중...")
        
        try:
            # 2) 네이버 API로 개별 소재 수정요청
            # 네이버는 수정 시 타입에 맞춰 전체 ad 객체를 넘겨주거나 부분 업데이트 해야 합니다.
            # 가장 확실한 방법은 GET으로 상세를 받아온 뒤 URL부분만 교체해서 PUT하는 것입니다.
            ad_detail = naver_request("GET", f"/ncc/ads/{ad_id}", config)
            
            # URL 업데이트
            if "pc" in ad_detail["ad"]:
                ad_detail["ad"]["pc"]["final"] = pc_target
            if "mobile" in ad_detail["ad"]:
                ad_detail["ad"]["mobile"]["final"] = mo_target
                
            # PUT 호출을 위한 필요 필드 필터링
            update_payload = {
                "nccAdId": ad_id,
                "ad": ad_detail["ad"],
                "inspectStatus": ad_detail.get("inspectStatus", "APPROVED"),
                "type": ad_type
            }
            
            naver_request("PUT", f"/ncc/ads/{ad_id}", config, params={"fields": "ad"}, json_body=update_payload)
            
            # 구글 시트에 상태 업데이트
            service.spreadsheets().values().update(
                spreadsheetId=SPREADSHEET_ID,
                range=f"'{BACKUP_SHEET_NAME}'!I{row_num}",
                valueInputOption="RAW",
                body={"values": [["완료 (반영됨)"]]}
            ).execute()
            
            updated_count += 1
            
            # API Rate Limit 준수 (0.5초 대기)
            time.sleep(0.5)
            
        except Exception as e:
            print(f"   ❌ 소재 ID {ad_id} 업데이트 실패: {e}")
            service.spreadsheets().values().update(
                spreadsheetId=SPREADSHEET_ID,
                range=f"'{BACKUP_SHEET_NAME}'!I{row_num}",
                valueInputOption="RAW",
                body={"values": [[f"오류: {str(e)[:50]}"]]}
            ).execute()
            
    print("\n" + "=" * 60)
    print(" ✅ 실제 API 반영 작업 완료!")
    print(f"    - 업데이트 성공: {updated_count}건")
    print(f"    - 스킵된 건수: {skipped_count}건")
    print(f" 구글 스프레드시트에서 업데이트 상태를 확인하세요.")
    print("=" * 60)

# ─────────────────────────────────────────────
# 실행 분기
# ─────────────────────────────────────────────
def main():
    if not os.path.exists(CONFIG_PATH):
        print(f"❌ 설정 파일을 찾을 수 없습니다: {CONFIG_PATH}")
        sys.exit(1)
        
    with open(CONFIG_PATH, "r", encoding="utf-8") as f:
        config = json.load(f)
        
    args = sys.argv[1:]
    if not args:
        print("사용법:")
        print("  python naver_utm_helper.py backup  (소재 백업 및 시뮬레이션)")
        print("  python naver_utm_helper.py apply   (구글 시트의 변경 사항을 실제 API에 반영)")
        sys.exit(1)
        
    mode = args[0].lower()
    if mode == "backup":
        run_backup(config)
    elif mode == "apply":
        run_apply(config)
    else:
        print(f"❌ 지원하지 않는 모드입니다: {mode}")
        sys.exit(1)

if __name__ == "__main__":
    main()
