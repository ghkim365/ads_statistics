# -*- coding: utf-8 -*-
import os, sys, json
from google.oauth2 import service_account
from googleapiclient.discovery import build

CRED_PATH = r"D:\Antigravity\credentials\ghkim\ghkim_credentials.json"
SHEET_ID  = "1U0a_qiRe7128fkV-10FtdqvVk42QQiKrglxH-rIkHxg"

def clean_and_sort_google_sheet():
    creds = service_account.Credentials.from_service_account_file(
        CRED_PATH, scopes=["https://www.googleapis.com/auth/spreadsheets"])
    svc = build('sheets', 'v4', credentials=creds)

    sheet_name = "google_raw_data"
    
    # 전체 데이터 읽기
    res = svc.spreadsheets().values().get(
        spreadsheetId=SHEET_ID,
        range=f"'{sheet_name}'!A1:Z1000"
    ).execute()
    rows = res.get('values', [])
    
    if not rows:
        print("No data found.")
        return

    header = rows[0]
    data_rows = rows[1:]

    # 중복 제거 (날짜 + 캠페인ID 기준)
    seen = {}
    for r in data_rows:
        if not r or len(r) < 2:
            continue
        date_str = str(r[0]).strip()
        cid = str(r[1]).strip()
        key = f"{date_str}_{cid}"
        seen[key] = r

    # 날짜 오름차순 정렬
    unique_rows = list(seen.values())
    unique_rows.sort(key=lambda x: str(x[0]))

    print(f"Original rows: {len(data_rows)} -> Deduplicated rows: {len(unique_rows)}")

    # 시트 전체 내용 비우기 후 정돈된 데이터 쓰기
    svc.spreadsheets().values().clear(
        spreadsheetId=SHEET_ID,
        range=f"'{sheet_name}'!A1:Z1000"
    ).execute()

    new_values = [header] + unique_rows
    svc.spreadsheets().values().update(
        spreadsheetId=SHEET_ID,
        range=f"'{sheet_name}'!A1",
        valueInputOption="USER_ENTERED",
        body={"values": new_values}
    ).execute()

    print("SUCCESS: Google sheet cleaned and sorted by date ascending.")

if __name__ == "__main__":
    clean_and_sort_google_sheet()
