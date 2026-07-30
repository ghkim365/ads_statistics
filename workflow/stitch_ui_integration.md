# 🎨 Stitch UI 디자인 적용 가이드 및 작업 내역 보고서

본 문서는 네이버/구글 광고 통합 분석 로컬 대시보드의 프론트엔드 리뉴얼 과정에서 수립된 **Stitch UI 가이드라인** 및 **지금까지 진행된 디자인 동기화 작업 내역**을 정리한 문서입니다. 추후 추가적인 UI 정밀 보정을 진행할 때 본 문서를 기준으로 이어서 작업을 진행합니다.

---

## 📌 우선 적용 대상 Stitch UI 디자인 샘플

대시보드 디자인 리뉴얼 시 아래의 Stitch 시안 4종을 우선적으로 참고하여 화면을 일치시킵니다.

1. **`_3/code.html` (★ 핵심 시안)**
   * **다크 모드 디자인 시스템**의 기본 바탕이자 중심 뼈대
   * 브랜드 로고 및 텍스트 조합(`AD MONITOR` + 아이콘) 최상단 배치
   * 우측 플로팅 도구 패널(Tools) 및 상단 고정 헤더 앱 바 스타일링 가이드 적용
2. **`_2/code.html`**
   * 상세 캠페인 리포트(리스트형 및 도넛 그래프 배치) 스타일 및 색상 활용
3. **`_4/code.html`**
   * 와이드 데스크탑 리포트 뷰 레이아웃 가이드
4. **`_5/code.html`**
   * 자동화 비효율 임계값 설정 제어판 전용 요소 참고

---

## 🛠 지금까지 진행된 Stitch UI 동기화 작업 내역

### 1. 전역 스타일 및 디자인 테마 구축 (`_3` 스펙 기준)
* **색상 팔레트 완벽 매핑**:
  * 메인 배경색: `#0b141c` (Deep Slate Blue)
  * 카드 및 보조 컨테이너 배경색: `#182028` (Dark Charcoal-Blue)
  * 사이드바 배경색: `#141c24` (Deep Charcoal)
  * 대표 액센트 컬러: `#00f4fe` (Cyan)
  * 보더 및 구분선 색상: `#30363D`
* **폰트 및 타이포그래피**:
  * 대시보드 메인 폰트를 **Hanken Grotesk** 및 **JetBrains Mono**로 통일
  * 요약 지표 카드의 텍스트 크기와 자간을 시안에 맞게 섬세하게 교정하여 가독성 증대 (숫자 32px, 단위 16px, 상단 라벨 JetBrains Mono 11px 대문자 표기)

### 2. 레이아웃 구조 혁신 (고정형 뷰포트 배치)
* **상단 고정 헤더 바 (Top App Bar)**:
  * 햄버거 메뉴, 대시보드 타이틀, 캘린더 모양의 기간 배지, 관리자 프로필 정보(Admin User / Marketing Director) 및 `AU` 원형 아바타를 포함한 고정 바 구현
  * 스크롤 시 화면 상단에 항시 고정되는 `position: fixed` 구현
  * 사이드바 확장/접힘 여부에 따라 레프트 마진(`left`)이 실시간 JavaScript 폭 추적을 통해 보정되도록 연동
* **우측 플로팅 Tools 패널 (Floating Panel)**:
  * Rerun, Clear cache, Print, Record screen 단축 제어 도구들과 Auto rerun 토글스위치, 하단 카피라이트 텍스트를 포함하는 카드 디자인 구현
  * grid layout 바깥의 `position: fixed; right: 32px; top: 105px;` 위치에 독립적으로 플로팅 고정
  * 본문 스크롤 시에도 항상 우측에 노출되도록 셋업 완료
* **DOM 최외곽 재배치 기술 구현**:
  * Streamlit의 React 렌더링 컨테이너 내에서 `transform` 및 `contain` 속성 때문에 fixed 고정이 풀려 스크롤 아웃되던 문제를 방지하기 위해, 해당 HTML 요소를 `document.body` 바로 아래로 동적 이동 및 유지시키는 JS 스크립트 결합

### 3. 컴포넌트 커스텀 스타일 및 차트 최적화
* **사이드바 최상단 로고 고정**:
  * 사이드바 내부의 기타 입력 도구들에 밀리지 않고 항상 최상단에 고정되도록 빈 컨테이너 우선 기법 적용
  * `_3` 시안 스펙대로 브랜드 이미지 로고와 텍스트를 좌측 상단에 완전 밀착 배치
* **Plotly 차트 백그라운드 블렌딩**:
  * 차트 배경을 완벽하게 투명(`rgba(0,0,0,0)`)화하여 카드 컨테이너 배경과 혼연일체가 되도록 이식
  * 선 굵기 및 스플라인 곡선 적용, 점유율 도넛 구멍 크기 확장(`hole=0.75`)을 통한 세련미 보강
* **기타 UI 요소**:
  * 사이드바 다중 선택(Multiselect) 태그 배경색을 브랜드 액센트 컬러인 Cyan(`#00f4fe`)으로 일괄 매핑하여 Streamlit 기본 오렌지색 제거

---

## 🚀 향후 추가 수정/보완 예정 사항 (Next Steps)
* 향후 추가 UI 정밀 튜닝 시 아래 사항들을 점검하고 보정합니다.
  * 사이드바 내부 텍스트 링크 및 메뉴 구조 디자인 싱크로율 보강
  * 탭 컴포넌트의 액티브 스타일(밑줄 및 텍스트 굵기)의 추가적인 디테일 개선
  * 데이터 테이블 및 에디터 내부의 보더라인 두께 및 색상 매치


file:///D:/Antigravity/ads_statistics/stitch/stitch_ads_statistics/_2/code.html
file:///D:/Antigravity/ads_statistics/stitch/stitch_ads_statistics/_4/code.html
file:///D:/Antigravity/ads_statistics/stitch/stitch_ads_statistics/_5/code.html
file:///D:/Antigravity/ads_statistics/stitch/stitch_ads_statistics/_3/code.html (★)