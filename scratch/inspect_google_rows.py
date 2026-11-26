# -*- coding: utf-8 -*-
import os, sys
from google.oauth2 import service_account
from googleapiclient.discovery import build

CRED_PATH = r"D:\Antigravity\credentials\ghkim\ghkim_credentials.json"
SHEET_ID  = "1U0a_qiRe7128fkV-10FtdqvVk42QQiKrglxH-rIkHxg"

def check_rows():
    creds = service_account.Credentials.from_service_account_file(
        CRED_PATH, scopes=["https://www.googleapis.com/auth/spreadsheets"])
    svc = build('sheets', 'v4', credentials=creds)

    res = svc.spreadsheets().values().get(
        spreadsheetId=SHEET_ID,
        range="'google_raw_data'!A1:H1000"
    ).execute()
    rows = res.get('values', [])
    print(f"헤더: {rows[0]}")
    target_rows = [r for r in rows[1:] if len(r) > 0 and r[0] >= '2026-09-22' and r[0] <= '2026-09-28']
    print(f"\n[2026-09-22 ~ 2026-09-28 구글 시트 행 목록 ({len(target_rows)}건)]:")
    for r in target_rows:
        print(r)

if __name__ == "__main__":
    check_rows()
