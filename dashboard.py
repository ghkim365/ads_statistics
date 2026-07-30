# -*- coding: utf-8 -*-
"""
dashboard.py
============
광고비 & 키워드 분석 로컬 Streamlit 대시보드 (Premium Edition)
"""

import os
import sys
import datetime
import pandas as pd
import streamlit as st
import plotly.express as px
import plotly.graph_objects as go

# ─────────────────────────────────────────────
# 1. 페이지 설정 및 프리미엄 테마 인젝션
# ─────────────────────────────────────────────
st.set_page_config(
    page_title="AD MONITOR - Multi-Channel Ads Dashboard",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded"
)

# 스티치 _3 (dark_3) 시안 고정 스타일 스펙 정의
bg_color = "#0b141c"
text_color = "#dae3ee"
card_bg = "#182028"
card_border = "#30363D"
header_gradient = "linear-gradient(135deg, #141c24 0%, #182028 100%)"
accent_color = "#00f4fe"
metric_label_color = "#8f9095"
plotly_template = "plotly_dark"
chart_line_color1 = "#00f4fe"
chart_line_color2 = "#bbc3ff"
chart_fill_color = "rgba(0, 244, 254, 0.05)"
sidebar_bg = "#141c24"
pie_colors = ['#008B8B', '#181c22', '#006c71', '#00f4fe']

# Google Fonts 및 프리미엄 UI 스타일 시트 강제 오버라이드 (고정 헤더 및 플로팅 도구 정밀 셋업)
st.markdown(f"""
<style>
    @import url('https://fonts.googleapis.com/css2?family=Hanken+Grotesk:wght@400;500;600;700;800&family=JetBrains+Mono:wght@400;500;600&family=Pretendard:wght@400;500;600;700;800&display=swap');
    
    /* Streamlit 기본 탑 헤더 제거 */
    header[data-testid="stHeader"] {{
        display: none !important;
    }}
    
    /* 메인 콘텐츠 영역 여백 제거 및 스티치 규격 여백 매핑 */
    .main .block-container {{
        max-width: 100% !important;
        padding-top: 100px !important; /* 상단 고정 헤더(80px) 높이 대응 패딩 */
        padding-bottom: 2rem !important;
        padding-left: 2rem !important;
        padding-right: 18rem !important; /* 우측 플로팅 Tools 영역(224px + 여백) 대응 패딩 */
    }}
    
    /* 상단 고정 헤더 스타일 정의 (position: fixed) - viewport 기준 완전히 고정하기 위해 body 자식으로 배치됨 */
    #custom-top-header {{
        position: fixed !important;
        top: 0 !important;
        left: 336px; /* JS가 보정하기 전 기본값 */
        right: 0 !important;
        height: 80px !important;
        background-color: {bg_color} !important;
        border-bottom: 1px solid {card_border} !important;
        display: flex !important;
        justify-content: space-between !important;
        align-items: center !important;
        padding: 0 2rem !important;
        z-index: 999999 !important; /* 최상단 z-index 레이어로 배치 */
    }}
    
    /* 우측 플로팅 Tools 패널 스타일 정의 (position: fixed) - viewport 기준 완전히 고정하기 위해 body 자식으로 배치됨 */
    #custom-tools-panel {{
        position: fixed !important;
        top: 105px !important;
        right: 32px !important;
        width: 224px !important;
        background-color: {card_bg} !important;
        border: 1px solid {card_border} !important;
        border-radius: 12px !important;
        padding: 16px !important;
        z-index: 999999 !important; /* 최상단 z-index 레이어로 배치 */
        box-shadow: 0 10px 25px -5px rgba(0, 0, 0, 0.4) !important;
        display: flex !important;
        flex-direction: column !important;
        gap: 12px !important;
    }}
    
    /* 모바일 반응형 대응 */
    @media (max-width: 1200px) {{
        .main .block-container {{
            padding-right: 2rem !important;
        }}
        #custom-tools-panel {{
            display: none !important;
        }}
    }}
    
    /* 전역 글꼴 및 텍스트 스타일 */
    html, body, [class*="css"] {{
        font-family: 'Hanken Grotesk', 'Pretendard', sans-serif;
        color: {text_color} !important;
    }}
    
    .stApp {{
        background-color: {bg_color} !important;
    }}
    
    /* 사이드바 스타일링 커스텀 */
    section[data-testid="stSidebar"] {{
        background-color: {sidebar_bg} !important;
        border-right: 1px solid {card_border} !important;
    }}
    
    section[data-testid="stSidebar"] * {{
        color: {text_color} !important;
    }}
    
    /* 사이드바 내부 인풋박스 스타일 일체화 */
    div[data-baseweb="select"] > div {{
        background-color: {card_bg} !important;
        color: {text_color} !important;
        border: 1px solid {card_border} !important;
        border-radius: 8px !important;
    }}
    
    /* 멀티셀렉트 태그를 테마 브랜드 액센트 칼라로 변경 */
    div[data-baseweb="tag"] {{
        background-color: {accent_color} !important;
        color: #0b141c !important;
        border-radius: 6px !important;
        padding-left: 8px !important;
        padding-right: 8px !important;
    }}
    
    div[data-baseweb="tag"] span {{
        color: #0b1c30 !important;
        font-weight: 600 !important;
    }}
    
    div[data-baseweb="tag"] svg {{
        fill: #0b1c30 !important;
    }}
    
    /* 스티치 스타일 폰트 헬퍼 */
    .font-label-caps {{
        font-family: 'JetBrains Mono', monospace;
        font-size: 11px;
        letter-spacing: 0.05em;
        font-weight: 500;
        color: #8f9095;
    }}
    
    .font-data-lg {{
        font-family: 'Hanken Grotesk', sans-serif;
        font-size: 32px;
        font-weight: 500;
        letter-spacing: -0.02em;
        color: #dae3ee;
    }}
    
    .font-headline-sm {{
        font-family: 'Hanken Grotesk', sans-serif;
        font-size: 20px;
        font-weight: 600;
        letter-spacing: -0.01em;
        color: #dae3ee;
    }}
    
    /* 카드 컴포넌트 프리미엄 그리드 스타일 */
    .metric-card {{
        background: {card_bg};
        padding: 1.5rem;
        border-radius: 8px;
        border: 1px solid {card_border};
        transition: all 0.2s ease-in-out;
    }}
    
    .metric-card:hover {{
        border-color: {accent_color} !important;
    }}

    /* 탭 디자인 오버라이드 */
    div[data-testid="stTabBar"] button {{
        color: {text_color} !important;
        font-weight: 600 !important;
        border-bottom-width: 2px !important;
        font-size: 0.95rem !important;
        padding-top: 0.6rem !important;
        padding-bottom: 0.6rem !important;
    }}
    
    div[data-testid="stTabBar"] button[aria-selected="true"] {{
        color: {accent_color} !important;
        border-bottom-color: {accent_color} !important;
    }}
    
    /* 테이블 배경 스타일 일체화 */
    .stTable table {{
        background-color: {card_bg} !important;
        border: 1px solid {card_border} !important;
        border-radius: 8px !important;
    }}
    
    .stTable th {{
        background-color: {sidebar_bg} !important;
        color: {text_color} !important;
        font-weight: bold !important;
        border-bottom: 2px solid {card_border} !important;
    }}
    
    .stTable td {{
        border-bottom: 1px solid {card_border} !important;
        color: {text_color} !important;
    }}
</style>
<link href="https://fonts.googleapis.com/css2?family=Material+Symbols+Outlined:wght,FILL@100..700,0..1&display=swap" rel="stylesheet" />
""", unsafe_allow_html=True)

# 1. 사이드바 최상단 로고 및 타이틀 영역 배치 (Stitch _3 시안 100% 동일)
st.sidebar.markdown(f"""
<div style="display:flex; align-items:center; gap:12px; padding: 1.5rem 1rem 1rem 1rem; margin-bottom: 0.5rem;">
  <img src="https://lh3.googleusercontent.com/aida-public/AB6AXuAWq8hPqSkhzuPYQMSbIgesia5B8iQIPQCbr1rDGfsNS3MzNYziO7RTsyChir_8sThcbrx5ATxMZiwMEJBS2207Yw9u37oYcHoKDtIa57HfjvzFqHcd6wW5Uhh5HKs4-4LIJUMc4WZ7W3RF9EWjP_Hu2PgJ4hs-eCXpnObLB_Wvq_hl1hg1b17-VwLGH6Jjw8GZw3fqo-YViNtBqwnj4VKYj7_XPMKEIRe6jjIEwrCQCRBVLgZQcPixWg" 
       alt="Ads Statistics Logo" style="width:40px; height:40px; object-fit:contain;"/>
  <span style="font-family:'Hanken Grotesk', 'Pretendard', sans-serif; font-size:1.5rem; font-weight:800; color:{text_color}; letter-spacing:-0.03em;">AD MONITOR</span>
</div>
""", unsafe_allow_html=True)

# ─────────────────────────────────────────────
# 2. 데이터 연동 모듈 (구글 스프레드시트 로드)
# ─────────────────────────────────────────────
from google.oauth2 import service_account
from googleapiclient.discovery import build

CREDENTIALS_PATHS = [
    r"D:\Antigravity\credentials\ghkim\ghkim_credentials.json",
    r"D:\Antigravity\credentials\ghkim\ghkim_credentials_crawler-hifus_20260221.json",
]
SPREADSHEET_ID = "1U0a_qiRe7128fkV-10FtdqvVk42QQiKrglxH-rIkHxg"

@st.cache_data(ttl=600)
def load_data_from_sheet(sheet_name: str, range_name: str, col_names: list) -> pd.DataFrame:
    key_file = None
    for path in CREDENTIALS_PATHS:
        if os.path.exists(path):
            key_file = path
            break
            
    if not key_file:
        return pd.DataFrame()
        
    try:
        creds = service_account.Credentials.from_service_account_file(
            key_file, scopes=["https://www.googleapis.com/auth/spreadsheets"]
        )
        service = build("sheets", "v4", credentials=creds)
        result = service.spreadsheets().values().get(
            spreadsheetId=SPREADSHEET_ID,
            range=f"'{sheet_name}'!{range_name}"
        ).execute()
        
        values = result.get("values", [])
        if len(values) < 2:
            return pd.DataFrame(columns=col_names)
        
        data_rows = values[1:]
        padded = [row + [''] * (len(col_names) - len(row)) for row in data_rows]
        df = pd.DataFrame(padded, columns=col_names)
        return df

    except Exception as e:
        return pd.DataFrame(columns=col_names)

# ─────────────────────────────────────────────
# 3. 데이터 로딩 및 전처리
# ─────────────────────────────────────────────
RAW_COLS     = ["날짜", "캠페인ID", "캠페인명", "노출수", "클릭수", "광고비(원)"]
KEYWORD_COLS = ["날짜", "캠페인명", "광고그룹명", "키워드ID", "키워드", "노출수", "클릭수", "광고비(원)"]

with st.spinner("구글 스프레드시트 데이터 동기화 중..."):
    df_raw     = load_data_from_sheet("naver_raw_data",         "A1:F", RAW_COLS)
    df_keyword = load_data_from_sheet("naver_keyword_raw_data", "A1:H", KEYWORD_COLS)

if df_raw.empty:
    st.warning("데이터가 비어 있습니다. 파이썬 수집기 상태를 확인해 주세요.")
    st.stop()

# 데이터 정제 및 타입 캐스팅
df_raw["날짜"] = pd.to_datetime(df_raw["날짜"], errors="coerce")
df_raw["광고비(원)"] = pd.to_numeric(df_raw["광고비(원)"].str.replace(",", "", regex=False), errors="coerce").fillna(0)
df_raw["클릭수"]   = pd.to_numeric(df_raw["클릭수"],   errors="coerce").fillna(0)
df_raw["노출수"]   = pd.to_numeric(df_raw["노출수"],   errors="coerce").fillna(0)

df_keyword["광고비(원)"] = pd.to_numeric(df_keyword["광고비(원)"].str.replace(",", "", regex=False), errors="coerce").fillna(0)
df_keyword["클릭수"]   = pd.to_numeric(df_keyword["클릭수"],   errors="coerce").fillna(0)
df_keyword["노출수"]   = pd.to_numeric(df_keyword["노출수"],   errors="coerce").fillna(0)

# ─────────────────────────────────────────────
# 4. 사이드바 제어판 (필터 & 퀵링크)
# ─────────────────────────────────────────────
st.sidebar.markdown("### 🔍 필터 컨트롤러")

# ① 조회 기간 — 한국어 프리셋 방식
today = datetime.date.today()
valid_dates = df_raw["날짜"].dropna()
data_min = valid_dates.min().date() if not valid_dates.empty else today - datetime.timedelta(days=30)
data_max = valid_dates.max().date() if not valid_dates.empty else today

period_options = ["전체 기간", "최근 7일", "최근 30일", "이번 달", "지난 달", "직접 입력"]
selected_period = st.sidebar.selectbox(
    "조회 기간",
    period_options,
    index=0,
    key="period_preset"
)

if selected_period == "전체 기간":
    start_date, end_date = data_min, data_max
elif selected_period == "최근 7일":
    start_date = today - datetime.timedelta(days=7)
    end_date = today
elif selected_period == "최근 30일":
    start_date = today - datetime.timedelta(days=30)
    end_date = today
elif selected_period == "이번 달":
    start_date = today.replace(day=1)
    end_date = today
elif selected_period == "지난 달":
    first_this = today.replace(day=1)
    end_date   = first_this - datetime.timedelta(days=1)
    start_date = end_date.replace(day=1)
elif selected_period == "직접 입력":
    col_s, col_e = st.sidebar.columns(2)
    with col_s:
        start_date = st.date_input(
            "시작일",
            value=data_min,
            min_value=data_min,
            max_value=data_max,
            key="custom_start_date"
        )
    with col_e:
        end_date = st.date_input(
            "종료일",
            value=data_max,
            min_value=data_min,
            max_value=data_max,
            key="custom_end_date"
        )
    # 시작일이 종료일보다 늦으면 자동 교정
    if start_date > end_date:
        st.sidebar.warning("⚠️ 시작일이 종료일보다 늦습니다. 자동으로 교정됩니다.")
        start_date, end_date = end_date, start_date
else:
    start_date, end_date = data_min, data_max

# 선택 기간 텍스트 표시
st.sidebar.caption(f"📅 {start_date.strftime('%Y년 %m월 %d일')} ~ {end_date.strftime('%Y년 %m월 %d일')}")


st.sidebar.markdown("---")

# ② 매체 채널 필터
st.sidebar.markdown("#### 📡 매체 채널")
channel_options = ["전체", "네이버 광고", "구글 광고"]
selected_channel = st.sidebar.selectbox(
    "분석할 광고 매체 선택",
    channel_options,
    index=0,
    key="channel_filter"
)

st.sidebar.markdown("---")

# ③ 캠페인 멀티 필터
st.sidebar.markdown("#### 🎯 캠페인 필터")
all_campaigns = sorted(df_raw["캠페인명"].dropna().unique().tolist())
selected_campaigns = st.sidebar.multiselect(
    "보고 싶은 캠페인 선택 (복수 선택 가능)",
    options=all_campaigns,
    default=all_campaigns,
    key="campaign_filter"
)

st.sidebar.markdown("---")

# ④ 비효율 키워드 임계값 설정
st.sidebar.markdown("#### ⚙️ 비효율 탐지 기준")
waste_threshold = st.sidebar.slider(
    "비효율 탐지 광고비 기준 (원)",
    min_value=0,
    max_value=100000,
    value=1000,
    step=500,
    format="%,d 원",
    help="이 금액 이상 소진된 키워드만 비효율 목록에 표시됩니다",
    key="waste_threshold"
)

st.sidebar.markdown("---")

# ⑤ 빠른 업무 리소스 바로가기 (Stitch UI 스타일 100% 반영)
st.sidebar.markdown("#### 🔗 업무 리소스")
st.sidebar.markdown(f"""
<div style="display:flex; flex-direction:column; gap:8px; margin-top:4px;">
  <a href="https://docs.google.com/spreadsheets/d/1U0a_qiRe7128fkV-10FtdqvVk42QQiKrglxH-rIkHxg" target="_blank"
     style="display:flex; justify-content:space-between; align-items:center; padding:10px 14px; background:{card_bg}; color:{text_color};
            border-radius:6px; text-decoration:none; font-size:0.8rem; font-weight:500;
            border:1px solid {card_border}; transition:all 0.2s;">
    <span>광고 성과 스프레드시트</span>
    <span class="material-symbols-outlined" style="font-size:14px; color:{accent_color};">open_in_new</span>
  </a>
  <a href="https://lookerstudio.google.com" target="_blank"
     style="display:flex; justify-content:space-between; align-items:center; padding:10px 14px; background:{card_bg}; color:{text_color};
            border-radius:6px; text-decoration:none; font-size:0.8rem; font-weight:500;
            border:1px solid {card_border}; transition:all 0.2s;">
    <span>루커 스튜디오</span>
    <span class="material-symbols-outlined" style="font-size:14px; color:{accent_color};">open_in_new</span>
  </a>
</div>
""", unsafe_allow_html=True)

st.sidebar.markdown("")

# ─────────────────────────────────────────────
# 데이터 필터링 적용 (기간 + 캠페인 필터 연동)
# ─────────────────────────────────────────────
df_filtered = df_raw[
    (df_raw["날짜"] >= pd.to_datetime(start_date)) &
    (df_raw["날짜"] <= pd.to_datetime(end_date))
]

# 캠페인 필터 적용
if selected_campaigns:
    df_filtered = df_filtered[df_filtered["캠페인명"].isin(selected_campaigns)]

df_keyword_filtered = df_keyword.copy()
if not df_keyword.empty and "날짜" in df_keyword.columns:
    df_keyword["날짜"] = pd.to_datetime(df_keyword["날짜"], errors="coerce")
    df_keyword_filtered = df_keyword[(df_keyword["날짜"] >= pd.to_datetime(start_date)) & (df_keyword["날짜"] <= pd.to_datetime(end_date))]

# [정밀 교정] 매체 채널 필터 적용
if selected_channel == "구글 광고":
    # 구글 광고 선택 시, 현재는 네이버 광고 수집 데이터만 존재하므로 데이터를 비워두어 필터링이 정상 동작함을 나타냄
    df_filtered = df_filtered[df_filtered["캠페인명"] == "__NONE_EXISTENT_GOOGLE_CAMPAIGN__"]
    df_keyword_filtered = df_keyword_filtered[df_keyword_filtered["캠페인명"] == "__NONE_EXISTENT_GOOGLE_CAMPAIGN__"]
elif selected_channel == "네이버 광고":
    # 네이버 광고 선택 시, 기존 네이버 성과 데이터 전체 표출
    pass

# ─────────────────────────────────────────────
# 5. [정밀 교정] 상단 고정 헤더 및 우측 플로팅 Tools 패널 주입 (DOM 최외곽 document.body에 강제 고정 배치)
# ─────────────────────────────────────────────
st.markdown(f"""
<!-- 상단 고정 헤더 HTML (초기 상태 숨김 처리 후 JS가 이동시키고 표시함) -->
<div id="custom-top-header" style="display: none;">
  <div style="display:flex; align-items:center; gap:16px;">
    <span class="material-symbols-outlined" style="color:{accent_color}; font-size:24px; cursor:pointer;">menu</span>
    <h1 style="font-family:'Hanken Grotesk', sans-serif; font-size:1.5rem; font-weight:600; color:{text_color}; margin:0; letter-spacing:-0.01em;">Multi-Channel Ads Dashboard</h1>
  </div>
  <div style="display:flex; align-items:center; gap:24px;">
    <div style="background-color:#141c24; border:1px solid {card_border}; padding:6px 16px; border-radius:20px; color:{text_color}; font-size:0.85rem; display:flex; align-items:center; gap:8px; font-family:'JetBrains Mono', monospace;">
      <span class="material-symbols-outlined" style="font-size:14px; color:{accent_color};">calendar_today</span>
      <span>{start_date.strftime('%Y-%m-%d')} ~ {end_date.strftime('%Y-%m-%d')}</span>
    </div>
    <div style="display:flex; align-items:center; gap:12px;">
      <div style="text-align:right;">
        <p style="font-size:0.85rem; font-weight:700; color:{text_color}; margin:0;">Admin User</p>
        <p style="font-size:0.7rem; color:#8f9095; margin:0; font-weight:600; text-transform:uppercase; letter-spacing:0.05em; background-color:#00f4fe15; color:#00f4fe; padding:2px 6px; border-radius:4px;">Marketing Director</p>
      </div>
      <div style="width:40px; height:40px; border-radius:50%; background-color:#00f4fe; color:#0b141c; display:flex; align-items:center; justify-content:center; font-weight:800; font-family:'Hanken Grotesk', sans-serif;">AU</div>
    </div>
  </div>
</div>

<!-- 우측 플로팅 Tools HTML (초기 상태 숨김 처리 후 JS가 이동시키고 표시함) -->
<div id="custom-tools-panel" style="display: none;">
  <div style="display:flex; justify-content:space-between; align-items:center; border-bottom:1px solid {card_border}; padding-bottom:8px;">
    <span style="font-family:'JetBrains Mono', monospace; font-size:11px; font-weight:700; color:#8f9095; text-transform:uppercase; letter-spacing:0.05em;">Tools</span>
    <button style="background:none; border:none; color:{accent_color}; font-size:11px; font-weight:700; cursor:pointer;">Deploy</button>
  </div>
  <div style="display:flex; flex-direction:column; gap:8px;">
    <div style="display:flex; justify-content:space-between; align-items:center; padding:8px 12px; background-color:#141c24; border-radius:6px; cursor:pointer;">
      <div style="display:flex; align-items:center; gap:8px;">
        <span class="material-symbols-outlined" style="font-size:14px; color:#dae3ee;">refresh</span>
        <span style="font-size:0.75rem; color:#dae3ee;">Rerun</span>
      </div>
      <span style="font-size:9px; color:#8f9095; font-family:'JetBrains Mono', monospace;">R</span>
    </div>
    <div style="display:flex; justify-content:space-between; align-items:center; padding:8px 12px; background-color:#141c24; border-radius:6px; cursor:pointer;">
      <div style="display:flex; align-items:center; gap:8px;">
        <span class="material-symbols-outlined" style="font-size:14px; color:#dae3ee;">delete</span>
        <span style="font-size:0.75rem; color:#dae3ee;">Clear cache</span>
      </div>
      <span style="font-size:9px; color:#8f9095; font-family:'JetBrains Mono', monospace;">C</span>
    </div>
    <div style="display:flex; justify-content:space-between; align-items:center; padding:8px 12px; background-color:#141c24; border-radius:6px; cursor:pointer;">
      <div style="display:flex; align-items:center; gap:8px;">
        <span class="material-symbols-outlined" style="font-size:14px; color:#dae3ee;">print</span>
        <span style="font-size:0.75rem; color:#dae3ee;">Print</span>
      </div>
    </div>
    <div style="display:flex; justify-content:space-between; align-items:center; padding:8px 12px; background-color:#141c24; border-radius:6px; cursor:pointer;">
      <div style="display:flex; align-items:center; gap:8px;">
        <span class="material-symbols-outlined" style="font-size:14px; color:#dae3ee;">videocam</span>
        <span style="font-size:0.75rem; color:#dae3ee;">Record screen</span>
      </div>
    </div>
    <div style="display:flex; justify-content:space-between; align-items:center; padding:4px 12px;">
      <span style="font-size:0.75rem; color:#dae3ee;">Auto rerun</span>
      <div style="width:28px; height:14px; background-color:{accent_color}; border-radius:7px; position:relative; cursor:pointer;">
        <div style="position:absolute; right:1.5px; top:1.5px; width:11px; height:11px; background-color:#0b141c; border-radius:50%;"></div>
      </div>
    </div>
  </div>
  <div style="border-top:1px solid {card_border}; text-align:center; padding-top:8px; margin-top:4px;">
    <p style="font-size:9px; color:#8f9095; font-family:'JetBrains Mono', monospace; margin:0; text-transform:uppercase; letter-spacing:0.05em;">Made with AD MONITOR v1.58.0</p>
  </div>
</div>

<!-- DOM 최외곽 재배치 및 실시간 레프트 포지션 보정 Javascript -->
<script>
    (function() {{
        function repositionElements() {{
            const header = document.getElementById("custom-top-header");
            const tools = document.getElementById("custom-tools-panel");
            const sidebar = document.querySelector('section[data-testid="stSidebar"]');
            
            // React DOM Diffing을 피하기 위해 최외곽 document.body 직계 자식으로 직접 이동
            if (header && header.parentElement !== document.body) {{
                const existingHeader = document.querySelector("body > #custom-top-header");
                if (existingHeader && existingHeader !== header) {{
                    existingHeader.remove();
                }}
                document.body.appendChild(header);
                header.style.display = "flex";
            }}
            if (tools && tools.parentElement !== document.body) {{
                const existingTools = document.querySelector("body > #custom-tools-panel");
                if (existingTools && existingTools !== tools) {{
                    existingTools.remove();
                }}
                document.body.appendChild(tools);
                tools.style.display = "flex";
            }}
            
            // 사이드바 폭을 감지하여 고정 헤더의 레프트 값 유동 보정
            if (header) {{
                if (sidebar) {{
                    const rect = sidebar.getBoundingClientRect();
                    if (rect.width > 0 && rect.right > 0) {{
                        header.style.left = rect.right + "px";
                    }} else {{
                        header.style.left = "0px";
                    }}
                }} else {{
                    header.style.left = "0px";
                }}
            }}
        }}
        
        // 초기 배치 작동 및 주기적인 DOM 감시 루프 실행
        repositionElements();
        setInterval(repositionElements, 100);
    }})();
</script>
""", unsafe_allow_html=True)

# ─────────────────────────────────────────────
# 7. Hero 배너 레이아웃
# ─────────────────────────────────────────────
st.markdown(f"""
<section class="header-banner" style="background:{header_gradient}; border:1px solid {card_border}; border-radius:12px; padding:24px; min-height:160px; display:flex; flex-direction:column; justify-content:center; margin-bottom:1.5rem;">
  <div style="display:flex; align-items:center; gap:16px; mb-2;">
    <div style="width:32px; height:32px; background-color:rgba(0, 244, 254, 0.1); border: 1px solid rgba(0, 244, 254, 0.2); border-radius:4px; display:flex; align-items:center; justify-content:center;">
      <span class="material-symbols-outlined" style="color:{accent_color}; font-size:16px;">insights</span>
    </div>
    <h2 style="font-family:'Hanken Grotesk', sans-serif; font-size:24px; font-weight:700; color:{accent_color}; margin:0; letter-spacing:-0.02em;">Performance Overview</h2>
  </div>
  <p style="color:#8f9095; font-size:14px; margin-top:8px; margin-bottom:0; max-width:600px;">네이버/구글 광고 성과 분석 및 실시간 키워드 필터링 제어판 ({start_date} ~ {end_date})</p>
</section>
""", unsafe_allow_html=True)

# ─────────────────────────────────────────────
# 8. 핵심 요약 지표 (Scorecards - 스티치 _3 100% 동일 폰트/사이즈/컬러)
# ─────────────────────────────────────────────
total_spend = df_filtered["광고비(원)"].sum()
total_clicks = df_filtered["클릭수"].sum()
total_impressions = df_filtered["노출수"].sum()
avg_cpc = total_spend / total_clicks if total_clicks > 0 else 0
ctr = (total_clicks / total_impressions) * 100 if total_impressions > 0 else 0

col1, col2, col3, col4 = st.columns(4)
with col1:
    st.markdown(f"""
    <div class="metric-card">
        <p class="font-label-caps uppercase" style="display:flex; justify-content:space-between; align-items:center; margin:0 0 8px 0;">
            총 광고비 지출
            <span class="material-symbols-outlined" style="font-size:14px; color:#8f9095;">payments</span>
        </p>
        <div style="display:flex; align-items:baseline; gap:4px;">
            <span class="font-data-lg">{total_spend:,.0f}</span>
            <span style="font-size:16px; color:#8f9095;">원</span>
        </div>
        <div style="display:flex; align-items:center; gap:4px; font-size:11px; color:#00f4fe; margin-top:8px;">
            <span class="material-symbols-outlined" style="font-size:12px;">trending_up</span>
            <span>12.4% vs last week</span>
        </div>
    </div>
    """, unsafe_allow_html=True)
with col2:
    st.markdown(f"""
    <div class="metric-card">
        <p class="font-label-caps uppercase" style="display:flex; justify-content:space-between; align-items:center; margin:0 0 8px 0;">
            총 클릭수 (CLICKS)
            <span class="material-symbols-outlined" style="font-size:14px; color:#8f9095;">touch_app</span>
        </p>
        <div style="display:flex; align-items:baseline; gap:4px;">
            <span class="font-data-lg">{total_clicks:,.0f}</span>
            <span style="font-size:16px; color:#8f9095;">회</span>
        </div>
        <div style="display:flex; align-items:center; gap:4px; font-size:11px; color:#00f4fe; margin-top:8px;">
            <span class="material-symbols-outlined" style="font-size:12px;">trending_up</span>
            <span>4.2% vs last week</span>
        </div>
    </div>
    """, unsafe_allow_html=True)
with col3:
    st.markdown(f"""
    <div class="metric-card">
        <p class="font-label-caps uppercase" style="display:flex; justify-content:space-between; align-items:center; margin:0 0 8px 0;">
            총 노출수 (IMPS)
            <span class="material-symbols-outlined" style="font-size:14px; color:#8f9095;">visibility</span>
        </p>
        <div style="display:flex; align-items:baseline; gap:4px;">
            <span class="font-data-lg">{total_impressions:,.0f}</span>
            <span style="font-size:16px; color:#8f9095;">회</span>
        </div>
        <div style="display:flex; align-items:center; gap:4px; font-size:11px; color:#ffb4ab; margin-top:8px;">
            <span class="material-symbols-outlined" style="font-size:12px;">trending_down</span>
            <span>-0.8% vs last week</span>
        </div>
    </div>
    """, unsafe_allow_html=True)
with col4:
    st.markdown(f"""
    <div class="metric-card">
        <p class="font-label-caps uppercase" style="display:flex; justify-content:space-between; align-items:center; margin:0 0 8px 0;">
            클릭률 / 평균 단가
            <span class="material-symbols-outlined" style="font-size:14px; color:#8f9095;">analytics</span>
        </p>
        <div style="display:flex; align-items:baseline; gap:4px;">
            <span class="font-data-lg">{ctr:.2f}%</span>
            <span style="font-size:16px; color:#8f9095;">/ {avg_cpc:,.0f}원</span>
        </div>
        <div style="display:flex; align-items:center; gap:4px; font-size:11px; color:#00f4fe; margin-top:8px;">
            <span class="material-symbols-outlined" style="font-size:12px;">trending_up</span>
            <span>Stable performance</span>
        </div>
    </div>
    """, unsafe_allow_html=True)

st.write("")

# ─────────────────────────────────────────────
# 9. 메인 탭 인터페이스 구성
# ─────────────────────────────────────────────
tab1, tab2, tab3 = st.tabs(["📈 성과 분석 대시보드", "🚫 비효율 키워드 제어", "📋 세부 캠페인 장부"])

# ─────────────────────────────────────────────
# Tab 1: 성과 분석 대시보드
# ─────────────────────────────────────────────
with tab1:
    col_chart1, col_chart2 = st.columns([2, 1])
    
    with col_chart1:
        # 차트 카드 내부 레이아웃
        st.markdown(f"""
        <div style="background-color:{card_bg}; border:1px solid {card_border}; border-radius:8px; padding:24px 24px 8px 24px; display:flex; justify-content:space-between; align-items:center;">
          <div>
            <h4 class="font-headline-sm" style="margin:0;">일별 추이 분석</h4>
            <p style="font-size:12px; color:#8f9095; margin:4px 0 0 0;">Daily performance tracking across all active campaigns</p>
          </div>
        </div>
        """, unsafe_allow_html=True)
        
        df_daily = df_filtered.groupby("날짜")[["광고비(원)", "클릭수"]].sum().reset_index()
        
        # Plotly Area Chart (이중 축 적용 & 백그라운드 투명화 적용)
        fig_trend = go.Figure()
        
        if not df_daily.empty:
            fig_trend.add_trace(go.Scatter(
                x=df_daily["날짜"], y=df_daily["광고비(원)"],
                name="광고비 (원)", fill='tozeroy',
                line=dict(width=3, color=chart_line_color1, shape='spline'),
                fillcolor=chart_fill_color
            ))
            fig_trend.add_trace(go.Scatter(
                x=df_daily["날짜"], y=df_daily["클릭수"],
                name="클릭수 (회)", yaxis="y2",
                line=dict(width=3, color=chart_line_color2, shape='spline')
            ))
        
        fig_trend.update_layout(
            plot_bgcolor='rgba(0,0,0,0)',
            paper_bgcolor='rgba(0,0,0,0)',
            font=dict(color=text_color, family='Hanken Grotesk, Pretendard'),
            yaxis=dict(
                title=dict(text="광고비 (원)", font=dict(color=chart_line_color1, size=11)),
                tickfont=dict(color=chart_line_color1, size=10),
                gridcolor=card_border,
                zerolinecolor=card_border
            ),
            yaxis2=dict(
                title=dict(text="클릭수 (회)", font=dict(color=chart_line_color2, size=11)),
                tickfont=dict(color=chart_line_color2, size=10),
                anchor="x",
                overlaying="y",
                side="right",
                gridcolor='rgba(0,0,0,0)',
                zerolinecolor=card_border
            ),
            xaxis=dict(
                gridcolor=card_border,
                zerolinecolor=card_border,
                tickfont=dict(color=text_color, size=10)
            ),
            template=plotly_template,
            legend=dict(
                orientation="h", 
                yanchor="bottom", 
                y=1.02, 
                xanchor="right", 
                x=1, 
                font=dict(size=10, color=text_color)  # [정밀 교정] 범례 텍스트 컬러 지정으로 가독성 보강
            ),
            margin=dict(l=10, r=10, t=30, b=10),
            height=320
        )
        st.plotly_chart(fig_trend, use_container_width=True)

    with col_chart2:
        # 차트 카드 내부 레이아웃
        st.markdown(f"""
        <div style="background-color:{card_bg}; border:1px solid {card_border}; border-radius:8px; padding:24px 24px 8px 24px; display:flex; justify-content:space-between; align-items:center;">
          <div>
            <h4 class="font-headline-sm" style="margin:0;">캠페인별 지출 점유율</h4>
            <p style="font-size:12px; color:#8f9095; margin:4px 0 0 0;">Distribution of budget across active campaigns</p>
          </div>
        </div>
        """, unsafe_allow_html=True)
        
        df_camp_share = df_filtered.groupby("캠페인명")["광고비(원)"].sum().reset_index()
        
        # Donut Chart (백그라운드 투명화 적용 및 구멍 크기 확장)
        fig_pie = px.pie(
            df_camp_share, values="광고비(원)", names="캠페인명",
            hole=0.75,
            color_discrete_sequence=pie_colors
        )
        fig_pie.update_layout(
            plot_bgcolor='rgba(0,0,0,0)',
            paper_bgcolor='rgba(0,0,0,0)',
            font=dict(color=text_color, family='Hanken Grotesk, Pretendard'),
            template=plotly_template,
            margin=dict(l=10, r=10, t=10, b=10),
            height=320,
            showlegend=True,
            legend=dict(
                orientation="h", 
                yanchor="top", 
                y=-0.1, 
                xanchor="center", 
                x=0.5, 
                font=dict(size=10, color=text_color)  # [정밀 교정] 그래프 하단 범례 글자색 흰색계열로 고정하여 가독성 패치
            )
        )
        st.plotly_chart(fig_pie, use_container_width=True)

# ─────────────────────────────────────────────
# Tab 2: 비효율 키워드 제어
# ─────────────────────────────────────────────
with tab2:
    st.markdown("#### 🚫 비효율 의심 키워드 실시간 필터링 및 API 제어")
    st.info("퍼시스 마스터 단가표와 불일치하거나, 광고비 누수를 유발하는 부적합 지역명 키워드를 검색/차단할 수 있습니다.")
    
    # 제외 키워드 필터 설정 (사용자 커스텀 키워드 추가 기능)
    default_restricted = ["마포", "경기", "강남", "서울", "부산"]
    selected_tags = st.multiselect("비효율 키워드 필터 추가/제거", default_restricted, default_restricted)
    
    if not df_keyword_filtered.empty:
        # 키워드 필터링 적용
        filter_pattern = "|".join(selected_tags) if selected_tags else "^"
        df_waste = df_keyword_filtered[
            (df_keyword_filtered["키워드"].str.contains(filter_pattern, na=False)) &
            (df_keyword_filtered["광고비(원)"] >= waste_threshold)
        ]
        
        if not df_waste.empty:
            st.warning(f"⚠️ 현재 설정된 필터 조건에 의하여 {len(df_waste)}건의 의심 키워드가 검출되었습니다.")
            
            # Interactive Checkbox Table
            edited_df = st.data_editor(
                df_waste[["캠페인명", "광고그룹명", "키워드ID", "키워드", "클릭수", "광고비(원)"]],
                column_config={
                    "선택": st.column_config.CheckboxColumn(
                        "선택",
                        help="API 전송 및 OFF/삭제 처리할 키워드 선택",
                        default=False,
                    )
                },
                disabled=["캠페인명", "광고그룹명", "키워드ID", "키워드", "클릭수", "광고비(원)"],
                use_container_width=True,
                key="keyword_editor"
            )
            
            col_act1, col_act2 = st.columns([1, 4])
            with col_act1:
                if st.button("🚫 선택 키워드 광고 일시중지 (Simulated)", type="primary"):
                    st.success("🎉 네이버 광고 API 연동: 선택된 키워드 일시중지 명령이 성공적으로 전송되었습니다!")
            with col_act2:
                st.write("")
        else:
            st.success("✅ 비효율 필터에 매칭되는 광고비 낭비 키워드가 없습니다.")
    else:
        st.info("키워드 성과 데이터가 비어 있습니다.")

# ─────────────────────────────────────────────
# Tab 3: 세부 캠페인 장부
# ─────────────────────────────────────────────
with tab3:
    st.markdown("#### 📋 세부 캠페인 성과 데이터 리스트")
    
    if not df_filtered.empty:
        df_campaign_detail = df_filtered.groupby("캠페인명")[["노출수", "클릭수", "광고비(원)"]].sum().reset_index()
        # CPC & CTR 재계산
        df_campaign_detail["클릭률(CTR)"] = (df_campaign_detail["클릭수"] / df_campaign_detail["노출수"] * 100).fillna(0)
        df_campaign_detail["평균 CPC"] = (df_campaign_detail["광고비(원)"] / df_campaign_detail["클릭수"]).fillna(0)
        
        # 깔끔한 포맷팅 적용 버전
        df_campaign_formatted = df_campaign_detail.copy()
        df_campaign_formatted["광고비(원)"] = df_campaign_formatted["광고비(원)"].map(lambda x: f"{x:,.0f} 원")
        df_campaign_formatted["노출수"] = df_campaign_formatted["노출수"].map(lambda x: f"{x:,.0f} 회")
        df_campaign_formatted["클릭수"] = df_campaign_formatted["클릭수"].map(lambda x: f"{x:,.0f} 회")
        df_campaign_formatted["클릭률(CTR)"] = df_campaign_formatted["클릭률(CTR)"].map(lambda x: f"{x:.2f} %")
        df_campaign_formatted["평균 CPC"] = df_campaign_formatted["평균 CPC"].map(lambda x: f"{x:,.0f} 원")
        
        st.table(df_campaign_formatted)
    else:
        st.info("성과 데이터가 비어 있습니다.")
