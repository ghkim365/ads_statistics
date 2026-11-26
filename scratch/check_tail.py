# -*- coding: utf-8 -*-
from google.oauth2 import service_account
from googleapiclient.discovery import build

CRED_PATH = r"D:\Antigravity\credentials\ghkim\ghkim_credentials.json"
SHEET_ID  = "1U0a_qiRe7128fkV-10FtdqvVk42QQiKrglxH-rIkHxg"

def check_tail():
    creds = service_account.Credentials.from_service_account_file(
        CRED_PATH, scopes=["https://www.googleapis.com/auth/spreadsheets"])
    svc = build('sheets', 'v4', credentials=creds)

    res = svc.spreadsheets().values().get(
        spreadsheetId=SHEET_ID,
        range=f"'google_raw_data'!A250:Z300"
    ).execute()
    rows = res.get('values', [])
    for idx, r in enumerate(rows):
        print(f"Row {250+idx}: {r}")

if __name__ == "__main__":
    check_tail()
