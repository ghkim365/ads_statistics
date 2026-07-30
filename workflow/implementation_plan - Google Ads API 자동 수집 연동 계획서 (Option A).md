# Google Ads API 자동 수집 연동 계획서 (Option A - 초절약 아키텍처)

Google Ads API를 활용하여 광고 성과 데이터를 자동으로 매일 구글 스프레드시트에 수집 및 누적하고, 대시보드([dashboard.py](file:///d:/Antigravity/ads_statistics/dashboard.py))에 통합 표출하는 구현 계획입니다. 본 계획서는 AI 에이전트의 토큰 소모량을 극소화하는 **초절약 아키텍처**를 기준으로 작성되었습니다.

---

## 1. 초절약 아키텍처 핵심 요약
* **수집 방식**: 복잡하고 무거운 공식 Google Ads SDK 라이브러리를 사용하지 않고, 파이썬 기본 `requests` 라이브러리로 구글 광고 REST API를 직접 호출(Direct HTTP Request)하여 필요한 핵심 지표만 수집합니다.
* **대시보드 기능 보장**: 수집된 데이터는 기존 네이버 광고 시트 구조와 완벽히 호환되므로, 기능 구현 및 대시보드 리포팅 품질에는 아무런 영향을 주지 않고 동일한 결과를 냅니다.

---

## 2. Quota (API 토큰) 예상 사용량 및 비용

| 구분 | 구글 광고 API Quota (서버 토큰) | AI 에이전트 Quota (구현 시 토큰 소진량) |
| :--- | :--- | :--- |
| **소진 예상량** | **일 2 ~ 5회 호출** (허용량 15,000회 대비 0.03% 미만 사용) | **약 30,000 ~ 45,000 토큰** (기존 대비 **75% 이상 절감**) |
| **비용** | **100% 무료** (Google Ads API Basic Access 기본 제공) | 사용 중인 AI 서비스 쿼타 극소량 소모 (수센트 수준) |

---

## 3. 구현 소요 시간 및 타임라인

* **구글 개발자 승인 대기 시간**: **영업일 기준 1일 ~ 3일** (구글 광고 관리자 계정 MCC에서 개발자 토큰 자동 승인 대기 시간)
* **AI 에이전트 실제 코딩 구현 시간**: **약 3분 ~ 5분** (경량 REST API 스크립트 작성 및 대시보드 연동 병합)

---

## 4. 데이터 흐름도 (Data Flow)

```mermaid
graph TD
    subgraph Google Ads API (REST)
        A[Google Ads Server] -->|Direct HTTP POST| B(google_ads_collector.py)
    end
    subgraph Naver Ads API
        C[Naver Ads Server] -->|Daily Sync| D(naver_ads_collector.py)
    end
    B -->|Upload Raw Data| E[Google Spreadsheet]
    D -->|Upload Raw Data| E
    E -->|Read and Merge Data| F(dashboard.py - Streamlit)
```

---

## 5. 상세 작업 범위

### ① [NEW] [google_ads_collector.py](file:///d:/Antigravity/ads_statistics/google_ads_collector.py) (약 70라인 내외 경량 구현)
* 파이썬의 `requests` 모듈을 이용하여 구글 광고 API의 `searchStream` 또는 `search` 엔드포인트로 JSON 페이로드를 직접 전송합니다.
* 매일 새벽 전일의 구글 광고 성과(날짜, 캠페인명, 노출수, 클릭수, 광고비)를 가져와 구글 스프레드시트의 `google_raw_data` 시트에 적재합니다.

### ② [MODIFY] [dashboard.py](file:///d:/Antigravity/ads_statistics/dashboard.py)
* 구글 스프레드시트에서 네이버 광고 시트(`naver_raw_data`)와 구글 광고 시트(`google_raw_data`)를 함께 로드합니다.
* 두 데이터를 `매체(channel)` 구분 컬럼을 추가하여 하나의 데이터프레임으로 병합(Concat)합니다.
* 사용자가 사이드바에서 "구글 광고", "네이버 광고", "전체"를 변경하면 해당 필터 기준에 맞춰 일별 추이와 점유율 도넛 차트가 즉각 갱신되도록 연동합니다.

---

## 6. 승인 후 내일 오전 진행할 사전 준비물 (가이드)
작업 시작 시 다음 정보들이 필요합니다. 내일 오전 세션이 시작되면 아래 발급 단계를 친절하게 에스코트해 드리겠습니다.
1. **Google Ads Developer Token** (구글 광고 관리자 계정의 API 센터에서 복사 가능)
2. **GCP 프로젝트 OAuth2 Client ID & Client Secret** (구글 클라우드 콘솔에서 발급)
3. **OAuth2 Refresh Token** (구글 광고 계정 접근 허용 토큰)
