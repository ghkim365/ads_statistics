# -*- coding: utf-8 -*-
"""
product_page_audit.py
=====================
네이버 쇼핑광고에 걸린 상품의 쇼핑몰 페이지 상태 점검 (품절·단종·옵션 판매중지·견적 버튼)

입력: 구글 시트 ads_naver_mas_data › naver_shop_category (소재별 성과, naver_shopping_collector.py 가 적재)
출력: analysis/product_page_audit_YYYYMMDD.csv (광고비 큰 순)

판정
  - 단종/삭제 : 상품 페이지가 없거나(404·오류 페이지) 상품 정보가 비어 있음
  - 품절      : 구매 영역의 품절 블록이 보이거나, 옵션이 전부 판매중지(is_selling=F)
  - 옵션 일부 판매중지 : 품절은 아니지만 옵션 중 is_selling=F 인 것이 있음
  - 판매중   : 그 외

사용법
  python product_page_audit.py            (쇼핑몰에 부담을 주지 않게 1초에 1개 정도씩 조회)
"""

import datetime
import os
import re
import sys
import time

import requests
from google.oauth2 import service_account
from googleapiclient.discovery import build

from naver_keyword_collector import CRED_PATH

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
SHEET_ID = "1_VktJZiaeF23MHR2erFPNeNS0A2CGTQxjMmsZngjQ0o"
TAB = "naver_shop_category"
STORE = "https://fursys-store.com"
HEADERS = {"User-Agent": "Mozilla/5.0 (fursys-store product audit)"}
DELAY = 0.7


def num(x):
    try:
        return float(str(x).replace(",", "").replace("원", "").strip())
    except ValueError:
        return 0.0


def load_ads():
    creds = service_account.Credentials.from_service_account_file(
        CRED_PATH, scopes=["https://www.googleapis.com/auth/spreadsheets.readonly"])
    v = build("sheets", "v4", credentials=creds).spreadsheets().values().get(
        spreadsheetId=SHEET_ID, range=f"'{TAB}'!A2:T").execute().get("values", [])
    ads = []
    for r in v:
        r = r + [""] * (20 - len(r))
        p = r[0].rsplit(",", 5)
        if len(p) != 6:
            continue
        title, price, cat, url, nid, mall = p
        ads.append({"product_no": mall.strip(), "상품명": title.strip(), "피드가격": num(price), "카테고리": cat.strip(),
                    "광고그룹": re.sub(r"\s+", " ", r[19].replace("광고그룹 :", "")).strip(), "소재상태": r[1].strip(),
                    "소재ID": r[2].strip(), "클릭수": num(r[7]), "광고비": num(r[10]), "구매완료수": num(r[16])})
    return ads


def check_page(product_no):
    url = f"{STORE}/product/detail.html?product_no={product_no}"
    try:
        resp = requests.get(url, headers=HEADERS, timeout=20, allow_redirects=True)
    except requests.RequestException as e:
        return {"판정": "조회 실패", "비고": str(e)[:80]}
    t = resp.text
    if resp.status_code == 404 or f"iProductNo = {product_no};" not in t:
        return {"판정": "단종/삭제", "비고": f"HTTP {resp.status_code}, 상품 정보 없음"}
    # 품절: 상품 구매 영역의 품절 블록(ul.sold-out)이 숨김(displaynone)이 아니거나, 옵션이 전부 판매중지
    # (aSoldoutDisplay 는 품절일 때 보여 줄 문구일 뿐이라 판정에 쓰지 않는다)
    soldout_blocks = re.findall(r'<ul class="(sold-out[^"]*)"', t)
    opts_off = len(re.findall(r'\\"is_selling\\":\\"F\\"', t))
    opts_all = len(re.findall(r'\\"is_selling\\":\\"[TF]\\"', t))
    soldout = any("displaynone" not in c for c in soldout_blocks) or (opts_all > 0 and opts_off == opts_all)
    pm = re.search(r"var product_price = '?([\d.]+)", t)
    has_quote = ("/1002/" in t) or ("board_no=1002" in t)
    has_bulk = "/board/inquiry/write.html" in t
    has_solution = "fursys-solution.com" in t
    judgement = "품절" if soldout else ("옵션 일부 판매중지" if opts_off else "판매중")
    return {"판정": judgement, "판매중지 옵션": f"{opts_off}/{opts_all}" if opts_all else "",
            "페이지가격": num(pm.group(1)) if pm else "", "견적게시판 링크": "O" if has_quote else "",
            "대량구매문의 링크": "O" if has_bulk else "", "견적사이트 링크": "O" if has_solution else "", "비고": ""}


def main():
    sys.stdout.reconfigure(encoding="utf-8", line_buffering=True)
    ads = load_ads()
    products = sorted({a["product_no"] for a in ads if a["product_no"]}, key=int)
    print(f"광고 소재 {len(ads)}개, 상품 {len(products)}개 점검 시작 ({datetime.datetime.now():%H:%M})")
    result = {}
    for i, pno in enumerate(products, 1):
        result[pno] = check_page(pno)
        if i % 50 == 0 or i == len(products):
            c = {}
            for r in result.values():
                c[r["판정"]] = c.get(r["판정"], 0) + 1
            print(f"  {i}/{len(products)}  {c}  ({datetime.datetime.now():%H:%M:%S})")
        time.sleep(DELAY)

    import csv
    out = os.path.join(BASE_DIR, "analysis", f"product_page_audit_{datetime.date.today():%Y%m%d}.csv")
    cols = ["판정", "상품명", "product_no", "광고그룹", "소재상태", "클릭수", "광고비", "구매완료수", "피드가격", "페이지가격",
            "판매중지 옵션", "견적게시판 링크", "대량구매문의 링크", "견적사이트 링크", "카테고리", "소재ID", "상품URL", "비고"]
    rows = []
    for a in ads:
        r = dict(a, **result.get(a["product_no"], {"판정": "상품번호 없음"}))
        r["상품URL"] = f"{STORE}/product/detail.html?product_no={a['product_no']}"
        rows.append(r)
    order = {"단종/삭제": 0, "품절": 1, "옵션 일부 판매중지": 2, "조회 실패": 3, "판매중": 4}
    rows.sort(key=lambda r: (order.get(r["판정"], 5), -r["광고비"]))
    with open(out, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=cols, extrasaction="ignore")
        w.writeheader()
        w.writerows(rows)
    print(f"\n저장: {out}")
    for k in order:
        z = [r for r in rows if r["판정"] == k]
        if z:
            live = [r for r in z if r["소재상태"] == "운영 가능"]
            print(f"  {k:12s} 소재 {len(z):>4}개 (광고 운영 중 {len(live):>4}개) 광고비 {sum(r['광고비'] for r in z):>9,.0f}원 "
                  f"/ 운영 중 소재 광고비 {sum(r['광고비'] for r in live):>9,.0f}원")


if __name__ == "__main__":
    main()
