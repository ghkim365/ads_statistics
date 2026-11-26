# -*- coding: utf-8 -*-
"""
naver_shopping_collector.py
===========================
네이버 쇼핑검색광고 기간 성과 → 구글 시트(ads_naver_mas_data) 자동 적재

네이버 광고 관리 화면에서 '광고그룹 목록'과 '소재(상품) 목록'을 기간별로 다운로드해
붙여넣던 수작업을 대신합니다. 지정한 기간의 데이터를 고정 이름의 탭 2개에 씁니다.

  naver_shop_summary  : 광고그룹별 요약 (A~J열: 광고그룹 ID ~ 총비용) + L1:M1 조회기간
  naver_shop_category : 소재(상품)별 성과 (A~T열: 소재 ~ 광고그룹, 구매완료 전환 포함) + V1:W1 조회기간

사용법
  python naver_shopping_collector.py 2026-10-27 2026-11-25 --dry-run     (시트에 쓰지 않고 확인만)
  python naver_shopping_collector.py 2026-11-01 2026-11-30 --overwrite   (기존 탭 내용을 지우고 새 기간으로 교체)
  python naver_shopping_collector.py 2026-11-01 2026-11-30 --campaign 퍼시스_쇼핑_신규

탭에 이미 내용이 있으면 --overwrite 없이는 덮어쓰지 않고 중단합니다.
"""

import argparse
import datetime
import json
import sys
import time

import requests
from google.oauth2 import service_account
from googleapiclient.discovery import build

from naver_keyword_collector import CONFIG_PATH, CRED_PATH, NAVER_BASE, make_headers, naver_get

SHEET_ID = "1_VktJZiaeF23MHR2erFPNeNS0A2CGTQxjMmsZngjQ0o"  # ads_naver_mas_data
SUMM_TAB = "naver_shop_summary"
CATE_TAB = "naver_shop_category"
DEFAULT_CAMPAIGN = "퍼시스_쇼핑_신규"
BATCH_SIZE = 100

SUMM_HEADER = ["광고그룹 ID", "광고그룹 이름", "상태", "기본 입찰가", "채널 정보",
               "노출수", "클릭수", "클릭률(%)", "평균 CPC", "총비용"]
CATE_HEADER = ["소재", "상태", "소재 ID", "입찰가 유형", "입찰가", "품질지수", "노출수", "클릭수", "클릭률(%)",
               "평균 CPC", "총비용", "총 전환수", "총 전환율(%)", "총 전환매출액", "총 광고수익률(%)", "총 전환당비용",
               "구매완료 전환수", "구매완료 전환매출액", "구매완료 광고수익률(%)", "광고그룹"]

STATUS_TEXT = {
    "ELIGIBLE": "운영 가능",
    "AD_PAUSED": "중지: 소재 OFF",
    "AD_ABNORMAL_INTERLOCK": "중지: 소재 연동 상태 비정상",
    "GROUP_PAUSED": "중지: 그룹 OFF",
    "CAMPAIGN_PAUSED": "중지: 캠페인 OFF",
}
STAT_FIELDS = ["impCnt", "clkCnt", "salesAmt", "ccnt", "convAmt", "purchaseCcnt", "purchaseConvAmt"]


def won(n):
    return f"{int(round(n)):,}원"


def pct(a, b):
    """a/b*100 (b가 0이면 0), 소수 둘째 자리"""
    if not b:
        return 0
    v = round(a / b * 100, 2)
    return int(v) if float(v).is_integer() else v


def status_text(obj):
    reason = obj.get("statusReason", "")
    return STATUS_TEXT.get(reason, f"중지: {reason}" if obj.get("status") != "ELIGIBLE" else "운영 가능")


def fetch_stats(config, ids, since, until):
    """여러 ID의 기간 합계 성과 조회 → {id: {field: value}}"""
    out = {}
    for i in range(0, len(ids), BATCH_SIZE):
        params = [("ids", x) for x in ids[i:i + BATCH_SIZE]]
        params += [("fields", json.dumps(STAT_FIELDS)),
                   ("timeRange", json.dumps({"since": since, "until": until}))]
        resp = requests.get(NAVER_BASE + "/stats", headers=make_headers(config, "GET", "/stats"),
                            params=params, timeout=30)
        resp.raise_for_status()
        for item in resp.json().get("data", []):
            out[item["id"]] = item
        time.sleep(0.3)  # Rate limit 준수
    return out


def build_rows(config, campaign_name, since, until):
    camps = [c for c in naver_get(config, "/ncc/campaigns") if c.get("name") == campaign_name]
    if not camps:
        sys.exit(f"캠페인을 찾을 수 없습니다: {campaign_name}")
    groups = naver_get(config, "/ncc/adgroups", params={"nccCampaignId": camps[0]["nccCampaignId"]})
    groups.sort(key=lambda g: g["name"])  # 네이버 관리 화면과 같은 이름순
    channels = {c["nccBusinessChannelId"]: c for c in naver_get(config, "/ncc/channels")}
    group_stats = fetch_stats(config, [g["nccAdgroupId"] for g in groups], since, until)

    summ_rows, cate_rows = [], []
    for g in groups:
        gid = g["nccAdgroupId"]
        s = group_stats.get(gid, {})
        g_imp, g_clk, g_cost = s.get("impCnt", 0), s.get("clkCnt", 0), s.get("salesAmt", 0)
        ch = channels.get(g.get("pcChannelId"), {})
        summ_rows.append([gid, g["name"], status_text(g), won(g.get("bidAmt", 0)),
                          f"{ch.get('name', '')} ({ch.get('channelKey', '')})",
                          g_imp, g_clk, pct(g_clk, g_imp), won(g_cost / g_clk) if g_clk else "0원", won(g_cost)])

        ads = naver_get(config, "/ncc/ads", params={"nccAdgroupId": gid})
        ad_stats = fetch_stats(config, [a["nccAdId"] for a in ads], since, until) if ads else {}
        for a in ads:
            rd, s = a.get("referenceData", {}), ad_stats.get(a["nccAdId"], {})
            imp, clk, cost = s.get("impCnt", 0), s.get("clkCnt", 0), s.get("salesAmt", 0)
            cc, ca = s.get("ccnt", 0), s.get("convAmt", 0)
            pc, pa = s.get("purchaseCcnt", 0), s.get("purchaseConvAmt", 0)
            category = " > ".join(rd[f"category{i}Name"] for i in range(1, 5) if rd.get(f"category{i}Name"))
            ad_name = ",".join(str(x) for x in [rd.get("productTitle", ""), rd.get("lowPrice", ""), category,
                                                rd.get("mallProductUrl", ""), rd.get("id", ""),
                                                rd.get("mallProductId", "")])
            attr = a.get("adAttr", {})
            bid = g.get("bidAmt") if attr.get("useGroupBidAmt") else attr.get("bidAmt")
            cate_rows.append([ad_name, status_text(a), a["nccAdId"], "소재", bid,
                              a.get("nccQi", {}).get("qiGrade", ""),
                              imp, clk, pct(clk, imp), won(cost / clk) if clk else "0원", won(cost),
                              cc, pct(cc, clk), won(ca), pct(ca, cost), won(cost / cc) if cc else "0원",
                              pc, won(pa), pct(pa, cost), f"광고그룹 : {g['name']}"])
        print(f"  {g['name'][:30]:30s} 소재 {len(ads):>3}개  노출 {g_imp:>6}  클릭 {g_clk:>4}  비용 {g_cost:>9,}")
    return summ_rows, cate_rows


def col_letter(n):
    """1 → A, 22 → V"""
    s = ""
    while n:
        n, r = divmod(n - 1, 26)
        s = chr(65 + r) + s
    return s


def check_tab(sheets, title, overwrite):
    """쓰기 전 점검: 내용이 있는데 --overwrite가 없으면 중단"""
    meta = sheets.get(spreadsheetId=SHEET_ID, fields="sheets.properties.title").execute()
    if title not in [s["properties"]["title"] for s in meta["sheets"]]:
        return False
    existing = sheets.values().get(spreadsheetId=SHEET_ID, range=f"'{title}'!A1:A2").execute().get("values")
    if existing and not overwrite:
        sys.exit(f"중단: '{title}' 탭에 이미 내용이 있습니다. 새 기간으로 바꾸려면 --overwrite 를 붙여 실행하세요.")
    return True


def write_tab(sheets, title, header, rows, period, exists):
    """표는 A1부터, 조회기간은 표 오른쪽 한 칸 띄운 1행(예: 10열 표 → L1:M1)에 기록"""
    width = len(header)
    if exists:
        sheets.values().clear(spreadsheetId=SHEET_ID, range=f"'{title}'").execute()
    else:
        sheets.batchUpdate(spreadsheetId=SHEET_ID, body={"requests": [{"addSheet": {"properties": {
            "title": title, "gridProperties": {"rowCount": len(rows) + 10, "columnCount": width + 3,
                                               "frozenRowCount": 1}}}}]}).execute()
    sheets.values().update(spreadsheetId=SHEET_ID, range=f"'{title}'!A1", valueInputOption="USER_ENTERED",
                           body={"values": [header] + rows}).execute()
    p0, p1 = col_letter(width + 2), col_letter(width + 3)
    sheets.values().update(spreadsheetId=SHEET_ID, range=f"'{title}'!{p0}1:{p1}1", valueInputOption="RAW",
                           body={"values": [["조회기간", period]]}).execute()
    print(f"  [시트] '{title}' {len(rows)}행 기록 완료 (조회기간 {p0}1:{p1}1)")


def main():
    p = argparse.ArgumentParser(description="네이버 쇼핑검색광고 기간 성과 → ads_naver_mas_data 시트")
    p.add_argument("since", help="시작일 YYYY-MM-DD")
    p.add_argument("until", help="종료일 YYYY-MM-DD")
    p.add_argument("--campaign", default=DEFAULT_CAMPAIGN, help=f"캠페인 이름 (기본: {DEFAULT_CAMPAIGN})")
    p.add_argument("--dry-run", action="store_true", help="시트에 쓰지 않고 수집 결과만 출력")
    p.add_argument("--overwrite", action="store_true", help="기존 탭 내용을 지우고 새 기간으로 교체")
    args = p.parse_args()
    d0, d1 = datetime.date.fromisoformat(args.since), datetime.date.fromisoformat(args.until)
    period = f"{d0.isoformat()} ~ {d1.isoformat()}"

    print("=" * 60)
    print(f"  네이버 쇼핑검색광고 수집: {args.campaign} / {args.since} ~ {args.until}")
    print("=" * 60)
    creds = service_account.Credentials.from_service_account_file(
        CRED_PATH, scopes=["https://www.googleapis.com/auth/spreadsheets"])
    sheets = build("sheets", "v4", credentials=creds).spreadsheets()
    if not args.dry_run:  # 수집(1~2분) 전에 덮어쓰기 여부부터 확인
        summ_exists = check_tab(sheets, SUMM_TAB, args.overwrite)
        cate_exists = check_tab(sheets, CATE_TAB, args.overwrite)

    with open(CONFIG_PATH, encoding="utf-8") as f:
        config = json.load(f)
    summ_rows, cate_rows = build_rows(config, args.campaign, args.since, args.until)
    print(f"\n  광고그룹 {len(summ_rows)}개, 소재 {len(cate_rows)}개")

    if args.dry_run:
        print("  (--dry-run: 시트에 기록하지 않았습니다)")
        return
    write_tab(sheets, SUMM_TAB, SUMM_HEADER, summ_rows, period, summ_exists)
    write_tab(sheets, CATE_TAB, CATE_HEADER, cate_rows, period, cate_exists)
    print(f"\n  https://docs.google.com/spreadsheets/d/{SHEET_ID}")


if __name__ == "__main__":
    main()
