# ads_statistics 디렉토리 구조 보고서

## 1. 프로젝트 개요
- **프로젝트명**: ads_statistics
- **목적**: n8n을 활용한 구글/네이버 광고 통계 자동 리포트 및 AI 키워드 추천 시스템

## 2. 주요 폴더 및 파일 구성

### [Root Directory]
- `ads_statistics_완결판.json`: 최신 n8n 워크플로우 내보내기 파일. (구글/네이버 통합 및 AI 분석 포함)
- `ads_statistics.json`: 초기 버전 워크플로우 파일.
- `ads_statistics 플로우 가이드.txt`: 프로젝트 설계 의도 및 운영 가이드라인 문서.
- `ads_statistics 플로우 가이드.docx`: 가이드 문서의 워드 버전.

### `_COMMON/`
- 마케팅 데이터 처리에 필요한 공용 자산 및 자격 증명(Credentials) 관리 폴더.
- `credentials/`: 각 API별 자격 증명 보관.
- `oauth/`: OAuth2 인증 관련 토큰 관리.

### `_AI_DATA/`
- 안티그래비티 시스템의 환경 설정 및 대화 로그 백업 데이터 저장소.
- `brain/`: AI의 사고 과정 및 작업 내역 히스토리.
- `conversations/`: 유저와의 대화 로그 데이터.

### `workflow/`
- `ads_statistics_작업내용_정리_YYYYMMDD_HHMM.md`: 정기 작업 요약 보고서 저장 위치.

### `directory/`
- `ads_statistics_디렉토리_구조_YYYYMMDD_HHMM.md`: 본 보고서를 포함한 구조 분석 문서 저장 위치.

---
*R디렉토리_정리 명령어를 통해 자동 생성되었습니다.*
