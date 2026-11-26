# -*- coding: utf-8 -*-
import os, sys
from google.oauth2 import service_account
from googleapiclient.discovery import build

CRED_PATH = r"D:\Antigravity\credentials\ghkim\ghkim_credentials.json"
SHEET_ID  = "1U0a_qiRe7128fkV-10FtdqvVk42QQiKrglxH-rIkHxg"

def check_recent():
    creds = service_account.Credentials.from_service_account_file(
        CRED_PATH, scopes=["https://www.googleapis.com/auth/spreadsheets"])
    svc = build('sheets', 'v4', credentials=creds)

    res = svc.spreadsheets().values().get(
        spreadsheetId=SHEET_ID,
        range="'google_raw_data'!A:H"
    ).execute()
    rows = res.get('values', [])
    print(f"총 행 수: {len(rows)}")
    print("--- 마지막 15개 행 ---")
    for r in rows[-15:]:
        print(r)

if __name__ == "__main__":
    check_recent()
