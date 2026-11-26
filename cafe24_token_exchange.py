import os
import json
import requests
from http.server import HTTPServer, BaseHTTPRequestHandler
from urllib.parse import urlparse, parse_qs

CONFIG_PATH = r"d:\Antigravity\ads_statistics\_COMMON\cafe24_api_config.json"

def load_config():
    with open(CONFIG_PATH, "r", encoding="utf-8") as f:
        return json.load(f)

def save_config(config):
    with open(CONFIG_PATH, "w", encoding="utf-8") as f:
        json.dump(config, f, indent=2, ensure_ascii=False)

def exchange_code_for_token(code):
    config = load_config()
    mall_id = config.get("mall_id", "opc4546")
    client_id = config.get("client_id")
    client_secret = config.get("client_secret")
    redirect_uri = config.get("redirect_uri", "https://opc4546.cafe24.com")

    url = f"https://{mall_id}.cafe24api.com/api/v2/oauth/token"
    data = {
        "grant_type": "authorization_code",
        "code": code,
        "redirect_uri": redirect_uri
    }
    # Basic Auth Header
    import base64
    auth_str = f"{client_id}:{client_secret}"
    b64_auth = base64.b64encode(auth_str.encode()).decode()
    headers = {
        "Authorization": f"Basic {b64_auth}",
        "Content-Type": "application/x-www-form-urlencoded"
    }

    print(f"▶ Cafe24 토큰 교환 요청 중... (code: {code[:10]}...)")
    resp = requests.post(url, data=data, headers=headers)
    print("▶ 응답 상태코드:", resp.status_code)
    print("▶ 응답 내용:", resp.text)

    if resp.status_code == 200:
        res_json = resp.json()
        config["access_token"] = res_json.get("access_token")
        config["refresh_token"] = res_json.get("refresh_token")
        config["service_key"] = res_json.get("access_token")  # 호환성 유지
        save_config(config)
        print("🎉 [성공] Cafe24 Access Token 및 Refresh Token 발급 및 저장 완료!")
        return True
    else:
        print("❌ [실패] 토큰 교환 실패. 자격 증명 또는 Redirect URI 확인이 필요합니다.")
        return False

if __name__ == "__main__":
    import sys
    if len(sys.argv) > 1:
        code_input = sys.argv[1].strip()
        exchange_code_for_token(code_input)
    else:
        print("사용법: py -3 cafe24_token_exchange.py <AUTHORIZATION_CODE>")
