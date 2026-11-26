# -*- coding: utf-8 -*-
"""
Fursys 공홈 실검색 기반 상품코드 활성 여부 재판정 스크립트
=============================================================
대상: analysis/powerlink_refine_result.xlsx 의 Z_보류_비활성_상품코드 시트 (1,038개)
방식: fursys-store.com/product/search.html?keyword={코드} 를 requests로 호출,
      SSR HTML에서 검색 결과 수를 파싱하여 활성/비활성 재판정
결과: 엑셀에 '공홈검색수' 컬럼 추가 및 재분류 시트 생성 후 구글 시트 동기화
"""
import sys
import io
# Windows cp949 콘솔 인코딩 오류 방지: stdout을 UTF-8로 강제
if sys.stdout.encoding and sys.stdout.encoding.lower() != 'utf-8':
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')

import os
import re
import time
import requests
from bs4 import BeautifulSoup
import pandas as pd
from google.oauth2 import service_account

# ─── 설정 ────────────────────────────────────────────────────────────────────
EXCEL_PATH = "analysis/powerlink_refine_result.xlsx"
SHEET_NAME = "Z_공홈확인_복구대상"   # 이전 버그 실행으로 여기에 125개가 모두 들어있음
SHEET_INACTIVE = "Z_보류_비활성_상품코드"  # 진짜 비활성 복원 대상
SHEET_ACTIVE   = "Z_공홈확인_복구대상"     # 진짜 활성 확인 대상

SPREADSHEET_ID = "1S---T7p5Um-vx6zq_BLH5T6tStK1UZRe2RGAjNUC_YY"
CREDENTIALS_PATHS = [
    r"D:\Antigravity\credentials\ghkim\ghkim_credentials.json",
    r"D:\Antigravity\credentials\ghkim\ghkim_credentials_crawler-hifus_20260221.json",
]

BASE_URL = "https://fursys-store.com/product/search.html"
HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/127.0.0.0 Safari/537.36"
    ),
    "Accept-Language": "ko-KR,ko;q=0.9",
}
REQUEST_DELAY = 0.3   # 초당 ~3건 요청 (서버 부하 방지)
REQUEST_TIMEOUT = 10

# ─── 검색 함수 ────────────────────────────────────────────────────────────────
def search_fursys(keyword: str) -> dict:
    """
    Fursys 공홈에서 keyword 검색 후 결과 수와 활성 여부를 반환합니다.
    Returns: {"count": int, "is_active": bool, "status": str}
    """
    try:
        resp = requests.get(
            BASE_URL,
            params={"keyword": keyword},
            headers=HEADERS,
            timeout=REQUEST_TIMEOUT,
        )
        resp.raise_for_status()

        html = resp.text
        soup = BeautifulSoup(html, "lxml")

        # ① 상품 목록 li 개수로 판단 (가장 신뢰도 높음 - 실검증 확인)
        #    ul.prdList li 가 1개 이상이면 실제 검색결과 있음
        product_items = soup.select("ul.prdList li")
        li_count = len(product_items)

        if li_count > 0:
            return {"count": li_count, "is_active": True, "status": "공홈_검색됨"}
        else:
            return {"count": 0, "is_active": False, "status": "공홈_미검색"}

    except requests.exceptions.Timeout:
        return {"count": -1, "is_active": None, "status": "타임아웃"}
    except requests.exceptions.RequestException as e:
        return {"count": -1, "is_active": None, "status": f"요청오류({type(e).__name__})"}
    except Exception as e:
        return {"count": -1, "is_active": None, "status": f"파싱오류({type(e).__name__})"}


# ─── 메인 ────────────────────────────────────────────────────────────────────
def main():
    print("=" * 60)
    print("Fursys 공홈 실검색 기반 상품코드 재판정")
    print("=" * 60)

    # 엑셀 로드
    xls = pd.ExcelFile(EXCEL_PATH)
    all_sheets = {sn: pd.read_excel(xls, sn) for sn in xls.sheet_names}
    df = all_sheets.get(SHEET_NAME, pd.DataFrame()).copy()

    if df.empty:
        print(f"[오류] '{SHEET_NAME}' 시트를 찾을 수 없거나 비어 있습니다.")
        return

    total = len(df)
    print(f"총 {total:,}개 키워드 재판정 시작\n")

    # 결과 컬럼 초기화
    df["공홈검색수"]   = 0
    df["공홈활성여부"] = ""
    df["공홈판정결과"] = ""

    # 키워드 컬럼 확인
    kw_col = "키워드"
    if kw_col not in df.columns:
        print(f"[오류] '{kw_col}' 컬럼이 없습니다. 컬럼 목록: {df.columns.tolist()}")
        return

    # 재판정 루프
    active_count = 0
    inactive_count = 0
    error_count = 0

    for i, (idx, row) in enumerate(df.iterrows()):
        keyword = str(row[kw_col]).strip()
        result = search_fursys(keyword)

        df.at[idx, "공홈검색수"]   = result["count"]
        df.at[idx, "공홈활성여부"] = "활성" if result["is_active"] else ("비활성" if result["is_active"] is False else "오류")
        df.at[idx, "공홈판정결과"] = result["status"]

        if result["is_active"] is True:
            active_count += 1
            tag = "[OK]"
        elif result["is_active"] is False:
            inactive_count += 1
            tag = "[NO]"
        else:
            error_count += 1
            tag = "[ERR]"

        # 진행 상황 출력 (10건마다)
        if (i + 1) % 10 == 0 or (i + 1) == total:
            print(f"[{i+1:4d}/{total}] {tag} '{keyword}' -> {result['status']} (count: {result['count']})")
        else:
            # 진행률만 간단히 표시
            if (i + 1) % 50 == 0:
                pct = (i + 1) / total * 100
                print(f"  ... {i+1}/{total} ({pct:.1f}%) 처리중")

        time.sleep(REQUEST_DELAY)

    # 요약 출력
    print("\n" + "=" * 60)
    print(f"재판정 완료!")
    print(f"  [OK]  공홈 활성 (복구 대상): {active_count:,}개")
    print(f"  [NO]  공홈 미검색 (비활성 유지): {inactive_count:,}개")
    print(f"  [ERR] 판정 오류 (재확인 필요): {error_count:,}개")
    print("=" * 60)

    # 결과 분리: 공홈 검색 = 활성 복구 대상 / 미검색 = 비활성 유지
    df_revived  = df[df["공홈활성여부"] == "활성"].copy()   # 복구 대상
    df_inactive = df[df["공홈활성여부"] != "활성"].copy()  # 비활성 유지

    # 복구 대상에 의견 업데이트
    df_revived["추천의견"] = "복구_운영유지"
    df_revived["상세이유"] = "공홈 검색 확인됨 → 활성 상품코드로 재분류"

    # 시트 교체
    new_sheets = {}
    for sn, sdf in all_sheets.items():
        if sn == SHEET_NAME:
            new_sheets["Z_보류_비활성_상품코드"]    = df_inactive   # 진짜 비활성만 남김
            new_sheets["Z_공홈확인_복구대상"]        = df_revived    # 복구 대상 분리
        else:
            new_sheets[sn] = sdf

    # 엑셀 저장
    with pd.ExcelWriter(EXCEL_PATH, engine="openpyxl") as writer:
        for sn, sdf in new_sheets.items():
            sdf.to_excel(writer, sheet_name=sn, index=False)
    print(f"\n[완료] 로컬 엑셀 저장: {EXCEL_PATH}")
    print(f"  • Z_보류_비활성_상품코드 → {len(df_inactive):,}개 (비활성 유지)")
    print(f"  • Z_공홈확인_복구대상     → {len(df_revived):,}개 (복구 대상)")

    # 구글 시트 동기화
    key_file = next((p for p in CREDENTIALS_PATHS if os.path.exists(p)), None)
    if not key_file:
        print("\n[스킵] 구글 자격증명 파일 없음 → 로컬 엑셀만 저장됨.")
        return

    try:
        import gspread
        creds = service_account.Credentials.from_service_account_file(
            key_file,
            scopes=[
                "https://www.googleapis.com/auth/spreadsheets",
                "https://www.googleapis.com/auth/drive",
            ],
        )
        client = gspread.authorize(creds)
        ss = client.open_by_key(SPREADSHEET_ID)
        existing_ws = {w.title: w for w in ss.worksheets()}

        sync_targets = {
            "Z_보류_비활성_상품코드": df_inactive,
            "Z_공홈확인_복구대상":    df_revived,
        }

        for sn, sdf in sync_targets.items():
            if sn in existing_ws:
                ws = existing_ws[sn]
            else:
                ws = ss.add_worksheet(
                    title=sn,
                    rows=max(100, len(sdf) + 10),
                    cols=max(20, len(sdf.columns) + 2),
                )
            ws.clear()
            df_clean = sdf.fillna("")
            data_to_upload = [df_clean.columns.tolist()] + df_clean.values.tolist()
            ws.update(data_to_upload)
            print(f"  [구글 시트 동기화] [{sn}] → {len(sdf):,}행 업로드 완료")

        print("\n구글 시트 전체 동기화 성공!")

    except Exception as ex:
        print(f"\n[경고] 구글 시트 동기화 실패: {ex}")
        print("로컬 엑셀 파일은 정상 저장됨.")


if __name__ == "__main__":
    main()
