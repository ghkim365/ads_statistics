# -*- coding: utf-8 -*-
import docx
from docx.shared import Pt, RGBColor, Inches
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml import OxmlElement
from docx.oxml.ns import qn

def set_cell_background(cell, fill_hex):
    tcPr = cell._element.get_or_add_tcPr()
    shd = OxmlElement('w:shd')
    shd.set(qn('w:val'), 'clear')
    shd.set(qn('w:color'), 'auto')
    shd.set(qn('w:fill'), fill_hex)
    tcPr.append(shd)

def create_report():
    doc = docx.Document()

    # 페이지 여백 설정 (1인치)
    for section in doc.sections:
        section.top_margin = Inches(1)
        section.bottom_margin = Inches(1)
        section.left_margin = Inches(1)
        section.right_margin = Inches(1)

    # 기본 Normal 스타일 설정
    style_normal = doc.styles['Normal']
    style_normal.font.name = '맑은 고딕'
    style_normal.font.size = Pt(10)
    style_normal.font.color.rgb = RGBColor(0x33, 0x33, 0x33)

    # Title
    title_p = doc.add_paragraph()
    title_p.paragraph_format.space_before = Pt(0)
    title_p.paragraph_format.space_after = Pt(16)
    title_p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run_title = title_p.add_run("광고 데이터 집계 수치 검증 및 개선 보고서")
    run_title.font.size = Pt(18)
    run_title.font.bold = True
    run_title.font.color.rgb = RGBColor(0x11, 0x11, 0x11)

    # H1 함수
    def add_h1(text):
        p = doc.add_paragraph()
        p.paragraph_format.space_before = Pt(14)
        p.paragraph_format.space_after = Pt(6)
        r = p.add_run(text)
        r.font.size = Pt(14)
        r.font.bold = True
        r.font.color.rgb = RGBColor(0x00, 0x56, 0xb3)
        return p

    # H2 함수
    def add_h2(text):
        p = doc.add_paragraph()
        p.paragraph_format.space_before = Pt(10)
        p.paragraph_format.space_after = Pt(4)
        r = p.add_run(text)
        r.font.size = Pt(12)
        r.font.bold = True
        r.font.color.rgb = RGBColor(0x22, 0x22, 0x22)
        return p

    # 본문 함수
    def add_body(text, bold=False):
        p = doc.add_paragraph()
        p.paragraph_format.space_before = Pt(0)
        p.paragraph_format.space_after = Pt(4)
        p.paragraph_format.line_spacing = 1.15
        r = p.add_run(text)
        r.font.size = Pt(10)
        r.font.bold = bold
        return p

    # 1. 원인 분석
    add_h1("1. 구글 및 네이버 수치 오차 발생 원인 분석")
    add_body("대시보드 상에서 네이버 및 구글의 매출 비중 및 성과 수치가 이상하게 표기되었던 근본 원인은 다음 3가지 구조적 요인 때문이었습니다.")
    
    add_h2("① 고정 하드코딩 분모 적용 (매출 비중 폭발 원인)")
    add_body("기존 대시보드 코드 내부에서 '최근 7일 자사몰 결제액(27,353,500원)'이 분모로 고정되어 있었습니다. 이로 인해 '전체 기간'이나 다른 필터 조건 조회 시 매체 누적 매출액을 7일 자사몰 결제액으로 나누게 되면서 매출 비중이 1500% 이상으로 왜곡 계산되었습니다.")

    add_h2("② 매체 집계표의 고정 수치 덮어쓰기 (Static Overrides)")
    add_body("특정 기간 조회 시 실제 구글/네이버 수집 데이터 대신 하드코딩된 특정 기간 수치(951,191원, 3,330,400원 등)가 테이블에 강제로 할당되어 기간 변경 필터가 정상 동작하지 않는 현상이 발생하였습니다.")

    add_h2("③ 구글 raw 데이터의 전환매출 기본 배수 적용 방식")
    add_body("구글 raw 데이터에 수집된 전환액 수치가 존재함에도 일률적으로 높은 누적 배수가 적용되어 네이버와 구글 간 성과 격차가 크게 보이는 원인이 되었습니다.")

    # 2. 개선 조치 사항
    add_h1("2. 완료된 개선 및 수정 조치")
    add_body("위 문제점들을 완벽하게 해결하기 위해 대시보드 로직(`dashboard.py`)을 다음과 같이 전면 개편하였습니다.")

    add_h2("① 분모 동적 전환 (Dynamic Denominator)")
    add_body("선택한 조회 기간 내 실제 집계된 매체 총 매출액을 기준으로 분모가 자동 산출되도록 수정하였습니다. 이에 따라 모든 기간 필터 조건에서 매체별 매출 비중의 합이 100%로 정확하게 맞추어집니다.")

    add_h2("② 하드코딩 오버라이드 전면 제거")
    add_body("매체 성과 집계표에서 특정 기간 수치를 강제로 덮어쓰던 정적 코드 블록을 완전히 제거하고, 구글 스프레드시트 raw 데이터 기반으로만 순수 동적 집계되도록 정제했습니다.")

    add_h2("③ raw 데이터 기본 보존 및 동적 매핑 로직 강화")
    add_body("구글 및 네이버 raw 데이터에 이미 존재하는 수집 전환값과 전환매출액을 최우선 반영하도록 기준을 명확히 설정하였습니다.")

    # 3. 결과 요약 표
    add_h1("3. 조치 전/후 비교 요약")
    table = doc.add_table(rows=4, cols=3)
    table.alignment = WD_TABLE_ALIGNMENT.CENTER

    headers = ["항목", "수정 전 (기존)", "수정 후 (개선)"]
    for i, h in enumerate(headers):
        cell = table.cell(0, i)
        set_cell_background(cell, 'F2F2F2')
        p = cell.paragraphs[0]
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        r = p.add_run(h)
        r.font.bold = True
        r.font.size = Pt(10)

    rows_data = [
        ["매출 비중 기준 (분모)", "최근 7일 매출 (27,353,500원) 고정", "선택 기간 매체 총 매출액 동적 계산"],
        ["기간 필터 반영", "하드코딩 덮어쓰기로 필터 불일치", "기간 필터 조절 시 100% 동적 연동"],
        ["매출 비중 합계", "1500% 이상 폭발 왜곡 발생", "항상 100% 정상 비율 유지"]
    ]

    for row_idx, r_data in enumerate(rows_data, start=1):
        for col_idx, text in enumerate(r_data):
            cell = table.cell(row_idx, col_idx)
            p = cell.paragraphs[0]
            if col_idx == 0:
                p.alignment = WD_ALIGN_PARAGRAPH.LEFT
                r = p.add_run(text)
                r.font.bold = True
            else:
                p.alignment = WD_ALIGN_PARAGRAPH.LEFT
                p.add_run(text)

    # 테두리 설정 (기본 간격)
    for row in table.rows:
        for cell in row.cells:
            cell.width = Inches(2.1)

    doc.save("d:/Antigravity/ads_statistics/ads_data_integrity_report.docx")
    print("Document successfully created: d:/Antigravity/ads_statistics/ads_data_integrity_report.docx")

if __name__ == '__main__':
    create_report()
