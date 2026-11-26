# -*- coding: utf-8 -*-
import os, sys, json
from google.oauth2 import service_account
from googleapiclient.discovery import build

CRED_PATH = r"D:\Antigravity\credentials\ghkim\ghkim_credentials.json"
SHEET_ID  = "1U0a_qiRe7128fkV-10FtdqvVk42QQiKrglxH-rIkHxg"

def check_sheet():
    creds = service_account.Credentials.from_service_account_file(
        CRED_PATH, scopes=["https://www.googleapis.com/auth/spreadsheets"])
    svc = build('sheets', 'v4', credentials=creds)

    spreadsheet = svc.spreadsheets().get(spreadsheetId=SHEET_ID).execute()
    sheet_names = [s['properties']['title'] for s in spreadsheet.get('sheets', [])]
    print(f"[시트 목록] {sheet_names}")

    for sheet_name in sheet_names:
        if 'google' in sheet_name.lower():
            res = svc.spreadsheets().values().get(
                spreadsheetId=SHEET_ID,
                range=f"'{sheet_name}'!A1:Z30"
            ).execute()
            rows = res.get('values', [])
            print(f"\n--- [{sheet_name}] 상위 30행 ---")
            for idx, r in enumerate(rows[:10]):
                print(f"Row {idx+1}: {r}")
            print(f"총 행 수: {len(rows)}")

if __name__ == "__main__":
    check_sheet()
