# -*- coding: utf-8 -*-
"""
naver_move_keywords.py
======================
파워링크 키워드를 같은 캠페인의 보관용 광고그룹(기본 Z_단종_검토)으로 옮긴다.
네이버 API에는 '이동'이 없으므로: 보관 그룹에 같은 키워드·입찰가로 꺼진 상태(userLock)로 등록 → 원래 키워드 삭제.
보관 그룹이 없으면 Z_보류_비활성_상품코드 와 같은 설정으로 꺼진 상태로 만든다.

사용법
  python naver_move_keywords.py nkw-... nkw-...              (키워드 ID 지정)
  python naver_move_keywords.py --group Z_단종_검토 --dry-run nkw-...
기록: logs/keyword_move_YYYYMMDD_HHMM.csv
"""

import argparse
import csv
import datetime
import json
import os
import sys
import time

import requests

from naver_keyword_collector import CONFIG_PATH, NAVER_BASE, make_headers, naver_get

BASE_DIR = os.path.dirname(os.path.abspath(__file__))


def call(cfg, method, uri, params=None, body=None):
    r = requests.request(method, NAVER_BASE + uri, params=params, headers=make_headers(cfg, method, uri),
                         data=json.dumps(body) if body is not None else None, timeout=30)
    if not r.ok:
        raise RuntimeError(f"{method} {uri} → {r.status_code} {r.text[:200]}")
    return r.json() if r.text else None


def ensure_group(cfg, campaign_id, name, dry):
    groups = naver_get(cfg, "/ncc/adgroups", params={"nccCampaignId": campaign_id})
    for g in groups:
        if g["name"] == name:
            return g["nccAdgroupId"], False
    if dry:
        return f"(새로 만들 그룹: {name})", True
    base = next((g for g in groups if g["name"].startswith("Z_보류")), groups[0])
    body = {"nccCampaignId": campaign_id, "name": name, "adgroupType": base.get("adgroupType", "WEB_SITE"),
            "pcChannelId": base["pcChannelId"],
            "mobileChannelId": base["mobileChannelId"], "bidAmt": 70, "useDailyBudget": True, "dailyBudget": 50}
    g = call(cfg, "POST", "/ncc/adgroups", body=body)
    gid = g["nccAdgroupId"]
    call(cfg, "PUT", f"/ncc/adgroups/{gid}", params={"fields": "userLock"},
         body={"nccAdgroupId": gid, "nccCampaignId": campaign_id, "userLock": True})
    return gid, True


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    p = argparse.ArgumentParser()
    p.add_argument("ids", nargs="+")
    p.add_argument("--group", default="Z_단종_검토")
    p.add_argument("--dry-run", action="store_true")
    a = p.parse_args()
    with open(CONFIG_PATH, encoding="utf-8") as f:
        cfg = json.load(f)

    camps = {c["nccCampaignId"]: c["name"] for c in naver_get(cfg, "/ncc/campaigns")}
    groups_of = {}
    kws = [naver_get(cfg, f"/ncc/keywords/{i}") for i in a.ids]
    target = {}
    for cid in sorted({k["nccCampaignId"] for k in kws}):
        gid, created = ensure_group(cfg, cid, a.group, a.dry_run)
        target[cid] = gid
        print(f"[{camps[cid]}] 보관 그룹 {a.group}: {gid}{' (새로 만듦)' if created and not a.dry_run else ''}")
        if not a.dry_run:
            groups_of[cid] = {g["nccAdgroupId"]: g["name"] for g in naver_get(cfg, "/ncc/adgroups", params={"nccCampaignId": cid})}
    existing = {}
    if not a.dry_run:
        for cid, gid in target.items():
            existing[gid] = {k["keyword"]: k["nccKeywordId"] for k in naver_get(cfg, "/ncc/keywords", params={"nccAdgroupId": gid})}

    rows = []
    for k in kws:
        cid, gid = k["nccCampaignId"], target[k["nccCampaignId"]]
        row = {"캠페인": camps[cid], "원래그룹ID": k["nccAdgroupId"], "키워드": k["keyword"], "원래키워드ID": k["nccKeywordId"],
               "입찰가": k.get("bidAmt"), "그룹입찰가사용": k.get("useGroupBidAmt"), "보관그룹ID": gid}
        if a.dry_run:
            print(f"  이동 예정: {camps[cid]} / {k['keyword']} (입찰가 {k.get('bidAmt')})")
            continue
        try:
            row["원래그룹"] = groups_of[cid].get(k["nccAdgroupId"], "")
            if k["keyword"] in existing[gid]:
                row["보관키워드ID"], row["처리"] = existing[gid][k["keyword"]], "보관 그룹에 이미 있음"
            else:
                new = call(cfg, "POST", "/ncc/keywords", params={"nccAdgroupId": gid},
                           body=[{"nccAdgroupId": gid, "keyword": k["keyword"], "bidAmt": k.get("bidAmt", 70),
                                  "useGroupBidAmt": k.get("useGroupBidAmt", True), "userLock": True}])
                row["보관키워드ID"] = new[0]["nccKeywordId"]
                existing[gid][k["keyword"]] = row["보관키워드ID"]
                row["처리"] = "보관 그룹에 등록"
            time.sleep(0.3)
            call(cfg, "DELETE", f"/ncc/keywords/{k['nccKeywordId']}")
            row["결과"] = "성공"
        except Exception as e:
            row["결과"], row["오류"] = "실패", str(e)[:200]
        rows.append(row)
        print(f"  {row['결과']}: {camps[cid]} / {row['원래그룹']} / {k['keyword']} → {a.group} ({row.get('처리', '')}) {row.get('오류', '')}")
        time.sleep(0.3)
    if a.dry_run:
        print("(--dry-run: 바꾸지 않았습니다)")
        return
    out = os.path.join(BASE_DIR, "logs", f"keyword_move_{datetime.datetime.now():%Y%m%d_%H%M}.csv")
    cols = ["결과", "캠페인", "원래그룹", "원래그룹ID", "키워드", "원래키워드ID", "입찰가", "그룹입찰가사용", "보관그룹ID", "보관키워드ID", "처리", "오류"]
    with open(out, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=cols, extrasaction="ignore")
        w.writeheader()
        w.writerows(rows)
    print(f"\n완료: 성공 {sum(r['결과'] == '성공' for r in rows)} / 전체 {len(rows)} · 기록 {out}")


if __name__ == "__main__":
    main()
