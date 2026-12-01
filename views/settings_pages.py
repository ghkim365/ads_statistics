# -*- coding: utf-8 -*-
"""
views/settings_pages.py — 설정·기타 페이지 (시안: renewal/21th~24th)
서비스 플랜 · UTM 매니저 · 제외 IP 관리 · 브랜드앱 분석 · 구글 & 유튜브
"""

import datetime
import ipaddress
import json
import os
import urllib.parse

import pandas as pd
import streamlit as st

import shopping_efficiency_tab as shop
from core import cafe24
from core.data import (BASE_DIR, EXCLUDE_GOOGLE_CONVERSIONS, by_period, campaign_summary, get_sheets_service,
                       summarize)
from ui import charts, nav
from ui.components import card, delta_pill, empty_state, esc, filter_bar, info_banner, kpi_row, page_title

NUM = st.column_config.NumberColumn
IP_FILE = os.path.join(BASE_DIR, "data", "excluded_ips.json")


# ─────────────────────────────────────────────
# 21. 서비스 플랜 — 기능 단계 + 데이터 연결 상태
# ─────────────────────────────────────────────
def _source_rows():
    data = nav.data()

    def last(df):
        d = df["날짜"].dropna() if "날짜" in df else pd.Series(dtype="datetime64[ns]")
        return f"{d.max():%Y-%m-%d}까지" if not d.empty else "데이터 없음"

    rows = [("네이버 검색광고 (naver_raw_data)", "구글 시트", last(data.naver), "정상" if len(data.naver) else "확인 필요"),
            ("네이버 키워드 (naver_keyword_raw_data)", "구글 시트", last(data.keyword), "정상" if len(data.keyword) else "확인 필요"),
            ("구글 Ads (google_raw_data)", "구글 시트", last(data.google),
             ("전환 제외 중 (전환값 확인 필요)" if EXCLUDE_GOOGLE_CONVERSIONS else "정상") if len(data.google) else "확인 필요")]
    service = get_sheets_service()
    try:
        sdf, period = shop.load_shop_ads(service) if service else (pd.DataFrame(), "")
        rows.append(("네이버 쇼핑광고 (naver_shop_category)", "구글 시트", period or "-", "정상" if len(sdf) else "확인 필요"))
    except Exception:
        rows.append(("네이버 쇼핑광고 (naver_shop_category)", "구글 시트", "-", "읽기 실패"))
    _, audit_date = shop.load_page_audit()
    rows.append(("상품 페이지 점검", "analysis/ CSV", audit_date or "-", "정상" if audit_date else "파일 없음"))
    try:
        from views.bid_monitor import _load_log
        log = _load_log()
        lt = log["기록일시"].max() if len(log) else None
        rows.append(("입찰 모니터링 기록 (bid_monitor_log)", "구글 시트", f"{lt:%Y-%m-%d}" if lt is not None and pd.notna(lt) else "-",
                     "오래됨" if lt is not None and pd.notna(lt) and (datetime.datetime.now() - lt).days > 14 else "정상"))
    except Exception:
        rows.append(("입찰 모니터링 기록 (bid_monitor_log)", "구글 시트", "-", "읽기 실패"))
    s = cafe24.token_status()
    snap = cafe24.snapshot()
    rows.append(("카페24 애널리틱스 API", "카페24", "-", "연결됨" if s["ok"] else "토큰 만료" if s["code"] == "invalid_token" else s["code"]))
    rows.append(("카페24 캡처 스냅샷", "data/ JSON", snap.get("captured_at", "-"), "고정값" if snap else "파일 없음"))
    return rows


def plan():
    page_title("서비스 플랜", "AD MONITOR 기능 단계와 데이터 연결 상태")
    stages = [
        ("기본", "조회 · 리포트", "사용 중", "good",
         "대시보드, 매출·채널·상품 분석, 쇼핑 효율, CSV 내려받기"),
        ("자동화", "입찰 · 키워드 제어", "부분", "flat",
         "입찰가 조정안·제외 키워드 목록까지 제공. 네이버 광고에 자동 적용하는 기능은 없음(스크립트로 별도 처리)"),
        ("AI", "AI 분석 · 추천", "미구현", "bad", "AI 리포트(BETA) 메뉴는 자리만 있음"),
    ]
    kpi_row([dict(label=n, value=f'<span style="font-size:16px">{esc(d)}</span>', unit="",
                  pill=f'<span class="am-pill {c}">{s}</span>', sub=x) for n, d, s, c, x in stages], white=True)
    st.write("")
    with card("pl_src", "데이터 연결 상태", "각 데이터 소스의 최신 데이터 날짜 · 10분마다 새로 읽음"):
        rows = _source_rows()
        st.dataframe(pd.DataFrame(rows, columns=["데이터", "위치", "최신", "상태"]), hide_index=True, width="stretch")
        st.markdown('<div class="am-foot">구글 Ads는 전환수와 전환매출이 같은 값으로 들어와(전환값 1 추정) 모든 화면의 집계에서 구글 전환을 '
                    '빼고 있습니다. 구글 Ads 전환 액션 설정을 고친 뒤 core/data.py의 EXCLUDE_GOOGLE_CONVERSIONS를 False로 바꾸세요. '
                    '카페24 토큰은 cafe24_token_exchange.py로 재인증합니다.</div>', unsafe_allow_html=True)
    with card("pl_faq", "자주 묻는 질문", "이 대시보드의 집계 기준"):
        faqs = [
            ("데이터는 언제 갱신되나요?",
             "run_ads_dashboard(_hidden).bat 실행 시 네이버 광고·키워드 수집기가 먼저 돌고, 화면은 구글 시트를 10분 캐시로 읽습니다. "
             "사이드바 '데이터 새로고침'으로 바로 다시 읽을 수 있습니다."),
            ("네이버 전환수가 네이버 광고 관리자 숫자보다 작은 이유는?",
             "네이버 '전환'에는 상세페이지 조회·장바구니 등 구매가 아닌 행동이 섞여 있어, 대시보드는 원 전환수 × 0.0823을 구매 건수로 씁니다."),
            ("'카페24 스냅샷'은 무엇인가요?",
             "카페24 API가 끊긴 동안 카페24 관리자 화면 캡처에서 옮긴 고정값입니다. 조회 기간이 따로 있고 상단 필터와 연결되지 않습니다."),
        ]
        for q, a in faqs:
            with st.expander(f"Q. {q}"):
                st.write(a)


# ─────────────────────────────────────────────
# UTM 매니저 — UTM URL 생성기
# ─────────────────────────────────────────────
def utm_manager():
    page_title("UTM 매니저", "광고 랜딩 URL에 붙일 UTM 만들기")
    with card("um_build", "UTM URL 만들기", "네이버는 utm_term에 {keyword}를 넣으면 클릭한 키워드로 바뀝니다"):
        url = st.text_input("랜딩 URL", placeholder="https://fursys-store.com/product/list.html?cate_no=50", key="um_url")
        c = st.columns(5)
        src = c[0].selectbox("utm_source", ["naver", "google", "youtube", "kakao", "직접 입력"], key="um_src")
        if src == "직접 입력":
            src = c[0].text_input("source 직접 입력", key="um_src_txt")
        med = c[1].selectbox("utm_medium", ["cpc", "shopping", "display", "video", "email", "직접 입력"], key="um_med")
        if med == "직접 입력":
            med = c[1].text_input("medium 직접 입력", key="um_med_txt")
        cmp_ = c[2].text_input("utm_campaign", placeholder="퍼시스_PC", key="um_cmp")
        term = c[3].text_input("utm_term", value="{keyword}" if src == "naver" else "", key="um_term")
        cont = c[4].text_input("utm_content", placeholder="소재명", key="um_cnt")
        if not url:
            info_banner("랜딩 URL을 입력하면 UTM이 붙은 주소를 만들어 줍니다.")
            return
        p = urllib.parse.urlparse(url if "://" in url else "https://" + url)
        q = [(k, v) for k, v in urllib.parse.parse_qsl(p.query) if not k.startswith("utm_")]
        params = [("utm_source", src), ("utm_medium", med), ("utm_campaign", cmp_), ("utm_term", term), ("utm_content", cont)]
        q += [(k, v) for k, v in params if v]
        query = urllib.parse.urlencode(q, safe="{}")
        out = urllib.parse.urlunparse(p._replace(query=query))
        st.code(out, language=None)
        if not cmp_:
            st.markdown('<div class="am-foot">utm_campaign이 비어 있으면 캠페인별 분석에 잡히지 않습니다.</div>',
                        unsafe_allow_html=True)
    with card("um_status", "네이버 소재 UTM 적용 현황", "자세한 내용은 UTM 분석 메뉴"):
        nav.link(st, "utm", label="UTM 분석에서 적용 현황 보기 ›")


# ─────────────────────────────────────────────
# 22. 제외 IP 관리 — data/excluded_ips.json
# ─────────────────────────────────────────────
IP_COLS = ["IP 그룹", "IP 주소", "사용", "메모", "등록일"]


def _load_ips() -> pd.DataFrame:
    if os.path.exists(IP_FILE):
        with open(IP_FILE, encoding="utf-8") as f:
            rows = json.load(f).get("ips", [])
        df = pd.DataFrame(rows)
    else:
        df = pd.DataFrame(columns=IP_COLS)
    for c in IP_COLS:
        if c not in df:
            df[c] = "" if c != "사용" else True
    df["사용"] = df["사용"].fillna(True).astype(bool)
    return df[IP_COLS]


def _valid_ip(s):
    try:
        ipaddress.ip_network(str(s).strip(), strict=False)
        return True
    except ValueError:
        return False


def exclude_ip():
    page_title("제외 IP 관리", f"저장 위치: data/{os.path.basename(IP_FILE)}")
    info_banner("사내·대행사 IP처럼 분석에서 빼야 할 IP 목록을 관리합니다. 지금 AD MONITOR가 모으는 데이터(광고 매체 집계)에는 "
                "방문자 IP가 없어 이 목록이 숫자에 바로 반영되지는 않습니다. 카페24 애널리틱스의 '제외 IP 관리'에도 같은 값을 등록하세요.")
    df = _load_ips()
    with card("ip_list", "제외 IP 목록", "행 추가·수정 후 저장 · IP 하나(203.0.113.10) 또는 대역(203.0.113.0/24)"):
        groups = sorted(x for x in df["IP 그룹"].dropna().unique() if x)
        kpi_row([dict(label="등록 IP", value=f"{len(df):,}", unit="개"),
                 dict(label="사용 중", value=f"{int(df['사용'].sum()):,}", unit="개"),
                 dict(label="IP 그룹", value=f"{len(groups):,}", unit="개")])
        st.write("")
        edited = st.data_editor(df, num_rows="dynamic", hide_index=True, width="stretch", key="ip_editor",
                                column_config={
                                    "IP 그룹": st.column_config.TextColumn(help="예: 본사 사무실, 광고 대행사"),
                                    "IP 주소": st.column_config.TextColumn(required=True),
                                    "사용": st.column_config.CheckboxColumn(default=True),
                                    "등록일": st.column_config.TextColumn(disabled=True, help="저장할 때 자동 기록")})
        bad = [ip for ip in edited["IP 주소"].dropna() if str(ip).strip() and not _valid_ip(ip)]
        dup = edited["IP 주소"].dropna().astype(str).str.strip()
        dup = dup[dup.duplicated() & (dup != "")].unique().tolist()
        if bad:
            st.error("IP 형식이 아닌 값: " + ", ".join(map(str, bad)))
        if dup:
            st.warning("중복된 IP: " + ", ".join(dup))
        b1, b2 = st.columns([1, 4])
        if b1.button("저장", type="primary", disabled=bool(bad), key="ip_save"):
            out = edited.copy()
            out = out[out["IP 주소"].fillna("").astype(str).str.strip() != ""]
            out["IP 주소"] = out["IP 주소"].astype(str).str.strip()
            today = datetime.date.today().isoformat()
            out["등록일"] = out["등록일"].fillna("").replace("", today)
            out["사용"] = out["사용"].fillna(True).astype(bool)
            os.makedirs(os.path.dirname(IP_FILE), exist_ok=True)
            with open(IP_FILE, "w", encoding="utf-8") as fp:
                json.dump({"updated_at": datetime.datetime.now().isoformat(timespec="seconds"),
                           "ips": out.fillna("").to_dict("records")}, fp, ensure_ascii=False, indent=2)
            st.toast(f"제외 IP {len(out)}개를 저장했습니다.")
            st.rerun()
        b2.download_button("CSV 내려받기", edited.to_csv(index=False).encode("utf-8-sig"), file_name="excluded_ips.csv",
                           mime="text/csv", key="ip_csv", disabled=edited.empty)


# ─────────────────────────────────────────────
# 23. 브랜드앱 분석 — 앱 미운영
# ─────────────────────────────────────────────
def brand_app():
    page_title("브랜드앱 분석", "브랜드앱 미운영")
    with card("ba_empty", "브랜드앱 분석", "앱 설치·실행·푸시·앱 매출"):
        empty_state("브랜드앱 데이터 0건", "현재 브랜드앱을 운영하지 않아 분석할 데이터가 없습니다. 앱을 출시하면 카페24 애널리틱스에서 수집됩니다.")


# ─────────────────────────────────────────────
# 24. 구글 & 유튜브 — google_raw_data
# ─────────────────────────────────────────────
def _google_sales(start, end):
    """카페24 애널리틱스: 구글 도메인(www.google.com, 구글 앱 등)을 거친 방문·주문·매출. → (방문, 주문, 매출, 오류)"""
    dv, e1 = cafe24.frame("visitpaths/domains", start, end, num=["visit_count"])
    ds, e2 = cafe24.frame("visitpaths/domainsales", start, end, num=["order_count", "order_amount"])
    is_g = lambda df: df["domain"].map(cafe24.engine_of) == "구글" if not df.empty else []
    v = dv.loc[is_g(dv), "visit_count"].sum() if not dv.empty else 0
    o = ds.loc[is_g(ds), "order_count"].sum() if not ds.empty else 0
    a = ds.loc[is_g(ds), "order_amount"].sum() if not ds.empty else 0
    return v, o, a, e1 or e2


def _google_store_card(f, spend):
    """구글 광고비와 '구글을 거쳐 들어온 쇼핑몰 실제 주문·매출'을 나란히 (2026-12-01 카페24 재연결 후 추가)"""
    with card("gy_store", "구글 경유 쇼핑몰 실제 주문 · 매출", f"카페24 애널리틱스 · {f.cmp_txt}"):
        v, o, a, err = _google_sales(f.start, f.end)
        if err:
            empty_state("카페24 데이터를 불러오지 못했습니다", err)
            return
        pv_, po, pa, _ = _google_sales(f.prev_start, f.prev_end) if f.has_prev else (None, None, None, "")
        kpi_row([
            dict(label="구글 경유 방문", value=f"{v:,.0f}", unit="회", pill=delta_pill(v, pv_)),
            dict(label="구글 경유 주문", value=f"{o:,.0f}", unit="건", pill=delta_pill(o, po)),
            dict(label="구글 경유 매출", value=f"{a / 10000:,.0f}", unit="만원", pill=delta_pill(a, pa)),
            dict(label="광고비 1원당 구글 경유 매출", value=f"{a / spend:,.1f}" if spend else "-", unit="원",
                 sub="참고값 · 일반 검색 매출 포함"),
        ])
        st.markdown('<div class="am-foot">쇼핑몰(카페24)이 집계한, 구글(www.google.com·구글 앱 등)을 거쳐 들어온 방문과 주문입니다. '
                    '<b>구글 광고와 일반 검색이 합쳐진 값</b>이라 광고 성과만의 값은 아닙니다. 광고 링크에 UTM을 붙이면 광고 주문만 '
                    '따로 볼 수 있습니다. 한두 건의 대량 주문(기업 구매)에 따라 월별 매출이 크게 달라질 수 있습니다.</div>',
                    unsafe_allow_html=True)


def google_yt():
    data = nav.data()
    f = filter_bar(data, export_name="google_ads")
    g = data.google
    if f.campaigns:
        g = g[g["캠페인명"].isin(f.campaigns)]
    cut = lambda a, b: g[(g["날짜"] >= pd.Timestamp(a)) & (g["날짜"] <= pd.Timestamp(b))]
    cur, prev = cut(f.start, f.end), cut(f.prev_start, f.prev_end)
    page_title("구글 & 유튜브", "구글 Ads 실데이터 (google_raw_data) · 상단 '매체' 선택과 무관하게 구글만 표시")

    if g.empty:
        empty_state("데이터 연결 필요", "google_raw_data 시트가 비어 있습니다. google_ads_script.js 실행 상태를 확인하세요.")
        return
    info_banner("구글 Ads 전환매출이 전환수와 같은 값으로 들어오고 있어(전환값 1 설정으로 추정) 대시보드 전체 집계에서 구글 전환을 "
                "빼고 있습니다. 아래 표의 '전환수(원본)'은 시트에 들어온 값 그대로이며 구매 건수로 보지 마세요.")
    if cur.empty:
        empty_state("이 기간에 구글 광고 데이터가 없습니다", "기간을 바꿔 보세요.")
        return
    s, p = summarize(cur), (summarize(prev) if f.has_prev and not prev.empty else None)
    pv = (lambda k: p[k]) if p else (lambda k: None)
    with card("gy_kpi", "구글 Ads 성과 요약", f.cmp_txt):
        kpi_row([
            dict(label="광고비", value=f"{s['광고비(원)']:,.0f}", unit="원", pill=delta_pill(s["광고비(원)"], pv("광고비(원)"), None)),
            dict(label="노출수", value=f"{s['노출수']:,.0f}", unit="회", pill=delta_pill(s["노출수"], pv("노출수"))),
            dict(label="클릭수", value=f"{s['클릭수']:,.0f}", unit="회", pill=delta_pill(s["클릭수"], pv("클릭수")),
                 sub=f"CTR {s['CTR']:.2f}%"),
            dict(label="평균 CPC", value=f"{s['CPC']:,.0f}", unit="원", pill=delta_pill(s["CPC"], pv("CPC"), good_when_up=False)),
        ])
        d, unit = by_period(cur, ["광고비(원)", "클릭수", "노출수"], f.days)
        charts.show(charts.combo_chart(d["날짜"], d["광고비(원)"], [("클릭수", d["클릭수"], charts.PINK)],
                                       bar_name="광고비", bar_unit="원", line_unit="회", bar_color=charts.BAR,
                                       note="" if unit == "일별" else "주별 합계"), key="gy_combo")
    _google_store_card(f, s["광고비(원)"])
    with card("gy_camp", "캠페인별 성과", f.period_txt):
        cs = campaign_summary(cur).sort_values("광고비(원)", ascending=False)
        raw = cur.groupby("캠페인명")[["전환수_원본", "전환매출액_원본"]].sum() if "전환수_원본" in cur else None
        if raw is not None:
            cs = cs.join(raw, on="캠페인명")
        cols = ["캠페인명", "광고비(원)", "노출수", "클릭수", "CTR", "CPC"] + (["전환수_원본", "전환매출액_원본"] if raw is not None else [])
        st.dataframe(cs[cols], hide_index=True, width="stretch",
                     column_config={"광고비(원)": NUM(format="localized"), "노출수": NUM(format="localized"),
                                    "클릭수": NUM(format="localized"), "CTR": NUM("CTR(%)", format="%.2f"),
                                    "CPC": NUM("CPC(원)", format="localized"),
                                    "전환수_원본": NUM("전환수(원본·참고용)", format="localized"),
                                    "전환매출액_원본": NUM("전환매출(원본·참고용)", format="localized")})
    c1, c2 = st.columns(2)
    for col, key, title, desc in [(c1, "gy_gmc", "Google 판매자 센터", "상품 피드 승인·반려 상태"),
                                  (c2, "gy_yt", "유튜브 쇼핑", "채널 스토어·제휴 영상 매출")]:
        with col, card(key, title, desc):
            empty_state("데이터 연결 필요", "아직 수집하지 않는 데이터입니다.")
