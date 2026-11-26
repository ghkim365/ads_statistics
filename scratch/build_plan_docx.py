import docx
from docx.shared import Pt, RGBColor, Inches
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml import OxmlElement
from docx.oxml.ns import qn

def create_element(name):
    return OxmlElement(name)

def set_cell_background(cell, fill_hex):
    tcPr = cell._element.get_or_add_tcPr()
    shd = OxmlElement('w:shd')
    shd.set(qn('w:val'), 'clear')
    shd.set(qn('w:color'), 'auto')
    shd.set(qn('w:fill'), fill_hex)
    tcPr.append(shd)

def set_cell_margins(cell, top=100, bottom=100, left=150, right=150):
    tcPr = cell._element.get_or_add_tcPr()
    tcMar = OxmlElement('w:tcMar')
    for m, val in [('top', top), ('bottom', bottom), ('left', left), ('right', right)]:
        node = OxmlElement(f'w:{m}')
        node.set(qn('w:w'), str(val))
        node.set(qn('w:type'), 'dxa')
        tcMar.append(node)
    tcPr.append(tcMar)

def generate_doc():
    doc = docx.Document()

    # 여백 설정
    for section in doc.sections:
        section.top_margin = Inches(0.8)
        section.bottom_margin = Inches(0.8)
        section.left_margin = Inches(0.8)
        section.right_margin = Inches(0.8)

    # 기본 Normal 스타일 설정 (맑은 고딕, 10pt)
    style_normal = doc.styles['Normal']
    style_normal.font.name = '맑은 고딕'
    style_normal._element.rPr.rFonts.set(qn('w:eastAsia'), '맑은 고딕')
    style_normal.font.size = Pt(10)
    style_normal.font.color.rgb = RGBColor(0x33, 0x41, 0x55)

    # 제목 (H1: 14pt)
    p_title = doc.add_paragraph()
    r_title = p_title.add_run("📊 ads_statistics 프로젝트 작업 계획서 및 카페24 API 연동 가이드 (2026)")
    r_title.font.size = Pt(14)
    r_title.font.bold = True
    r_title.font.color.rgb = RGBColor(0x0f, 0x17, 0x2a)

    # 개요 박스
    p_desc = doc.add_paragraph()
    r_desc_label = p_desc.add_run("📌 프로젝트 개요: ")
    r_desc_label.bold = True
    p_desc.add_run("네이버 검색광고 API 및 구글 광고 데이터를 자동 수집하여 Google Sheets / Looker Studio 및 로컬 Streamlit 대시보드(AD MONITOR)에 통합·시각화하고, 4,711개 파워링크 키워드 및 UTM 자동화로 ROAS 최적화와 광고비 누수를 방지하는 시스템 구축 프로젝트입니다.")

    # 섹션 1: 탭 1 계획서
    h1 = doc.add_paragraph()
    r_h1 = h1.add_run("1. 📋 프로젝트 주요 작업 계획 및 진행 현황")
    r_h1.font.size = Pt(12)
    r_h1.font.bold = True
    r_h1.font.color.rgb = RGBColor(0x1e, 0x29, 0x3b)

    table = doc.add_table(rows=1, cols=4)
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    hdr_cells = table.rows[0].cells
    headers = ["구분 / 항목", "내용 및 굵은 가이드", "진행 상태", "완료일/비고"]
    widths = [Inches(1.8), Inches(3.2), Inches(0.8), Inches(1.2)]
    
    for i, h in enumerate(headers):
        hdr_cells[i].text = h
        set_cell_background(hdr_cells[i], 'F1F5F9')
        set_cell_margins(hdr_cells[i], top=120, bottom=120, left=150, right=150)
        p = hdr_cells[i].paragraphs[0]
        p.runs[0].font.bold = True
        p.runs[0].font.size = Pt(10)
        p.runs[0].font.color.rgb = RGBColor(0x0f, 0x17, 0x2a)

    data_rows = [
        ("데이터 파이프라인", "workspace_backup_guide 백업 지침 및 .venv 제외 설정", "✅ 완료", "2026-08-01"),
        ("데이터 파이프라인", "env_sync 소스 코드 및 .agents 워크플로우 규칙 이관", "✅ 완료", "2026-08-04"),
        ("키워드 분석/정제", "naver_keyword_collector 6,726개 키워드 배치 수집", "✅ 완료", "2026-08-02"),
        ("네이버 UTM 자동화", "naver_utm_helper 2,647개 소재 UTM 파라미터 백업", "✅ 완료", "2026-07-30"),
        ("AD MONITOR 대시보드", "Stitch UI 통합 및 1~4단계 고도화 액션 플랜 완결", "✅ 완료", "2026-09-28"),
        ("매체 연동/API", "cafe24_analytics_api OAuth 2.0 공식 API 실시간 연동", "✅ 완료", "2026-09-29"),
        ("매체 연동/API", "google_ads_api_plan 차기 Direct REST API 수집 파이프라인", "⏳ 예정", "차기 과제"),
    ]

    for cat, content, status, date_str in data_rows:
        row_cells = table.add_row().cells
        row_cells[0].text = cat
        row_cells[1].text = content
        row_cells[2].text = status
        row_cells[3].text = date_str
        for i, cell in enumerate(row_cells):
            set_cell_margins(cell, top=100, bottom=100, left=150, right=150)
            p = cell.paragraphs[0]
            if len(p.runs) > 0:
                p.runs[0].font.size = Pt(9.5)

    doc.add_paragraph()

    # 섹션 2: 탭 2 카페24 가이드
    h2 = doc.add_paragraph()
    r_h2 = h2.add_run("2. 🛒 카페24 Analytics API 연동 세팅 절차 및 방법")
    r_h2.font.size = Pt(12)
    r_h2.font.bold = True
    r_h2.font.color.rgb = RGBColor(0x1e, 0x29, 0x3b)

    steps = [
        ("STEP 1. 카페24 개발자 센터 App 등록 및 자격 증명 발급", 
         "개발자 센터(developers.cafe24.com)에서 앱을 생성하고 Key 및 Redirect URI를 설정합니다.\n• App URL: https://opc4546.cafe24.com\n• Redirect URI: https://opc4546.cafe24.com (HTTPS 필수 규격)\n• Scope: mall.read_order, mall.read_analytics, mall.read_salesreport"),
        
        ("STEP 2. 설정 파일 보관 (cafe24_api_config.json)",
         "발급된 Client ID 및 Secret 키를 프로젝트 로컬 설정 파일에 안전하게 보관합니다.\n경로: d:\\Antigravity\\ads_statistics\\_COMMON\\cafe24_api_config.json\n주요 속성: mall_id, client_id, client_secret, redirect_uri, scope"),
        
        ("STEP 3. OAuth 2.0 운영자 인증 및 Authorization Code 발급",
         "쇼핑몰 어드민 계정으로 승인 URL 접속 후 [동의함]을 클릭하여 1회성 Authorization Code를 획득합니다.\n승인 URL: https://opc4546.cafe24api.com/api/v2/oauth/authorize?response_type=code&client_id=rdU2xUS6OJ7hZHTJp7jsOB&redirect_uri=https://opc4546.cafe24.com&scope=mall.read_order,mall.read_analytics,mall.read_salesreport\n리다이렉트 예시: https://opc4546.cafe24.com/?code=xvgH71wMK1..."),
        
        ("STEP 4. Access Token 교환 및 대시보드 실시간 수집 연동",
         "토큰 교환 스크립트(cafe24_token_exchange.py)로 토큰을 교환하고, 대시보드(dashboard.py)에서 실시간 결제 완료 주문 및 유입 경로별(Google, Naver) 매출액을 자동 집계합니다.\n명령어: py -3 cafe24_token_exchange.py {AUTHORIZATION_CODE}\n수집 모듈: cafe24_analytics_collector.py (Orders API / inflow_path 기반 결제 완료 실매출 연동)")
    ]

    for title, desc in steps:
        p_s = doc.add_paragraph()
        r_s = p_s.add_run(title)
        r_s.font.size = Pt(10)
        r_s.font.bold = True
        r_s.font.color.rgb = RGBColor(0x25, 0x63, 0xeb)
        
        p_d = doc.add_paragraph()
        r_d = p_d.add_run(desc)
        r_d.font.size = Pt(9.5)
        p_d.paragraph_format.left_indent = Inches(0.2)

    doc_path = r"D:\Antigravity\ads_statistics\workflow\ads_statistics_plan_2026.docx"
    doc.save(doc_path)
    print("DOCX 자동 생성 완료:", doc_path)

if __name__ == "__main__":
    generate_doc()
