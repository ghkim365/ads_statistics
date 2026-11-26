import docx
from docx.shared import Inches, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml import OxmlElement, parse_xml
from docx.oxml.ns import nsdecls, qn

doc = docx.Document(r'd:\Antigravity\ads_statistics\issues\20261015_파워링크_입찰과열이슈_및_대응방안_보고서.docx')

# 2번 섹션 바로 뒤에 차트 이미지 삽입 위치 탐색
# "2. 주요 키워드 어제 vs 오늘 입찰가 등락폭 비교" 아래 문단 다음
insert_idx = None
for i, p in enumerate(doc.paragraphs):
    if "급등폭을 대조한 도식화 데이터입니다" in p.text:
        insert_idx = i
        break

if insert_idx is not None:
    # 해당 위치 다음 단락 생성 후 이미지 삽입
    target_p = doc.paragraphs[insert_idx]
    new_p = target_p.insert_paragraph_before() # 순서 조정을 위해
    # 원래 텍스트와 순서 맞추기
    # 대신 target_p 뒤에 새로운 문단을 추가하기 위해 XML 수준 조작 또는 insert
    p_img = doc.add_paragraph()
    # XML move
    target_p._p.addnext(p_img._p)
    p_img.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = p_img.add_run()
    run.add_picture(r'd:\Antigravity\ads_statistics\issues\bid_comparison_chart.png', width=Inches(6.2))

doc.save(r'd:\Antigravity\ads_statistics\issues\20261015_파워링크_입찰과열이슈_및_대응방안_보고서.docx')
print('DOCX_UPDATED_WITH_CHART')
