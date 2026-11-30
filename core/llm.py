# -*- coding: utf-8 -*-
"""
core/llm.py — AI 리포트용 Gemini 연결 (2026-11-27)

- 키: Windows 환경 변수 GEMINI_API_KEY (코드·파일에 키를 쓰지 않는다). 바꾼 뒤에는 대시보드를 다시 켜야 반영된다.
- 모델: 기본 gemini-2.5-flash, 환경 변수 AD_MONITOR_GEMINI_MODEL로 바꿀 수 있다.
- 패키지: google-genai (지원이 끝난 google-generativeai는 쓰지 않음)
- 같은 입력(프롬프트+모델)은 1시간 동안 다시 호출하지 않는다(비용 절약). 오류는 캐시하지 않는다.
- Gemini에 보내는 것: 광고 성과 요약 숫자와 캠페인·키워드 이름뿐(개인정보 없음).
"""

import os

import streamlit as st

DEFAULT_MODEL = "gemini-2.5-flash"


def model_name() -> str:
    return os.environ.get("AD_MONITOR_GEMINI_MODEL", "").strip() or DEFAULT_MODEL


def status() -> dict:
    """→ dict(ok, msg). 실제 호출 전에 확인할 수 있는 것만 본다(키 유효성은 호출해야 알 수 있음)."""
    if not os.environ.get("GEMINI_API_KEY", "").strip():
        return dict(ok=False, msg="환경 변수 GEMINI_API_KEY가 없습니다. 키를 설정한 뒤 대시보드를 다시 켜 주세요.")
    import importlib.util
    if importlib.util.find_spec("google.genai") is None:
        return dict(ok=False, msg="google-genai 패키지가 없습니다 (pip install google-genai).")
    return dict(ok=True, msg=f"Gemini 연결 준비됨 · 모델 {model_name()}")


def friendly_error(e: Exception) -> str:
    t = str(e)
    if "API key not valid" in t or "API_KEY_INVALID" in t or "PERMISSION_DENIED" in t:
        return ("Gemini API 키가 유효하지 않습니다. Google AI Studio에서 새 키를 만들어 Windows 환경 변수 GEMINI_API_KEY를 바꾼 뒤 "
                "대시보드를 다시 켜 주세요.")
    if "NOT_FOUND" in t or "not found" in t.lower():
        return (f"모델 '{model_name()}'을(를) 찾지 못했습니다. 환경 변수 AD_MONITOR_GEMINI_MODEL에 사용 가능한 모델 이름을 "
                "넣고 대시보드를 다시 켜 주세요.")
    if "RESOURCE_EXHAUSTED" in t or "quota" in t.lower() or "429" in t:
        return "Gemini 사용 한도를 넘었습니다. 잠시 후 다시 시도하거나 요금제·한도를 확인해 주세요."
    return f"Gemini 호출 중 오류가 났습니다: {type(e).__name__}: {t[:200]}"


@st.cache_data(ttl=3600, show_spinner=False)
def generate(prompt: str, model: str) -> str:
    """Gemini 호출. 실패하면 예외를 그대로 올린다(캐시되지 않음)."""
    from google import genai
    from google.genai import types
    client = genai.Client(api_key=os.environ["GEMINI_API_KEY"].strip())
    resp = client.models.generate_content(
        model=model, contents=prompt,
        config=types.GenerateContentConfig(temperature=0.3, max_output_tokens=2048))
    text = (resp.text or "").strip()
    if not text:
        raise RuntimeError("Gemini가 빈 답을 돌려줬습니다.")
    return text
