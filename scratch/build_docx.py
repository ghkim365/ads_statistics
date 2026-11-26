# -*- coding: utf-8 -*-
import os
import docx
from docx.shared import Pt, RGBColor, Inches
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn

doc = docx.Document()

# Set Normal Style Font
style = doc.styles['Normal']
font = style.font
font.name = '맑은 고딕'
font.size = Pt(10)
font.color.rgb = RGBColor(0x33, 0x33, 0x33)

def set_run_font(run, name='맑은 고딕', size_pt=10, bold=False, color_rgb=(0x33, 0x33, 0x33)):
    run.font.name = name
    run.font.size = Pt(size_pt)
    run.bold = bold
    run.font.color.rgb = RGBColor(*color_rgb)
    rPr = run._r.get_or_add_rPr()
    rFonts = OxmlElement('w:rFonts')
    rFonts.set(qn('w:ascii'), name)
    rFonts.set(qn('w:hAnsi'), name)
    rFonts.set(qn('w:eastAsia'), name)
    rPr.append(rFonts)

def add_heading_custom(doc, text, level):
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(10)
    p.paragraph_format.space_after = Pt(4)
    if level == 1:
        run = p.add_run(text)
        set_run_font(run, '맑은 고딕', 14, bold=True, color_rgb=(0x00, 0x33, 0x66))
    elif level == 2:
        run = p.add_run(text)
        set_run_font(run, '맑은 고딕', 12, bold=True, color_rgb=(0x00, 0x44, 0x88))
    else:
        run = p.add_run(text)
        set_run_font(run, '맑은 고딕', 10, bold=True, color_rgb=(0x22, 0x22, 0x22))
    return p

def add_p(doc, text, bold_prefix="", space_after=4):
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(2)
    p.paragraph_format.space_after = Pt(space_after)
    if bold_prefix:
        r_b = p.add_run(bold_prefix + " ")
        set_run_font(r_b, '맑은 고딕', 10, bold=True, color_rgb=(0x11, 0x11, 0x11))
    r_t = p.add_run(text)
    set_run_font(r_t, '맑은 고딕', 10, bold=False, color_rgb=(0x33, 0x33, 0x33))
    return p

# Document Title
add_heading_custom(doc, "AD MONITOR 대시보드 UI/UX 완전 수정 및 최적화 워크스루 보고서", 1)

add_p(doc, "본 보고서는 Streamlit 기반 광고 통계 대시보드(AD MONITOR)의 UI/UX 오류 해결 및 파이 차트 시각화 개선 결과를 정리한 문서입니다.", bold_prefix="[개요]")

add_heading_custom(doc, "1. 핵심 수정 및 조치 내용", 2)

add_p(doc, "f-string f\"\"\" ... \"\"\" 스타일 블록 내 단율 괄호({ })로 인한 Syntax/NameError: name 'display' is not defined 오류를 이중 괄호({{ }})로 긴급 수정하여 컴파일 오류를 100% 해소했습니다.", bold_prefix="① f-string CSS 문법 오류 완전 해결:")

add_p(doc, "파이/도넛 차트의 색상이 중복되거나 밋밋하게 보이던 현상을 해결하기 위해 10종의 네온-다크 테마 고대비 멀티 컬러 팔레트를 적용하고, 슬라이스 간 2px 암색 경계선(#0b141c) 및 percent 라벨을 내부에 명확히 배치했습니다.", bold_prefix="② 파이 차트 고대비 멀티 컬러 팔레트 & 슬라이스 경계선 적용:")

add_p(doc, "Streamlit의 기본 단축키 'C' 및 'Ctrl+C'로 인해 불필요하게 팝업되던 'Clear Caches' 모달 창 및 오버레이 레이어를 CSS pointer-events/display 차단 및 JavaScript MutationObserver 루프로 완전 자동 제거했습니다.", bold_prefix="③ 'Clear Caches' 모달 팝업 및 키 이벤트 완벽 차단:")

add_p(doc, "Streamlit st.data_editor 테이블에 1부터 시작하는 순번(No.) 컬럼을 추가하고, Expander 타이틀/테이블 헤더/데이터 텍스트가 다크 배경에서도 선명하게 보이도록 화이트(#ffffff) 및 시안(#00f4fe) 고대비 스타일을 적용했습니다.", bold_prefix="④ 테이블 1-based 연번(No.) 및 다크 테마 고대비 폰트 적용:")

add_heading_custom(doc, "2. 최종 시스템 상태 검증", 2)

add_p(doc, "D:\\Antigravity\\.venv_fix\\Scripts\\python.exe -m py_compile dashboard.py 명령을 실행하여 구문 오류 0건 검증 완료.", bold_prefix="• 파이썬 코드 컴파일:")
add_p(doc, "localhost:8508 포트에서 브라우저 서브에이전트 실시간 접속 검수 완료 (오류 없이 정상 로딩).", bold_prefix="• 대시보드 구동 검수:")
add_p(doc, "5개 탭(성과 분석, 비효율 제어, 세부 장부, 파워링크 정제, 트렌드 분석) 전체 가독성 및 차트 반응성 확인.", bold_prefix="• 탭 및 테이블 가독성:")

add_heading_custom(doc, "3. 결론 및 향후 유지보수 안내", 2)

add_p(doc, "대시보드의 모든 오류가 해소되었으며, 실시간 구글 시트 연동 및 파워링크 정제 작업도 문제없이 집행 가능한 상태입니다.", bold_prefix="[최종 결론]")

out_path = r"d:\Antigravity\ads_statistics\analysis\AD_Monitor_UI_Optimization_Walkthrough.docx"
os.makedirs(os.path.dirname(out_path), exist_ok=True)
doc.save(out_path)
print(f"Saved: {out_path}")
