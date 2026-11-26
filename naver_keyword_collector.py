# -*- coding: utf-8 -*-
"""
naver_keyword_collector.py
==========================
네이버 키워드별 일별 성과 수집 → 구글 시트(naver_keyword_raw_data) 자동 적재

[사용법]
  d:\antigravity\.venv_administrator\Scripts\python.exe naver_keyword_collector.py
  d:\antigravity\.venv_administrator\Scripts\python.exe naver_keyword_collector.py 2026-07-27
"""
import os, sys, io, json, time, hmac, hashlib, base64, datetime, requests
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

from google.oauth2 import service_account
from googleapiclient.discovery import build

# ── 설정 ────────────────────────────────────────────
BASE_DIR      = os.path.dirname(os.path.abspath(__file__))
CONFIG_PATH   = os.path.join(BASE_DIR, "_COMMON", "naver_api_config.json")
CRED_PATH     = os.path.join(os.path.dirname(BASE_DIR), "credentials", "ghkim", "ghkim_credentials.json")
SHEET_ID      = "1U0a_qiRe7128fkV-10FtdqvVk42QQiKrglxH-rIkHxg"
SHEET_NAME    = "naver_keyword_raw_data"
NAVER_BASE    = "https://api.searchad.naver.com"
BATCH_SIZE    = 100   # API 요청 시 한 번에 처리할 키워드 수

# ── 네이버 API 서명 ──────────────────────────────────
def make_headers(config, method, uri):
    ts  = str(int(round(time.time() * 1000)))
    msg = f"{ts}.{method}.{uri}"
    sig = base64.b64encode(
        hmac.new(config["secret_key"].encode(), msg.encode(), hashlib.sha256).digest()
    ).decode()
    return {
        "X-Timestamp": ts, "X-Signature": sig,
        "X-API-KEY": config["api_key"],
        "X-Customer": str(config["customer_id"]),
        "Content-Type": "application/json; charset=UTF-8",
    }

def naver_get(config, uri, params=None):
    resp = requests.get(NAVER_BASE + uri, headers=make_headers(config, "GET", uri), params=params, timeout=30)
    if not resp.ok:
        print(f"  [API 오류] {resp.status_code}: {resp.text[:200]}")
    resp.raise_for_status()
    return resp.json()

# ── 구글 시트 서비스 ──────────────────────────────────
def get_sheets():
    creds = service_account.Credentials.from_service_account_file(
        CRED_PATH, scopes=["https://www.googleapis.com/auth/spreadsheets"])
    return build("sheets", "v4", credentials=creds)

def ensure_sheet(svc, name):
    meta = svc.spreadsheets().get(spreadsheetId=SHEET_ID).execute()
    tabs = [s["properties"]["title"] for s in meta.get("sheets", [])]
    if name not in tabs:
        svc.spreadsheets().batchUpdate(
            spreadsheetId=SHEET_ID,
            body={"requests": [{"addSheet": {"properties": {"title": name}}}]}
        ).execute()
        print(f"  [시트] '{name}' 탭 생성 완료")

def write_header_if_empty(svc):
    res = svc.spreadsheets().values().get(
        spreadsheetId=SHEET_ID, range=f"'{SHEET_NAME}'!A1:H1"
    ).execute()
    if not res.get("values"):
        svc.spreadsheets().values().update(
            spreadsheetId=SHEET_ID, range=f"'{SHEET_NAME}'!A1",
            valueInputOption="RAW",
            body={"values": [["날짜", "캠페인명", "광고그룹명", "키워드ID", "키워드", "노출수", "클릭수", "광고비(원)"]]}
        ).execute()

def get_existing_dates(svc):
    res = svc.spreadsheets().values().get(
        spreadsheetId=SHEET_ID, range=f"'{SHEET_NAME}'!A2:A"
    ).execute()
    return {r[0] for r in res.get("values", []) if r}

def batch_append(svc, rows):
    # 구글 시트 쓰기 한도(분당 60회) 예방: 배치로 한 번에 전송
    svc.spreadsheets().values().append(
        spreadsheetId=SHEET_ID, range=f"'{SHEET_NAME}'!A1",
        valueInputOption="RAW", insertDataOption="INSERT_ROWS",
        body={"values": rows}
    ).execute()

# ── 성과 수집 핵심 로직 ───────────────────────────────
def fetch_keyword_stats(config, date_str, keyword_ids):
    """keyword_ids 목록에 대한 일별 성과를 배치로 조회"""
    all_stats = {}
    for i in range(0, len(keyword_ids), BATCH_SIZE):
        chunk = keyword_ids[i:i+BATCH_SIZE]
        params = [("ids", kid) for kid in chunk]
        params += [
            ("fields", '["clkCnt","impCnt","salesAmt"]'),
            ("timeUnit", "DAY"),
            ("timeRange", json.dumps({"since": date_str, "until": date_str})),
        ]
        try:
            resp = requests.get(
                NAVER_BASE + "/stats",
                headers=make_headers(config, "GET", "/stats"),
                params=params, timeout=30
            )
            if resp.ok:
                data = resp.json()
                reports = data if isinstance(data, list) else data.get("data", [])
                for item in reports:
                    all_stats[item.get("id", "")] = item
            else:
                print(f"  [통계 오류] chunk {i//BATCH_SIZE+1}: {resp.status_code} {resp.text[:100]}")
        except Exception as e:
            print(f"  [통계 요청 실패] chunk {i//BATCH_SIZE+1}: {e}")
        time.sleep(0.3)  # Rate limit 준수
    return all_stats

# ── 메인 ─────────────────────────────────────────────
def main():
    print("=" * 60)
    print("  네이버 키워드별 성과 수집 → 구글 시트 업로드")
    print("=" * 60)

    with open(CONFIG_PATH, encoding="utf-8") as f:
        config = json.load(f)

    # 수집 날짜 결정
    #   인자 없음            → 최근 7일 (어제부터 7일 전까지)
    #   YYYY-MM-DD           → 해당 하루
    #   YYYY-MM-DD YYYY-MM-DD → 기간 (시작일~종료일)
    args = sys.argv[1:]
    if len(args) >= 2:
        d0 = datetime.date.fromisoformat(args[0]); d1 = datetime.date.fromisoformat(args[1])
        target_dates = [(d0 + datetime.timedelta(days=i)).isoformat() for i in range((d1 - d0).days + 1)]
    elif len(args) == 1:
        target_dates = [args[0]]
    else:
        today = datetime.date.today()
        target_dates = [(today - datetime.timedelta(days=i)).isoformat() for i in range(7, 0, -1)]

    # 이미 시트에 있는 날짜는 API 호출 전에 제외
    svc = get_sheets()
    ensure_sheet(svc, SHEET_NAME)
    write_header_if_empty(svc)
    existing_dates = get_existing_dates(svc)
    skipped = [d for d in target_dates if d in existing_dates]
    target_dates = [d for d in target_dates if d not in existing_dates]
    if skipped:
        print(f"\n[건너뜀] 이미 존재하는 날짜 {len(skipped)}개: {skipped[0]} ~ {skipped[-1]}")
    if not target_dates:
        print("\n수집할 새 날짜가 없습니다.")
        return
    print(f"\n[날짜] 수집 대상 {len(target_dates)}일: {target_dates[0]} ~ {target_dates[-1]}\n")

    # ── 1) 캠페인 → 광고그룹 → 키워드 목록 수집 ──────────
    print("[STEP 1] 캠페인 및 키워드 목록 수집 중...")
    campaigns = naver_get(config, "/ncc/campaigns")
    
    # 상태 기반 활성 캠페인 필터 (userLock=False이고 status가 ELIGIBLE이거나 PAUSED가 아닌 것)
    # 단순하게: 구글 시트 캠페인 탭의 ON 캠페인 ID 목록을 직접 활용
    active_camp_names = {"퍼시스_PC", "퍼시스_Mobile", "솔루션_PC", "오피언", "퍼시스_쇼핑_신규"}
    active_campaigns = [c for c in campaigns if c.get("name") in active_camp_names]
    print(f"  → 수집 대상 활성 캠페인: {len(active_campaigns)}개 {[c['name'] for c in active_campaigns]}")

    keyword_meta = {}  # {keyword_id: {camp_name, group_name, keyword_text}}

    for camp in active_campaigns:
        camp_name = camp["name"]
        camp_id   = camp["nccCampaignId"]
        adgroups  = naver_get(config, "/ncc/adgroups", params={"nccCampaignId": camp_id})
        for grp in adgroups:
            grp_id   = grp["nccAdgroupId"]
            grp_name = grp["name"]
            try:
                keywords = naver_get(config, "/ncc/keywords", params={"nccAdgroupId": grp_id})
                for kw in keywords:
                    kid = kw.get("nccKeywordId", "")
                    keyword_meta[kid] = {
                        "camp_name": camp_name,
                        "grp_name":  grp_name,
                        "keyword":   kw.get("keyword", ""),
                    }
            except Exception as e:
                print(f"  [키워드 오류] {grp_name}: {e}")
            time.sleep(0.2)

    print(f"  → 총 키워드 수집: {len(keyword_meta)}개")

    if not keyword_meta:
        print("수집된 키워드가 없습니다.")
        return

    keyword_ids = list(keyword_meta.keys())
    for target_date in target_dates:
        # ── 2) 키워드별 통계 조회 ─────────────────────────
        print(f"\n[STEP 2] {target_date} 성과 데이터 조회 중...")
        stats = fetch_keyword_stats(config, target_date, keyword_ids)
        print(f"  → 성과 데이터 수신: {len(stats)}건")

        # ── 3) 구글 시트 업로드 (노출 1회 이상 키워드만 저장) ──
        rows = []
        for kid, meta in keyword_meta.items():
            stat = stats.get(kid, {})
            imp = int(stat.get("impCnt", 0))
            if imp <= 0:
                continue
            rows.append([
                target_date,
                meta["camp_name"],
                meta["grp_name"],
                kid,
                meta["keyword"],
                imp,
                int(stat.get("clkCnt", 0)),
                int(stat.get("salesAmt", 0)),
            ])

        if rows:
            batch_append(svc, rows)  # 날짜당 한 번의 API 호출
            print(f"  [STEP 3] {target_date}: 노출 키워드 {len(rows)}개 행 업로드 완료!")
        else:
            print(f"  [경고] {target_date}: 노출된 키워드가 없어 업로드할 행이 없습니다.")

    print("\n" + "=" * 60)
    print("  [완료] 구글 시트 확인:")
    print(f"  https://docs.google.com/spreadsheets/d/{SHEET_ID}")
    print("=" * 60)


if __name__ == "__main__":
    main()
