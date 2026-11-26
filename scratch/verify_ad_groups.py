# -*- coding: utf-8 -*-
import pandas as pd

excel_path = "analysis/powerlink_refine_result.xlsx"
xls = pd.ExcelFile(excel_path)
df_code = pd.read_excel(xls, "Z_보류_비활성_상품코드")

print("=== Z_보류_비활성_상품코드 (1,038개) 광고그룹별 분포 상세 분석 ===")
if "광고그룹" in df_code.columns:
    group_counts = df_code["광고그룹"].value_counts()
    print(f"총 광고그룹 수: {len(group_counts)}개\n")
    print(group_counts.to_string())

    off_target_groups = ["A_코드_1_x", "A_코드_2_x", "F_코드_X"]
    off_matched = df_code[df_code["광고그룹"].isin(off_target_groups)]
    print(f"\n[사용자 확인] 이미 OFF 처리된 3개 주요 코드 광고그룹({', '.join(off_target_groups)}) 포함 키워드 수: {len(off_matched)}개")
