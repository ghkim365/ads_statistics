# Google Ads Scripts 연동 가이드
**작성일**: 2026-07-31 | **적용 프로젝트**: ads_statistics (AD MONITOR 대시보드)

> Google Ads API Developer Token 승인 없이, 구글 광고 계정 내장 **Apps Script** 환경만으로 전일 캠페인 성과 데이터를 구글 스프레드시트에 자동 누적 저장하는 방법입니다.

---

## 1. 연동 개요

| 항목 | 내용 |
|---|---|
| **방식** | Google Ads Scripts (계정 내장 Apps Script) |
| **Developer Token** | 불필요 (계정 접근 권한만 있으면 됨) |
| **수집 주기** | 매일 오전 자동 실행 (일정 등록) |
| **수집 단위** | 캠페인별 일별 성과 (노출수, 클릭수, 광고비) |
| **저장 위치** | 구글 스프레드시트 → `google_raw_data` 시트 |
| **데이터 컬럼** | 날짜, 캠페인ID, 캠페인명, 노출수, 클릭수, 광고비(원) |

---

## 2. 사전 준비

### 2.1. 필요한 것
- **구글 광고 계정 접속 권한** (광고주 계정 레벨, MCC 아님)
- **구글 스프레드시트** (데이터를 저장할 시트)
- **스프레드시트 공유 설정**: 스크립트를 실행하는 구글 계정에 **편집자** 권한 부여

> ⚠️ **중요**: 스크립트는 광고주 계정(예: `opc4546@gmail.com`) 기준으로 실행됩니다.  
> 스프레드시트가 다른 구글 계정(예: `ghkim365@gmail.com`) 소유라면,  
> 반드시 광고주 계정에 **편집자** 권한으로 공유해야 합니다.

### 2.2. 스프레드시트 공유 방법
1. 대상 구글 스프레드시트 열기
2. 우측 상단 **[공유]** 버튼 클릭
3. 광고주 계정 이메일 입력 (예: `opc4546@gmail.com`)
4. 권한: **편집자** 선택 → **[보내기]**

---

## 3. 스크립트 등록 절차

### Step 1 - 광고주 계정으로 전환
> MCC(관리자 계정)가 아닌 **실제 광고주 계정**으로 전환 후 진행합니다.

### Step 2 - 스크립트 메뉴 진입
> `도구 및 설정` → `일괄 작업` → **`스크립트`** → **[+]** 버튼

### Step 3 - 스크립트 이름 지정
```
AD_MONITOR_구글광고_일별수집
```

### Step 4 - 코드 붙여넣기
`google_ads_script.js` 파일 전체 내용을 에디터에 붙여넣기

**설정값 수정** (코드 상단):
```javascript
var SPREADSHEET_ID = "여기에_스프레드시트_ID_입력";
var SHEET_NAME = "google_raw_data";  // 시트 탭 이름
```
> 스프레드시트 ID는 URL에서 확인:  
> `https://docs.google.com/spreadsheets/d/[여기가 ID]/edit`

### Step 5 - 저장 및 테스트 실행
1. **[저장 후 실행]** 버튼 클릭
2. 권한 요청 팝업 → **[허용]** 클릭 (구글 계정 선택)
3. **[로그]** 탭에서 결과 확인

**정상 수집 시 로그 예시**:
```
[시작] 수집 대상 날짜: 2026-07-30
  · fursys-store | 노출: 794 | 클릭: 91 | 광고비: 32048원
[완료] 1개 캠페인 데이터를 시트에 저장했습니다.
  시트: google_raw_data
```

### Step 6 - 자동 실행 일정 등록
1. 스크립트 저장 후 **[일정]** 탭 클릭
2. **[+ 일정 추가]** 클릭
3. 실행 빈도: **매일** / 시간: **오전 7~8시**
4. **[저장]** 클릭

---

## 4. 수집 데이터 스키마

| 컬럼명 | 데이터 타입 | 예시값 | 설명 |
|---|---|---|---|
| 날짜 | String | `2026-07-30` | 전일 날짜 (YYYY-MM-DD) |
| 캠페인ID | String | `12345678` | 구글 광고 캠페인 고유 ID |
| 캠페인명 | String | `fursys-store` | 구글 광고 캠페인 이름 |
| 노출수 | Integer | `794` | 해당 날짜 광고 노출 횟수 |
| 클릭수 | Integer | `91` | 해당 날짜 광고 클릭 횟수 |
| 광고비(원) | Integer | `32048` | 해당 날짜 실제 소진 광고비 (원) |

> **광고비 단위 변환**: 구글 광고 내부는 마이크로 단위(`cost_micros`) 사용.  
> 1,000,000 마이크로 = 1원. 스크립트에서 자동 변환하여 저장합니다.

---

## 5. GAQL 쿼리 설명

```sql
SELECT
  campaign.id,
  campaign.name,
  metrics.impressions,
  metrics.clicks,
  metrics.cost_micros
FROM campaign
WHERE segments.date = 'YYYY-MM-DD'
  AND campaign.status != 'REMOVED'
  AND metrics.impressions > 0
ORDER BY campaign.name
```

| 조건 | 이유 |
|---|---|
| `campaign.status != 'REMOVED'` | 삭제된 캠페인 제외 |
| `metrics.impressions > 0` | 노출 없는 캠페인(비집행) 제외 |

---

## 6. 트러블슈팅

| 오류 메시지 | 원인 | 해결 방법 |
|---|---|---|
| `You do not have permission to access the requested document.` | 스프레드시트에 실행 계정 권한 없음 | 스프레드시트 공유 → 실행 계정(편집자) 추가 |
| `[변경사항 없이 완료됨]` | MCC 레벨에서 실행했거나, 어제 광고 집행 없음 | 광고주 계정으로 전환 후 재실행 |
| `[건너뜀] 데이터가 이미 존재합니다.` | 오늘 이미 실행됨 (정상) | 중복 방지 로직 정상 작동 |
| `[경고] 수집된 데이터가 없습니다.` | 해당 날짜 광고 집행 없음 | 광고 집행 여부 확인 |

---

## 7. 참조 파일

| 파일 | 설명 |
|---|---|
| [google_ads_script.js](file:///d:/Antigravity/ads_statistics/google_ads_script.js) | 스크립트 소스 코드 (중복 덮어쓰기 & 자동 정렬 적용) |
| [naver_ads_collector.py](file:///d:/Antigravity/ads_statistics/naver_ads_collector.py) | 네이버 광고 수집 (동일 스프레드시트 구조 참조) |
| [구글 스프레드시트](https://docs.google.com/spreadsheets/d/1U0a_qiRe7128fkV-10FtdqvVk42QQiKrglxH-rIkHxg) | ads_statistics 데이터 저장소 |
