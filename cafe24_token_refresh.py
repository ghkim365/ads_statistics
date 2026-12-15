# -*- coding: utf-8 -*-
"""cafe24_token_refresh.py — 카페24 토큰을 미리 갱신해 두는 도구 (갱신 토큰 2주 만료 방지).

run_ads_dashboard_hidden.bat 이 PC를 켤 때마다 실행한다. 갱신에 성공하면 갱신 토큰의 2주가 다시 시작된다.
실패(invalid_grant 등)하면 재인증이 필요하다: python cafe24_token_exchange.py url
"""
import base64
import datetime
import sys

import requests

from cafe24_analytics_collector import load_cafe24_config, save_cafe24_config

cfg = load_cafe24_config()
now = datetime.datetime.now().strftime("%Y-%m-%d %H:%M")
need = ("mall_id", "client_id", "client_secret", "refresh_token")
if not all(cfg.get(k) for k in need):
    print(f"[{now}] 카페24 토큰 갱신 건너뜀: 설정 파일에 값이 없습니다.")
    sys.exit(1)
auth = base64.b64encode(f"{cfg['client_id']}:{cfg['client_secret']}".encode()).decode()
try:
    r = requests.post(f"https://{cfg['mall_id']}.cafe24api.com/api/v2/oauth/token", timeout=15,
                      headers={"Authorization": f"Basic {auth}", "Content-Type": "application/x-www-form-urlencoded"},
                      data={"grant_type": "refresh_token", "refresh_token": cfg["refresh_token"]})
except requests.RequestException as e:
    print(f"[{now}] 카페24 토큰 갱신 실패(연결): {type(e).__name__}")
    sys.exit(1)
if r.status_code == 200 and r.json().get("access_token"):
    res = r.json()
    cfg["access_token"], cfg["refresh_token"] = res["access_token"], res.get("refresh_token") or cfg["refresh_token"]
    save_cafe24_config(cfg)
    print(f"[{now}] 카페24 토큰 갱신 완료")
else:
    err = ""
    try:
        err = r.json().get("error", "")
    except ValueError:
        pass
    print(f"[{now}] 카페24 토큰 갱신 실패 HTTP {r.status_code} {err} → 재인증 필요: python cafe24_token_exchange.py url")
    sys.exit(1)
