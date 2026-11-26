# -*- coding: utf-8 -*-
"""
naver_ad_onoff.py
=================
네이버 쇼핑검색광고 소재(nad-...)·파워링크 키워드(nkw-...)를 일시중지(OFF)하거나 다시 켬(ON). 삭제하지 않는다.

사용법
  python naver_ad_onoff.py off nad-a001-02-000000000001 nad-...        (소재 ID 직접 지정)
  python naver_ad_onoff.py off --products 4965,4971 --audit analysis/product_page_audit_20261126.csv
  python naver_ad_onoff.py off --keywords-csv analysis/soldout_keyword_candidates_20261126.csv
  python naver_ad_onoff.py on  --log logs/ad_onoff_20261126_1530.csv   (그 기록에서 끈 소재를 다시 켬)
  --dry-run 을 붙이면 대상만 보여 주고 바꾸지 않는다.

변경 전·후 상태를 logs/ad_onoff_YYYYMMDD_HHMM.csv 에 남긴다.
"""

import argparse
import csv
import datetime
import json
import os
import sys
import time

import requests

from naver_keyword_collector import CONFIG_PATH, NAVER_BASE, make_headers

BASE_DIR = os.path.dirname(os.path.abspath(__file__))


def _kind(obj_id):
    """nad-… 소재 / nkw-… 키워드"""
    return ("keywords", "nccKeywordId") if obj_id.startswith("nkw-") else ("ads", "nccAdId")


def get_ad(cfg, obj_id):
    uri = f"/ncc/{_kind(obj_id)[0]}/{obj_id}"
    r = requests.get(NAVER_BASE + uri, headers=make_headers(cfg, "GET", uri), timeout=30)
    r.raise_for_status()
    return r.json()


def set_lock(cfg, obj_id, lock):
    path, key = _kind(obj_id)
    uri = f"/ncc/{path}/{obj_id}"
    body = {key: obj_id, "userLock": lock}
    if path == "keywords":  # 키워드는 소속 광고그룹 ID도 함께 보내야 한다
        body["nccAdgroupId"] = get_ad(cfg, obj_id)["nccAdgroupId"]
    r = requests.put(NAVER_BASE + uri, params={"fields": "userLock"}, headers=make_headers(cfg, "PUT", uri),
                     data=json.dumps(body), timeout=30)
    if not r.ok:
        raise RuntimeError(f"{r.status_code} {r.text[:200]}")
    return r.json()


def targets_from_audit(path, products):
    with open(path, encoding="utf-8-sig") as f:
        return [(r["소재ID"], r["상품명"], r["광고그룹"]) for r in csv.DictReader(f)
                if r["product_no"] in products and r["소재상태"] == "운영 가능"]


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    p = argparse.ArgumentParser()
    p.add_argument("action", choices=["off", "on"])
    p.add_argument("ids", nargs="*")
    p.add_argument("--products", help="상품번호 목록 (쉼표 구분), --audit 와 함께")
    p.add_argument("--audit", help="product_page_audit CSV")
    p.add_argument("--log", help="되돌릴 기록 CSV (on 할 때)")
    p.add_argument("--keywords-csv", help="soldout_keyword_candidates CSV: 판정이 '제외 권장'인 키워드를 대상으로")
    p.add_argument("--dry-run", action="store_true")
    a = p.parse_args()

    if a.log:
        with open(a.log, encoding="utf-8-sig") as f:
            targets = [(r["소재ID"], r["상품명"], r["광고그룹"]) for r in csv.DictReader(f) if r["결과"] == "성공"]
    elif a.keywords_csv:
        with open(a.keywords_csv, encoding="utf-8-sig") as f:
            targets = [(r["키워드ID"], f"{r['키워드']} ({r['일치모델']})", f"{r['캠페인']}/{r['광고그룹']}")
                       for r in csv.DictReader(f) if r["판정"] == "제외 권장"]
    elif a.products:
        targets = targets_from_audit(a.audit, set(a.products.split(",")))
    else:
        targets = [(i, "", "") for i in a.ids]
    if not targets:
        sys.exit("대상 소재가 없습니다.")

    lock = a.action == "off"
    print(f"{'일시중지(OFF)' if lock else '다시 켜기(ON)'} 대상 {len(targets)}개")
    for ad_id, name, grp in targets:
        print(f"  {ad_id}  {grp[:18]:18s}  {name[:45]}")
    if a.dry_run:
        print("(--dry-run: 바꾸지 않았습니다)")
        return

    with open(CONFIG_PATH, encoding="utf-8") as f:
        cfg = json.load(f)
    rows = []
    for ad_id, name, grp in targets:
        row = {"소재ID": ad_id, "상품명": name, "광고그룹": grp}
        try:
            before = get_ad(cfg, ad_id)
            row.update(변경전_userLock=before.get("userLock"), 변경전_상태=before.get("status"))
            set_lock(cfg, ad_id, lock)
            time.sleep(0.3)
            after = get_ad(cfg, ad_id)
            row.update(변경후_userLock=after.get("userLock"), 변경후_상태=after.get("status"),
                       결과="성공" if after.get("userLock") == lock else "확인 필요")
        except Exception as e:
            row.update(결과="실패", 오류=str(e)[:200])
        rows.append(row)
        print(f"  {row['결과']}: {ad_id} {row.get('변경전_상태', '')} → {row.get('변경후_상태', '')} {row.get('오류', '')}")
        time.sleep(0.3)

    os.makedirs(os.path.join(BASE_DIR, "logs"), exist_ok=True)
    out = os.path.join(BASE_DIR, "logs", f"ad_onoff_{datetime.datetime.now():%Y%m%d_%H%M}_{a.action}.csv")
    cols = ["결과", "소재ID", "상품명", "광고그룹", "변경전_userLock", "변경전_상태", "변경후_userLock", "변경후_상태", "오류"]
    with open(out, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=cols, extrasaction="ignore")
        w.writeheader()
        w.writerows(rows)
    ok = sum(1 for r in rows if r["결과"] == "성공")
    print(f"\n완료: 성공 {ok} / 전체 {len(rows)} · 기록 {out}")
    if lock and ok:
        print(f"되돌리기: python naver_ad_onoff.py on --log \"{out}\"")


if __name__ == "__main__":
    main()
