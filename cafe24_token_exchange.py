# -*- coding: utf-8 -*-
"""
cafe24_token_exchange.py — 카페24 재인증(토큰 새로 받기) 도구

순서는 report/ads_statistics_report_20261201_카페24인증순서.html 참고.

사용법 (프로젝트 폴더에서, 가상환경 python으로)
  python cafe24_token_exchange.py url      → 인증 버튼이 든 HTML(logs/cafe24_auth.html)을 만들어 브라우저로 연다
  python cafe24_token_exchange.py "<승인 후 넘어간 주소 전체 또는 code 값>"
                                            → 1분 안에 실행: 코드를 토큰으로 바꿔 _COMMON/cafe24_api_config.json 에 저장
  python cafe24_token_exchange.py check    → 지금 토큰으로 주문·애널리틱스 API가 열리는지 확인

설정 파일 경로는 cafe24_analytics_collector 와 같은 곳(_COMMON/cafe24_api_config.json)을 쓴다.
(예전 버전은 d:\\ 경로가 고정돼 있어 E: 이전 뒤 실패했다 — 2026-12-01 수정)
"""

import base64
import datetime
import io
import os
import sys
import urllib.parse
import webbrowser

import requests

from cafe24_analytics_collector import CONFIG_PATH, load_cafe24_config, save_cafe24_config

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8")

SCOPES = ["mall.read_order", "mall.read_analytics", "mall.read_salesreport", "mall.read_customer"]
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
AUTH_HTML = os.path.join(BASE_DIR, "logs", "cafe24_auth.html")


def _cfg():
    cfg = load_cafe24_config()
    for k in ("mall_id", "client_id", "client_secret"):
        if not cfg.get(k):
            sys.exit(f"설정 파일에 {k} 가 없습니다: {CONFIG_PATH}")
    cfg.setdefault("redirect_uri", f"https://{cfg['mall_id']}.cafe24.com")
    return cfg


def auth_url(cfg, scopes=SCOPES):
    q = urllib.parse.urlencode({"response_type": "code", "client_id": cfg["client_id"], "state": "admonitor",
                                "redirect_uri": cfg["redirect_uri"], "scope": ",".join(scopes)})
    return f"https://{cfg['mall_id']}.cafe24api.com/api/v2/oauth/authorize?{q}"


def make_html():
    cfg = _cfg()
    full, order = auth_url(cfg), auth_url(cfg, ["mall.read_order"])
    os.makedirs(os.path.dirname(AUTH_HTML), exist_ok=True)
    with open(AUTH_HTML, "w", encoding="utf-8") as f:
        f.write(f"""<!doctype html><html lang="ko"><head><meta charset="utf-8"><title>카페24 재인증</title>
<style>body{{font-family:'Malgun Gothic',sans-serif;background:#F4F6F9;margin:0;padding:60px}}
.box{{max-width:640px;margin:auto;background:#fff;border:1px solid #E3E6EB;border-radius:10px;padding:32px}}
a.btn{{display:inline-block;background:#3A6FE2;color:#fff;text-decoration:none;font-weight:700;padding:14px 26px;border-radius:8px;margin:8px 8px 8px 0}}
a.sub{{background:#fff;color:#3A6FE2;border:1px solid #3A6FE2}} li{{margin:6px 0;line-height:1.6}}</style></head>
<body><div class="box"><h2 style="margin-top:0">카페24 재인증</h2>
<ol><li>파란 버튼을 누릅니다 (관리자 로그인·권한 동의 화면이 나오면 진행).</li>
<li>넘어간 주소창에 <b>?code=</b> 가 있으면 주소 전체를 복사합니다.</li>
<li><b>1분 안에</b> 실행: <code>python cafe24_token_exchange.py "복사한 주소"</code></li></ol>
<a class="btn" href="{full}">권한 4개로 인증하기</a>
<p style="font-size:13px;color:#5F6878">invalid_scope 오류가 나면 아래 버튼(주문 권한만)으로 원인을 좁힙니다.</p>
<a class="btn sub" href="{order}">주문 권한만으로 인증하기</a>
<p style="font-size:12px;color:#8A919C">만든 시각 {datetime.datetime.now():%Y-%m-%d %H:%M}</p></div></body></html>""")
    print("인증 페이지:", AUTH_HTML)
    webbrowser.open(AUTH_HTML)


def exchange(arg: str):
    cfg = _cfg()
    arg = arg.strip()
    q = urllib.parse.parse_qs(urllib.parse.urlparse(arg).query)
    if "error" in q:
        sys.exit(f"인증 오류: {q.get('error')} {q.get('error_description', [''])[0]}")
    code = q.get("code", [arg])[0]
    auth = base64.b64encode(f"{cfg['client_id']}:{cfg['client_secret']}".encode()).decode()
    r = requests.post(f"https://{cfg['mall_id']}.cafe24api.com/api/v2/oauth/token", timeout=15,
                      headers={"Authorization": f"Basic {auth}", "Content-Type": "application/x-www-form-urlencoded"},
                      data={"grant_type": "authorization_code", "code": code, "redirect_uri": cfg["redirect_uri"]})
    if r.status_code != 200:
        sys.exit(f"실패 (HTTP {r.status_code}): {r.text[:300]}\n코드는 1분 안에 한 번만 쓸 수 있습니다. 인증을 다시 받아 바로 실행하세요.")
    j = r.json()
    cfg["access_token"], cfg["refresh_token"] = j["access_token"], j["refresh_token"]
    cfg["service_key"] = j["access_token"]
    save_cafe24_config(cfg)
    print("성공: 토큰 저장 완료 →", CONFIG_PATH)
    print("받은 권한:", j.get("scopes"))
    print("토큰 만료:", j.get("expires_at"), "/ 갱신 토큰 만료:", j.get("refresh_token_expires_at"))


def check():
    cfg = _cfg()
    H = {"Authorization": f"Bearer {cfg.get('access_token')}", "Content-Type": "application/json"}
    day = (datetime.date.today() - datetime.timedelta(days=1)).isoformat()
    r1 = requests.get(f"https://{cfg['mall_id']}.cafe24api.com/api/v2/admin/orders", headers=H, timeout=15,
                      params={"start_date": day, "end_date": day, "limit": 1})
    r2 = requests.get("https://ca-api.cafe24data.com/visitors/view", headers=H, timeout=15,
                      params={"mall_id": cfg["mall_id"], "start_date": day, "end_date": day})
    print(f"주문 API: HTTP {r1.status_code}  /  애널리틱스 API: HTTP {r2.status_code}")
    if r1.status_code == 401 or r2.status_code == 401:
        print("토큰이 만료됐습니다. 대시보드가 다음 조회 때 자동 갱신을 시도하며, 갱신 토큰도 만료됐으면 재인증이 필요합니다.")


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print(__doc__)
    elif sys.argv[1] == "url":
        make_html()
    elif sys.argv[1] == "check":
        check()
    else:
        exchange(sys.argv[1])
