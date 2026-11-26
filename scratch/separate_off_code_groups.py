# -*- coding: utf-8 -*-
import os
import pandas as pd
from google.oauth2 import service_account

excel_path = "analysis/powerlink_refine_result.xlsx"
CREDENTIALS_PATHS = [
    r"D:\Antigravity\credentials\ghkim\ghkim_credentials.json",
    r"D:\Antigravity\credentials\ghkim\ghkim_credentials_crawler-hifus_20260221.json",
]
SPREADSHEET_ID = "1S---T7p5Um-vx6zq_BLH5T6tStK1UZRe2RGAjNUC_YY"

xls = pd.ExcelFile(excel_path)
sheets_data = {sn: pd.read_excel(xls, sn) for sn in xls.sheet_names}

df_code_all = sheets_data.get("Z_보류_비활성_상품코드", pd.DataFrame())

off_target_groups = ["A_코드_1_x", "A_코드_2_x", "F_코드_X"]

mask_off = df_code_all["광고그룹"].astype(str).str.strip().isin(off_target_groups)

df_off_groups = df_code_all[mask_off].copy()
df_code_rem = df_code_all[~mask_off].copy()

print(f"OFF 그룹 분리 키워드 수 (A_코드_1_x, A_코드_2_x, F_코드_X): {len(df_off_groups):,}개")
print(f"잔여 상품코드 보류 키워드 수: {len(df_code_rem):,}개")

# 추천의견 / 상세이유 업데이트
df_off_groups["추천의견"] = "삭제/이동"
df_off_groups["상세이유"] = "광고그룹 자체 OFF 처리확정 (A_코드_1_x, A_코드_2_x, F_코드_X)"

# 시트 맵 업데이트
new_sheets_data = {}
for sn, df in sheets_data.items():
    if sn == "Z_보류_비활성_상품코드":
        new_sheets_data["Z_보류_비활성_코드그룹_OFF"] = df_off_groups
        new_sheets_data["Z_보류_비활성_상품코드"] = df_code_rem
    else:
        new_sheets_data[sn] = df

with pd.ExcelWriter(excel_path, engine='openpyxl') as writer:
    for sn, df in new_sheets_data.items():
        df.to_excel(writer, sheet_name=sn, index=False)

print("로컬 엑셀 파일 갱신 완료!")

# 구글 시트 동기화
key_file = None
for path in CREDENTIALS_PATHS:
    if os.path.exists(path):
        key_file = path
        break

if key_file:
    try:
        import gspread
        creds = service_account.Credentials.from_service_account_file(
            key_file, scopes=["https://www.googleapis.com/auth/spreadsheets", "https://www.googleapis.com/auth/drive"]
        )
        client = gspread.authorize(creds)
        ss = client.open_by_key(SPREADSHEET_ID)

        # 기존 워크시트 목록 읽기
        existing_ws = {w.title: w for w in ss.worksheets()}

        for sn, df in new_sheets_data.items():
            if sn in existing_ws:
                ws = existing_ws[sn]
            else:
                ws = ss.add_worksheet(title=sn, rows=max(100, len(df) + 10), cols=max(20, len(df.columns) + 2))

            ws.clear()
            df_clean = df.fillna("")
            data_to_upload = [df_clean.columns.tolist()] + df_clean.values.tolist()
            ws.update(data_to_upload)
            print(f"구글 시트 동기화 완료: [{sn}] ({len(df):,}행)")

        print("구글 시트 전체 동기화 성공!")
    except Exception as ex:
        print(f"구글 시트 동기화 실패: {ex}")
else:
    print("구글 자격증명 파일 없음.")
