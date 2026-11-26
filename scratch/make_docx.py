# -*- coding: utf-8 -*-
import docx
from docx.shared import Pt, Inches, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml import parse_xml
from docx.oxml.ns import nsdecls
import pandas as pd

xls = pd.ExcelFile('analysis/powerlink_refine_result.xlsx')
df = pd.read_excel(xls, 'Z_보류_비활성_상품코드')

doc = docx.Document()

# Page Setup: A4 Landscape, 0.5 inch margins (총 너비: 10.69 인치)
for section in doc.sections:
    section.orientation = docx.enum.section.WD_ORIENT.LANDSCAPE
    section.page_width = Inches(11.69)
    section.page_height = Inches(8.27)
    section.top_margin = Inches(0.5)
    section.bottom_margin = Inches(0.5)
    section.left_margin = Inches(0.5)
    section.right_margin = Inches(0.5)

# Normal Style (맑은 고딕, 10pt)
style = doc.styles['Normal']
style.font.name = '맑은 고딕'
style.font.size = Pt(10)
style.font.color.rgb = RGBColor(0x33, 0x33, 0x33)

# Title H1 (맑은 고딕 14pt, Bold)
h1 = doc.add_paragraph()
h1.alignment = WD_ALIGN_PARAGRAPH.LEFT
run_h1 = h1.add_run('네이버 파워링크 상품코드 키워드 삭제 검토 예정')
run_h1.font.name = '맑은 고딕'
run_h1.font.size = Pt(14)
run_h1.font.bold = True
run_h1.font.color.rgb = RGBColor(0x1E, 0x3A, 0x8A)

# Metadata Header
p_meta = doc.add_paragraph()
p_meta.paragraph_format.space_after = Pt(8)
r_meta = p_meta.add_run('• 수신: 광고 대행업체 담당자\n• 발신: 퍼시스스토어 파워링크 담당자\n• 일자: 2026년 9월 23일\n• 검색 기준: 2026년 1월 1일 ~ 2026년 9월 23일 현재')
r_meta.font.name = '맑은 고딕'
r_meta.font.size = Pt(9.5)
r_meta.font.color.rgb = RGBColor(0x37, 0x41, 0x51)

# Summary Content
p_summary = doc.add_paragraph()
p_summary.paragraph_format.space_after = Pt(10)
r_sum = p_summary.add_run(
    f"1. 네이버 파워링크 광고 효율화 및 비효율 키워드 정리를 위해 퍼시스 공식 홈페이지(fursys-store.com) 내 상품 검색 여부를 점검하였습니다.\n"
    f"2. 점검 결과, 공식 홈페이지에서 상품이 검색되지 않는 아래 {len(df)}개 상품코드 키워드에 대해 광고 삭제 조치를 진행할 예정입니다.\n"
    "3. 본 목록을 확인하시어 삭제 조치에 이견이 있으시거나 유지 필요한 대상이 있는 경우 회신 부탁드립니다."
)
r_sum.font.name = '맑은 고딕'
r_sum.font.size = Pt(9.5)

doc.add_paragraph()

# Columns Export Mapping (너비 재조정: 줄바꿈 방지)
# 총 출력 가용 너비: 10.69 inches
cols_to_export = [
    ('키워드(상품코드)', '상품코드 키워드', Inches(1.5)),
    ('광고그룹', '광고그룹', Inches(1.1)),
    ('구분', '구분', Inches(1.0)),                  # 0.8 -> 1.0 (상품코드 줄바꿈 완전 방지)
    ('네이버 월간검색수(합계)', '월간검색수', Inches(0.9)),
    ('총비용(원)', '총비용(원)', Inches(0.9)),
    ('단가표존재', '단가표', Inches(0.6)),
    ('사방넷_판매상태', '사방넷상태', Inches(1.0)),
    ('추천의견', '조치 검토안', Inches(1.0)),
    ('공홈검색수', '공식 홈페이지 검색결과', Inches(1.3)),
    ('상세이유', '검토 사유', Inches(1.39))          # 1.4 -> 1.39 (상품 미검색 줄바꿈 방지)
]

table = doc.add_table(rows=1, cols=len(cols_to_export))
table.alignment = WD_TABLE_ALIGNMENT.CENTER
table.autofit = False

# Header Row
hdr_cells = table.rows[0].cells
for idx, (col_name, display_name, width) in enumerate(cols_to_export):
    hdr_cells[idx].width = width
    p = hdr_cells[idx].paragraphs[0]
    p.paragraph_format.space_before = Pt(2)
    p.paragraph_format.space_after = Pt(2)
    p.paragraph_format.line_spacing = 1.0
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p.add_run(display_name)
    r.font.name = '맑은 고딕'
    r.font.size = Pt(8.5)
    r.font.bold = True
    r.font.color.rgb = RGBColor(0xFF, 0xFF, 0xFF)
    
    shading = parse_xml(r'<w:shd {} w:fill="1E3A8A"/>'.format(nsdecls('w')))
    hdr_cells[idx]._tc.get_or_add_tcPr().append(shading)

# Data Rows
for row_idx, row in df.iterrows():
    row_cells = table.add_row().cells
    bg_color = 'F8FAFC' if row_idx % 2 == 1 else 'FFFFFF'
    
    for idx, (col_name, display_name, width) in enumerate(cols_to_export):
        row_cells[idx].width = width
        val = row.get(col_name, '')
        if pd.isna(val):
            val = '-'
        else:
            if isinstance(val, (int, float)):
                if '비용' in display_name or '검색수' in display_name:
                    val = f'{int(val):,}'
                else:
                    val = str(val)
            else:
                val = str(val)
        
        if display_name == '조치 검토안':
            val = '삭제 대상'
        elif display_name == '공식 홈페이지 검색결과':
            val = '미검색 (0건)'
        elif display_name == '검토 사유':
            val = '상품 미검색'
                
        p = row_cells[idx].paragraphs[0]
        p.paragraph_format.space_before = Pt(2)
        p.paragraph_format.space_after = Pt(2)
        p.paragraph_format.line_spacing = 1.0
        
        if display_name in ['월간검색수', '총비용(원)']:
            p.alignment = WD_ALIGN_PARAGRAPH.RIGHT
        elif display_name in ['구분', '단가표', '공식 홈페이지 검색결과', '조치 검토안']:
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        else:
            p.alignment = WD_ALIGN_PARAGRAPH.LEFT
            
        r = p.add_run(val)
        r.font.name = '맑은 고딕'
        r.font.size = Pt(8.0) # 표 내부 글자 크기 8.0pt로 미세 조절하여 줄바꿈 차단
        
        if bg_color != 'FFFFFF':
            shd = parse_xml(f'<w:shd {nsdecls("w")} w:fill="{bg_color}"/>')
            row_cells[idx]._tc.get_or_add_tcPr().append(shd)

doc.save('analysis/비활성_상품코드_보고서.docx')
print('Word docx table layout fixed without line breaks!')
