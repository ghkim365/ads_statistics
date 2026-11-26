# -*- coding: utf-8 -*-
from google.oauth2 import service_account
from googleapiclient.discovery import build

CRED_PATH = r"D:\Antigravity\credentials\ghkim\ghkim_credentials.json"
SHEET_ID  = "1U0a_qiRe7128fkV-10FtdqvVk42QQiKrglxH-rIkHxg"

def check_naver_data():
    creds = service_account.Credentials.from_service_account_file(
        CRED_PATH, scopes=["https://www.googleapis.com/auth/spreadsheets"])
    svc = build('sheets', 'v4', credentials=creds)

    res = svc.spreadsheets().values().get(
        spreadsheetId=SHEET_ID,
        range=f"'naver_raw_data'!A1:Z2000"
    ).execute()
    rows = res.get('values', [])
    if not rows:
        print("No data in naver_raw_data")
        return

    total_spend = 0.0
    camp_spend = {}

    for r in rows[1:]:
        if not r or len(r) < 6:
            continue
        d_str = str(r[0]).strip()
        if "2026-09-01" <= d_str <= "2026-09-29":
            camp_name = str(r[2]).strip()
            spend = float(r[5]) if r[5] else 0.0
            total_spend += spend
            camp_spend[camp_name] = camp_spend.get(camp_name, 0.0) + spend

    print("Naver Spend Sum (09-01 ~ 09-29):", f"{total_spend:,.0f} KRW")
    for cname, sp in camp_spend.items():
        print(f"  - {cname}: {sp:,.0f} KRW")

if __name__ == "__main__":
    check_naver_data()
