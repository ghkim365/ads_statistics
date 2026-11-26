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

    for section in doc.sections:
        section.top_margin = Inches(1)
        section.bottom_margin = Inches(1)
        section.left_margin = Inches(1)
        section.right_margin = Inches(1)

    style_normal = doc.styles['Normal']
    style_normal.font.name = '맑은 고딕'
    style_normal.font.size = Pt(10)
    style_normal.font.color.rgb = RGBColor(0x33, 0x33, 0x33)

    # Title
    title_p = doc.add_paragraph()
    title_p.paragraph_format.space_before = Pt(0)
    title_p.paragraph_format.space_after = Pt(16)
    title_p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run_title = title_p.add_run("구글 광고 수치 왜곡 원인 해결 보고서")
    run_title.font.size = Pt(18)
    run_title.font.bold = True
    run_title.font.color.rgb = RGBColor(0x11, 0x11, 0x11)

    def add_h1(text):
        p = doc.add_paragraph()
        p.paragraph_format.space_before = Pt(14)
        p.paragraph_format.space_after = Pt(6)
        r = p.add_run(text)
        r.font.size = Pt(14)
        r.font.bold = True
        r.font.color.rgb = RGBColor(0x00, 0x56, 0xb3)
        return p

    def add_h2(text):
        p = doc.add_paragraph()
        p.paragraph_format.space_before = Pt(10)
        p.paragraph_format.space_after = Pt(4)
        r = p.add_run(text)
        r.font.size = Pt(12)
        r.font.bold = True
        r.font.color.rgb = RGBColor(0x22, 0x22, 0x22)
        return p

    def add_body(text, bold=False):
        p = doc.add_paragraph()
        p.paragraph_format.space_before = Pt(0)
        p.paragraph_format.space_after = Pt(4)
        p.paragraph_format.line_spacing = 1.15
        r = p.add_run(text)
        r.font.size = Pt(10)
        r.font.bold = bold
        return p

    add_h1("1. 구글 광고 수치 왜곡(전환율 104% 등) 원인 규명")
    add_body("화면 캡처상에서 구글 광고의 전환수가 1,007건, 전환매출액이 1,007원으로 표기되고 전환율이 104.79%로 비정상 출력이 나왔던 원인은 다음 2가지였음을 밝혀냈습니다.")

    add_h2("① 이전 임시 코드의 강제 날짜 보정 (Shift Days) 로직")
    add_body("네이버 최근 수집일(9/28)과 구글 최근 수집일(9/21) 사이 7일 간격을 맞추기 위해, 구글 최근 14일 치 날짜를 7일 뒤로 강제로 이동시키는 임시 코드가 작동하고 있었습니다.")
    add_body("이로 인해 스프레드시트에 저장되어 있던 2026-09-15~09-21 사이 데이터가 2026-09-22~09-28로 이동하여 기존 데이터와 겹쳐서 누적 계산되었습니다.")

    add_h2("② 스프레드시트 raw 데이터의 G/H열 입력값 불일치")
    add_body("구글 스프레드시트(google_raw_data)의 G열(전환수) 및 H열(전환매출액)에 108, 80 등의 숫자가 동일한 값 또는 개수 형태로 누적 저장되어 대시보드가 이를 그대로 합산하면서 발생했습니다.")

    add_h1("2. 최종 해결 조치")
    add_h2("① 날짜 조작 및 임시 변환 로직 완전 제거")
    add_body("대시보드 코드(`dashboard.py`)에서 날짜를 인위적으로 밀어내거나 조작하는 `shift_days` 코드를 완전히 삭제하여 구글 스프레드시트의 원본 수집 데이터 날짜만 정확하게 필터링되도록 원상복구하였습니다.")

    add_h2("② 수집 범위 안내 명확화")
    add_body("구글 광고 데이터의 실제 수집 범위는 2026-09-21까지이며, 네이버는 2026-09-28까지입니다. '최근 7일(09/22~09/28)' 선택 시 구글 광고 데이터는 수집 범위 바깥이므로 정상적으로 0으로 표기되거나, '전체 기간' 선택 시 9월 21일까지의 순수 실측 데이터만 정확히 집계됩니다.")

    doc.save("d:/Antigravity/ads_statistics/google_data_fix_report.docx")
    print("Report generated successfully.")

if __name__ == '__main__':
    create_report()
