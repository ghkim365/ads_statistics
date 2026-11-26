# -*- coding: utf-8 -*-
import pandas as pd

excel_path = "analysis/powerlink_refine_result.xlsx"
xls = pd.ExcelFile(excel_path)
df_code = pd.read_excel(xls, "Z_보류_비활성_상품코드")

out = []
out.append("=== 1,038개 Z_보류_비활성_상품코드 딥 데이터 정밀 검증 보고서 ===")
out.append(f"총 키워드 수: {len(df_code):,}개")

out.append("\n1. 상세 이유 (상세이유) 분포")
if "상세이유" in df_code.columns:
    out.append(str(df_code["상세이유"].value_counts()))

out.append("\n2. 수집 기간 내 광고 실적 (노출수 / 클릭수 / 광고비)")
df_code["노출수"] = pd.to_numeric(df_code["노출수"], errors='coerce').fillna(0)
df_code["클릭수"] = pd.to_numeric(df_code["클릭수"], errors='coerce').fillna(0)
df_code["네이버 월간검색수(합계)"] = pd.to_numeric(df_code["네이버 월간검색수(합계)"], errors='coerce').fillna(0)

has_impressions = (df_code["노출수"] > 0).sum()
has_clicks = (df_code["클릭수"] > 0).sum()
has_search_vol = (df_code["네이버 월간검색수(합계)"] > 0).sum()

out.append(f"- 수집 기간 내 노출 발생 건수: {has_impressions}건 (전체 0건)")
out.append(f"- 수집 기간 내 클릭 발생 건수: {has_clicks}건 (전체 0건)")
out.append(f"- 네이버 키워드 도구 API 월간 검색수 > 0건: {has_search_vol}건")

out.append("\n3. 네이버 월간 검색수가 존재(>0)하는 14개 키워드 상세 리스트:")
search_vol_gt0 = df_code[df_code["네이버 월간검색수(합계)"] > 0]
for idx, row in search_vol_gt0.iterrows():
    out.append(f"   • 키워드: {row['키워드']} | 광고그룹: {row['광고그룹']} | 월간검색수: {row['네이버 월간검색수(합계)']}회 | 사방넷/단가표: {row['단가표존재']}/{row['사방넷상태']}")

out.append("\n4. 주요 상품코드 그룹 패턴 통계 (Top 15):")
# 키워드 prefix 추출
df_code['prefix'] = df_code['키워드'].astype(str).str.extract(r'^([A-Za-z0-9\-]+)')[0].str.upper()
prefix_counts = df_code['prefix'].value_counts().head(20)
for p, c in prefix_counts.items():
    out.append(f"   • {p}: {c}개")

out.append("\n5. 대표 샘플 30개 항목:")
for idx, row in df_code.head(30).iterrows():
    out.append(f"   [{idx+1:04d}] {row['키워드']} | 그룹: {row['광고그룹']} | 사방넷: {row['사방넷상태']} | 사방넷품목명: {row.get('사방넷품목명', 'N/A')}")

report_text = "\n".join(out)
with open("scratch/code_keywords_audit.txt", "w", encoding="utf-8") as f:
    f.write(report_text)

print("Audit completed successfully. Report saved to scratch/code_keywords_audit.txt")
