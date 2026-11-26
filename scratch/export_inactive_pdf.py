# -*- coding: utf-8 -*-
"""
광고 대행업체 전달용 HTML 리포트 생성기 (줄바꿈 방지 적용)
"""
import sys, io
if sys.stdout.encoding and sys.stdout.encoding.lower() != 'utf-8':
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')

import pandas as pd
from datetime import datetime

EXCEL_PATH = "analysis/powerlink_refine_result.xlsx"
OUTPUT_HTML = "analysis/비활성_상품코드_보고서.html"
SHEET_NAME = "Z_보류_비활성_상품코드"

xls = pd.ExcelFile(EXCEL_PATH)
df_raw = pd.read_excel(xls, SHEET_NAME)

COL_MAP = {
    "키워드":                    "상품코드 키워드",
    "광고그룹":                  "광고그룹",
    "구분":                      "구분",
    "네이버 월간검색수(합계)":    "월간검색수",
    "총비용":                    "총비용(원)",
    "단가표존재":                 "단가표",
    "사방넷상태":                 "사방넷상태",
    "추천의견":                  "조치 검토안",
    "상세이유":                  "검토 사유",
    "공홈판정결과":               "공식 홈페이지 검색결과",
}

existing_cols = {k: v for k, v in COL_MAP.items() if k in df_raw.columns}
df = df_raw[list(existing_cols.keys())].copy()
df.rename(columns=existing_cols, inplace=True)
df.fillna("-", inplace=True)

if "조치 검토안" in df.columns:
    df["조치 검토안"] = "삭제 대상"
if "공식 홈페이지 검색결과" in df.columns:
    df["공식 홈페이지 검색결과"] = "미검색 (0건)"
if "검토 사유" in df.columns:
    df["검토 사유"] = "상품 미검색"

for num_col in ["월간검색수", "총비용(원)"]:
    if num_col in df.columns:
        df[num_col] = pd.to_numeric(df[num_col], errors='coerce').fillna(0).astype(int)

if "총비용(원)" in df.columns:
    df["총비용(원)"] = df["총비용(원)"].apply(lambda x: f"{x:,}")

total = len(df)
now_str = datetime.now().strftime("%Y년 %m월 %d일")

rows_html = ""
for i, (_, row) in enumerate(df.iterrows()):
    bg = 'row-even' if i % 2 == 0 else 'row-odd'
    cells = "".join(f"<td>{v}</td>" for v in row)
    rows_html += f'<tr class="{bg}">{cells}</tr>\n'

headers_html = "".join(f"<th>{c}</th>" for c in df.columns)

html = f"""<!DOCTYPE html>
<html lang="ko">
<head>
<meta charset="UTF-8">
<title>네이버 파워링크 상품코드 키워드 삭제 검토 예정</title>
<style>
  @import url('https://fonts.googleapis.com/css2?family=Noto+Sans+KR:wght@400;600;700&display=swap');
  *, *::before, *::after {{ box-sizing: border-box; margin: 0; padding: 0; }}

  body {{
    font-family: 'Noto Sans KR', 'Malgun Gothic', sans-serif;
    font-size: 9pt;
    color: #1F2937;
    background: #F3F4F6;
    padding: 20px;
  }}

  .page {{
    background: #FFFFFF;
    max-width: 1180px;
    margin: 0 auto;
    padding: 30px;
    box-shadow: 0 4px 6px -1px rgba(0, 0, 0, 0.1);
  }}

  .header {{
    border-bottom: 2px solid #1E3A8A;
    padding-bottom: 15px;
    margin-bottom: 20px;
  }}

  .header h1 {{
    font-size: 16pt;
    font-weight: 700;
    color: #1E3A8A;
    margin-bottom: 10px;
  }}

  .meta-grid {{
    font-size: 9.5pt;
    color: #4B5563;
    line-height: 1.6;
  }}

  .memo-box {{
    background-color: #F8FAFC;
    border-left: 4px solid #1E3A8A;
    padding: 12px 15px;
    margin-bottom: 20px;
    font-size: 9.5pt;
    line-height: 1.6;
  }}

  table {{
    width: 100%;
    border-collapse: collapse;
    font-size: 8pt;
    table-layout: auto;
  }}

  th {{
    background-color: #1E3A8A;
    color: #FFFFFF;
    font-weight: 600;
    padding: 6px 4px;
    text-align: center;
    border: 1px solid #1E3A8A;
    white-space: nowrap; /* 헤더 줄바꿈 방지 */
  }}

  td {{
    padding: 5px 4px;
    border: 1px solid #E5E7EB;
    text-align: center;
    white-space: nowrap; /* 셀 내용 불필요한 줄바꿈 완벽 차단 */
  }}

  .row-odd {{ background-color: #FFFFFF; }}
  .row-even {{ background-color: #F9FAFB; }}

  @media print {{
    body {{ background: none; padding: 0; }}
    .page {{ box-shadow: none; padding: 0; max-width: 100%; }}
    thead {{ display: table-header-group; }}
    tr {{ page-break-inside: avoid; }}
  }}
</style>
</head>
<body>
<div class="page">
  <div class="header">
    <h1>네이버 파워링크 상품코드 키워드 삭제 검토 예정</h1>
    <div class="meta-grid">
      • 수신: 광고 대행업체 담당자<br>
      • 발신: 퍼시스스토어 파워링크 담당자<br>
      • 일자: {now_str}<br>
      • 검색 기준: 2026년 1월 1일 ~ 2026년 9월 23일 현재
    </div>
  </div>

  <div class="memo-box">
    1. 네이버 파워링크 광고 효율화 및 비효율 키워드 정리를 위해 퍼시스 공식 홈페이지(fursys-store.com) 내 상품 검색 여부를 점검하였습니다.<br>
    2. 점검 결과, 공식 홈페이지에서 상품이 검색되지 않는 총 <b>{total}개</b> 상품코드 키워드에 대해 광고 삭제 조치를 진행할 예정입니다.<br>
    3. 본 목록을 확인하시어 삭제 조치에 이견이 있으시거나 유지 필요한 대상이 있는 경우 회신 부탁드립니다.
  </div>

  <table>
    <thead>
      <tr>{headers_html}</tr>
    </thead>
    <tbody>
      {rows_html}
    </tbody>
  </table>
</div>
</body>
</html>
"""

with open(OUTPUT_HTML, "w", encoding="utf-8") as f:
    f.write(html)

print(f"HTML report table formatting updated: {OUTPUT_HTML}")
