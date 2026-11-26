# -*- coding: utf-8 -*-
"""
soldout_keyword_check.py
========================
품절·단종 상품의 모델명이 파워링크 키워드에 들어 있는지 찾아 '걸러낼 키워드 후보'를 만든다. (조회만, 변경 없음)

입력: analysis/product_page_audit_YYYYMMDD.csv (product_page_audit.py 결과, 가장 최근 파일)
      네이버 검색광고 API의 파워링크 키워드 목록 (naver_keyword_collector.py 와 같은 활성 캠페인)
      구글 시트 ads_statistics › naver_keyword_raw_data (키워드별 최근 성과, 있으면 붙임)
출력: analysis/soldout_keyword_candidates_YYYYMMDD.csv

모델명: 상품명 속 'CH2811', 'FKP0302HE', 'ZRL026N' 같은 영문+숫자 코드. 키워드에 그 코드가 들어 있으면 후보로 본다.
"""

import csv
import datetime
import glob
import json
import os
import re
import sys
import time
from collections import defaultdict

from naver_keyword_collector import CONFIG_PATH, naver_get

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
TARGET = {"품절", "단종/삭제"}
ACTIVE_CAMPAIGNS = {"퍼시스_PC", "퍼시스_Mobile", "솔루션_PC", "오피언"}  # 파워링크(쇼핑 캠페인 제외)
MODEL_RE = re.compile(r"\b([A-Z]{1,4}\d{2,5}[A-Z]{0,4})\b")


def models_of(title):
    return {m for m in MODEL_RE.findall(title.upper()) if len(m) >= 5}


def main():
    sys.stdout.reconfigure(encoding="utf-8", line_buffering=True)
    files = sorted(glob.glob(os.path.join(BASE_DIR, "analysis", "product_page_audit_*.csv")))
    if not files:
        sys.exit("product_page_audit.py 를 먼저 실행해 주세요.")
    with open(files[-1], encoding="utf-8-sig") as f:
        audit = [r for r in csv.DictReader(f) if r["판정"] in TARGET]
    model_products = defaultdict(set)
    for r in audit:
        for m in models_of(r["상품명"]):
            model_products[m].add(f'{r["판정"]}: {r["상품명"]} (no.{r["product_no"]})')
    print(f"점검 파일: {os.path.basename(files[-1])} · 품절/단종 소재 {len(audit)}개 · 모델명 {len(model_products)}개")

    with open(CONFIG_PATH, encoding="utf-8") as f:
        config = json.load(f)
    keywords = []
    for camp in naver_get(config, "/ncc/campaigns"):
        if camp.get("name") not in ACTIVE_CAMPAIGNS:
            continue
        for grp in naver_get(config, "/ncc/adgroups", params={"nccCampaignId": camp["nccCampaignId"]}):
            try:
                for kw in naver_get(config, "/ncc/keywords", params={"nccAdgroupId": grp["nccAdgroupId"]}):
                    keywords.append({"캠페인": camp["name"], "광고그룹": grp["name"], "키워드": kw.get("keyword", ""),
                                     "키워드ID": kw.get("nccKeywordId", ""), "상태": kw.get("status", ""),
                                     "입찰가": kw.get("bidAmt", "")})
            except Exception as e:
                print(f"  [키워드 조회 오류] {grp['name']}: {e}")
            time.sleep(0.2)
    print(f"파워링크 키워드 {len(keywords)}개 조회")

    rows = []
    for kw in keywords:
        text = re.sub(r"\s+", "", kw["키워드"].upper())
        hit = [m for m in model_products if m in text]
        if hit:
            rows.append(dict(kw, 일치모델=", ".join(hit), 관련상품=" / ".join(sorted(set().union(*(model_products[m] for m in hit))))))
    out = os.path.join(BASE_DIR, "analysis", f"soldout_keyword_candidates_{datetime.date.today():%Y%m%d}.csv")
    cols = ["캠페인", "광고그룹", "키워드", "상태", "입찰가", "일치모델", "관련상품", "키워드ID"]
    with open(out, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=cols)
        w.writeheader()
        w.writerows(sorted(rows, key=lambda r: (r["일치모델"], r["캠페인"])))
    print(f"걸러낼 키워드 후보 {len(rows)}개 (모델 {len({m for r in rows for m in r['일치모델'].split(', ')})}개) → {out}")


if __name__ == "__main__":
    main()
