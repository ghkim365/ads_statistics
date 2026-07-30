# 구글/네이버 광고 통합 분석 및 시각화 구축 가이드

본 문서는 n8n을 사용하지 않고 **[구글 애널리틱스 4 (GA4) + 네이버 광고 UTM 파라미터 + 파이썬을 통한 네이버 비용 수집 + 루커 스튜디오]**를 결합하여 자동 광고 대시보드를 구축하는 프로세스 가이드입니다. 

이 문서는 실무 적용을 위한 **상세 가이드(Markdown)**와 사내 공유 및 보고를 위한 **PPT 기획 초안(PPT Text)** 두 영역으로 나뉩니다.

---

# [PART 1] 광고 데이터 통합 및 시각화 구축 상세 가이드 (Markdown)

## 1. 시스템 아키텍처 개요

전체 데이터 흐름은 **유입/전환 추적 영역**과 **비용 데이터 수집 영역**으로 나뉘며, 최종적으로 **루커 스튜디오(Looker Studio)**에서 병합(Blending)되어 표현됩니다.

```mermaid
flowchart TD
    subgraph Track [1. 유입 및 전환 추적]
        GoogleAds[구글 검색/디스플레이 광고] -->|gclid 자동 태깅| GA4[Google Analytics 4]
        NaverAds[네이버 검색 광고] -->|UTM 수동 태깅| GA4
    end

    subgraph Cost [2. 매체 광고비 수집]
        NaverAPI[네이버 광고 API] -->|Python Script| Sheet[(구글 스프레드시트)]
    end

    subgraph Viz [3. 데이터 통합 및 시각화]
        GA4 -->|GA4 커넥터| Looker[루커 스튜디오 대시보드]
        Sheet -->|Sheets 커넥터| Looker
        Looker -->|통합| Dashboard[통합 ROAS 대시보드]
    end
```

---

## 2. UTM 태깅 표준 설계 가이드

네이버 광고 클릭 시 GA4에서 이를 명확히 분별할 수 있도록 네이버 광고 관리시스템의 **랜딩 페이지 URL** 뒤에 아래 표준에 맞추어 UTM 파라미터를 부착합니다.

### 2.1. UTM 파라미터 구조
| 파라미터명 | 권장 설정값 | 설명 | 예시 |
| :--- | :--- | :--- | :--- |
| **utm_source** | `naver` | 트래픽 소스 (매체명) | `naver` |
| **utm_medium** | `cpc` | 트래픽 매체 (광고 형태) | `cpc` (검색광고), `display` (성과형 디스플레이) |
| **utm_campaign** | `{campaign_name}` | 집행 캠페인명 | `brand_search` (브랜드 검색) |
| **utm_term** | `{keyword}` | 네이버 광고 노출 키워드 (치환 변수 사용 추천) | `naver_clean` (네이버 자동치환 변수 사용 가능) |

### 2.2. 네이버 키워드 광고 URL 설정 예시
네이버 검색광고의 각 소재(또는 키워드) 랜딩 URL을 다음과 같이 설정합니다.
```
https://yourdomain.com/?utm_source=naver&utm_medium=cpc&utm_campaign=powerlink&utm_term={keyword}
```
> **Tip (네이버 치환 변수)**: 네이버 광고 시스템에서 URL 뒤에 `{keyword}`를 그대로 적으면, 유저가 실제 네이버에서 검색하고 들어온 키워드명이 자동으로 변환되어 GA4에 수집됩니다.

---

## 3. 파이썬을 이용한 네이버 광고비 수집 및 구글 시트 적재

네이버 광고 API를 통해 광고비(Cost)와 노출수(Impressions), 클릭수(Clicks)를 조회한 뒤, 구글 스프레드시트에 자동으로 기록하는 자동화 스크립트 흐름입니다.

### 3.1. 네이버 광고 API 서명 생성 및 조회 프로세스
네이버 광고 API는 호출 시 보안을 위해 매번 HMAC-SHA256 기반의 Signature 헤더를 만들어야 합니다.

```python
import time
import hmac
import hashlib
import base64
import requests

def generate_signature(api_key, secret_key, customer_id, method, uri):
    timestamp = str(round(time.time() * 1000))
    message = f"{timestamp}.{method}.{uri}"
    
    # HMAC-SHA256 서명 생성
    signature = base64.b64encode(
        hmac.new(
            secret_key.encode('utf-8'),
            message.encode('utf-8'),
            hashlib.sha256
        ).digest()
    ).decode('utf-8')
    
    return {
        "X-Timestamp": timestamp,
        "X-API-KEY": api_key,
        "X-Customer": str(customer_id),
        "X-Signature": signature
    }
```

### 3.2. 구글 스프레드시트 API 연동 (서비스 계정 방식)
공통 스킬(`google_sheets_service_account`)을 참고하여 아래 경로의 서비스 계정 키를 사용해 매일 데이터를 구글 시트에 업데이트합니다.
* **자격증명 경로**: `D:\Antigravity\credentials\ghkim\ghkim_credentials.json`
* **구글 시트 구조**:
  | 날짜 (A) | 매체 (B) | 캠페인 (C) | 노출수 (D) | 클릭수 (E) | 광고비 (F) |
  | :--- | :--- | :--- | :--- | :--- | :--- |
  | 2026-07-27 | naver | powerlink | 15,200 | 340 | 120,500 |

---

## 4. 루커 스튜디오 (Looker Studio) 통합 대시보드 구축

루커 스튜디오에서 서로 다른 3가지 소스를 하나로 융합하여 종합 대시보드를 생성하는 절차입니다.

### 4.1. 데이터 소스 추가 (Data Source Connection)
1. **Google Ads**: 구글 계정으로 로그인 후 대상 구글 광고 계정을 다이렉트로 연결합니다.
2. **Google Analytics 4 (GA4)**: 우리 웹사이트의 GA4 속성을 연결합니다.
3. **Google Sheets**: 파이썬이 네이버 광고 데이터를 쌓아놓은 스프레드시트를 연결합니다.

### 4.2. 데이터 혼합 (Data Blending)
매체별 광고비와 전환 성과를 비교하기 위해 루커 스튜디오의 **"데이터 혼합 (Blend Data)"** 기능을 이용합니다.

* **조인 조건 (Join Key)**: `Date (날짜)`
* **병합 테이블 1 (구글 광고)**:
  * 측정기준: `Date`
  * 측정항목: `Cost (광고비)`, `Impressions (노출수)`, `Clicks (클릭수)`
* **병합 테이블 2 (구글 시트 - 네이버 광고)**:
  * 측정기준: `Date`
  * 측정항목: `광고비`, `노출수`, `클릭수`
* **병합 테이블 3 (GA4 - 전환 데이터)**:
  * 측정기준: `Date`, `Session source / medium`
  * 측정항목: `Conversions (전환수)`, `Total Revenue (총 매출)`

### 4.3. 계산된 필드 생성 (Calculated Fields)
통합 대시보드에서 전사 광고 효율을 한눈에 보기 위한 계산식을 만듭니다.
* **총 광고비 (Total Spend)**: `SUM(Google Ads Cost) + SUM(네이버 광고비)`
* **총 ROAS**: `SUM(GA4 Total Revenue) / (SUM(Google Ads Cost) + SUM(네이버 광고비)) * 100`

---

# [PART 2] 보고 및 기획용 PPT 슬라이드 구성안 (PPT Text)

---

### [슬라이드 1] 표지
* **슬라이드 제목**: 데이터 수집 효율화를 위한 멀티채널 광고 데이터 통합 분석 구축안
* **부제**: n8n 없는 GA4 및 루커 스튜디오 기반의 리스크 최소화 모델
* **작성자**: 마케팅 자동화 담당
* **작성일**: 2026년 7월

---

### [슬라이드 2] 현황 및 구축 방향성 (Background & Objective)
* **현황 및 문제점**:
  * 구글 광고 보고서의 복잡성으로 인해 즉각적인 의사결정의 어려움 발생.
  * 구글 광고와 네이버 광고의 성과 지표가 파편화되어 수작업 비교 공수 낭비.
  * n8n 사용 배제로 인해 복잡한 워크플로우 솔루션 대신 가벼운 통합 모델 필요.
* **해결 방향성**:
  * **유입 추적 일원화**: 네이버 광고에 UTM 태깅 표준을 적용하여 **GA4**로 유입/전환 성과 단일 창구 통합.
  * **비용 자동 수집**: 파이썬 스크립트를 통해 네이버 광고 API에서 매일 광고비 데이터를 추출하여 구글 스프레드시트에 자동 적재.
  * **무료 시각화**: **루커 스튜디오(Looker Studio)**를 활용하여 추가 비용 없이 실시간 광고 대시보드 구축.

---

### [슬라이드 3] 전체 데이터 파이프라인 (System Data Flow)
* **슬라이드 내용 (시각화 배치용)**:
  * **[1단계: 태깅 & 추적]** 네이버 광고 URL 표준화 (UTM 적용) $\rightarrow$ 사용자 방문 시 GA4가 유입 소스별로 자동 집계.
  * **[2단계: 광고비 수집]** 로컬 파이썬 스크립트 실행 $\rightarrow$ 네이버 광고 API 호출 $\rightarrow$ 구글 시트 서비스 계정 연동 $\rightarrow$ 구글 스프레드시트 자동 업데이트.
  * **[3단계: 시각화]** 루커 스튜디오에서 `구글 광고 API` + `구글 시트(네이버)` + `GA4` 3개 소스를 "날짜(Date)" 기준으로 데이터 혼합(Data Blending).

---

### [슬라이드 4] 네이버 광고 UTM 표준 설계 가이드 (UTM Standard)
* **목적**: 매체별/키워드별 유입 성과 분석의 신뢰성 확보
* **주요 설정 표준**:
  * `utm_source`: `naver`로 통일 (대소문자 구분 주의)
  * `utm_medium`: `cpc`로 통일
  * `utm_campaign`: 광고 그룹 또는 캠페인명 매핑 (예: `powerlink_brand`)
  * `utm_term`: 네이버 검색광고 자동 치환 변수인 `{keyword}` 적용
* **기대 효과**: 
  * 어떤 키워드를 검색해서 들어온 사용자가 최종 구매/문의(전환)를 완료했는지 GA4 상에서 구글 광고 키워드와 함께 다이렉트로 교차 비교 가능.

---

### [슬라이드 5] 비용 수집 자동화 및 구글 시트 동기화 (Python & Google Sheet)
* **네이버 API 연동**:
  * API 호출 시 매번 SHA256 서명값(Signature)을 생성하여 헤더 인증을 우회 및 호출 성공.
  * 일별 노출수, 클릭수, 광고비 데이터를 로컬 스크립트로 안전하게 획득.
* **구글 시트 적재 방식 (구글 서비스 계정 활용)**:
  * 별도의 웹 인증(OAuth) 및 Google Apps Script(GAS) 개발 불필요.
  * `ghkim_credentials.json` 자격증명 파일을 사용해 백엔드에서 스프레드시트에 직접 쓰기 수행.
  * 시트의 특정 탭(예: `naver_raw_data`)에 매일의 데이터를 누적 기록.

---

### [슬라이드 6] 루커 스튜디오 기반 통합 대시보드 설계 (Dashboard Mockup)
* **대시보드 핵심 구성 요소**:
  1. **기간 필터 (Date Range Picker)**: 전일, 최근 7일, 이번 달 등의 조건에 따른 필터링 기능.
  2. **통합 ROAS 스코어카드**: 구글 광고비와 네이버 광고비를 합산한 총 비용 대비 GA4 매출액/전환수 비율 자동 계산.
  3. **매체별 점유율 그래프**: 원형 차트(Pie Chart)를 활용해 네이버 vs 구글의 광고비 지출 및 전환 기여도 비교.
  4. **키워드 성과 리스트**: 구글 Ads 키워드 성과와 네이버 UTM 키워드 성과를 통합 정렬하여 고효율/저효율 키워드 판별.

---

### [슬라이드 7] 기대 효과 및 향후 로드맵 (Expected Effects)
* **기대 효과**:
  * **비용 절감**: n8n이나 유료 대시보드 솔루션 구독료 불필요 (100% 무료 도구 조합).
  * **업무 리소스 감축**: 매일 수동으로 광고 채널별 대시보드에 로그인하여 엑셀을 다운로드하고 합산하던 반복 작업 완전 제거.
  * **정교한 성과 추적**: 유입 키워드 단위까지 상세 추적이 가능하여 불필요한 광고비 낭비 차단.
* **향후 단계별 실행 계획**:
  1. **1주차**: 네이버 광고 UTM 링크 전체 세팅 및 GA4 연동 테스트.
  2. **2주차**: 네이버 광고 API 연동 파이썬 스크립트 작성 및 구글 시트 연동 자동화.
  3. **3주차**: 루커 스튜디오 데이터 혼합 및 대시보드 레이아웃 세팅, 최종 보고서 검증.
