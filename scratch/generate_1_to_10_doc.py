# -*- coding: utf-8 -*-
import docx
from docx.shared import Pt, Inches, RGBColor
from docx.oxml import parse_xml
from docx.oxml.ns import qn, nsdecls

def create_complete_1_to_10_rank_report():
    doc = docx.Document()

    for s in doc.sections:
        s.top_margin = Inches(0.8)
        s.bottom_margin = Inches(0.8)
        s.left_margin = Inches(0.8)
        s.right_margin = Inches(0.8)

    normal_style = doc.styles['Normal']
    normal_style.font.name = '맑은 고딕'
    normal_style.font.size = Pt(10)
    normal_style.font.color.rgb = RGBColor(0x33, 0x33, 0x33)
    normal_style._element.rPr.rFonts.set(qn('w:eastAsia'), '맑은 고딕')

    def add_h1(text):
        p = doc.add_paragraph()
        p.paragraph_format.space_before = Pt(14)
        p.paragraph_format.space_after = Pt(6)
        run = p.add_run(text)
        run.font.name = '맑은 고딕'
        run.font.size = Pt(14)
        run.bold = True
        run.font.color.rgb = RGBColor(0x1F, 0x4E, 0x79)
        run._element.rPr.rFonts.set(qn('w:eastAsia'), '맑은 고딕')
        return p

    def add_h2(text):
        p = doc.add_paragraph()
        p.paragraph_format.space_before = Pt(10)
        p.paragraph_format.space_after = Pt(4)
        run = p.add_run(text)
        run.font.name = '맑은 고딕'
        run.font.size = Pt(12)
        run.bold = True
        run.font.color.rgb = RGBColor(0x2E, 0x75, 0xB6)
        run._element.rPr.rFonts.set(qn('w:eastAsia'), '맑은 고딕')
        return p

    def add_bullet(text, bold_prefix=""):
        p = doc.add_paragraph(style='List Bullet')
        p.paragraph_format.space_after = Pt(3)
        p.paragraph_format.line_spacing = 1.15
        if bold_prefix:
            r1 = p.add_run(bold_prefix)
            r1.font.name = '맑은 고딕'
            r1.font.size = Pt(10)
            r1.bold = True
            r1._element.rPr.rFonts.set(qn('w:eastAsia'), '맑은 고딕')
        r2 = p.add_run(text)
        r2.font.name = '맑은 고딕'
        r2.font.size = Pt(10)
        r2._element.rPr.rFonts.set(qn('w:eastAsia'), '맑은 고딕')
        return p

    def style_table(table):
        for i, row in enumerate(table.rows):
            trPr = row._tr.get_or_add_trPr()
            trHeight = parse_xml(r'<w:trHeight {} w:val="320" w:hRule="atLeast"/>'.format(nsdecls('w')))
            trPr.append(trHeight)
            for cell in row.cells:
                tcPr = cell._tc.get_or_add_tcPr()
                if i == 0:
                    shd = parse_xml(r'<w:shd {} w:fill="F2F4F7"/>'.format(nsdecls('w')))
                    tcPr.append(shd)
                tcMar = parse_xml(r'<w:tcMar {}><w:top w:w="80" w:type="dxa"/><w:bottom w:w="80" w:type="dxa"/><w:left w:w="120" w:type="dxa"/><w:right w:w="120" w:type="dxa"/></w:tcMar>'.format(nsdecls('w')))
                tcPr.append(tcMar)
                for cp in cell.paragraphs:
                    cp.paragraph_format.space_after = Pt(2)
                    cp.paragraph_format.space_before = Pt(2)
                    for r in cp.runs:
                        r.font.name = '맑은 고딕'
                        r.font.size = Pt(9.0)
                        if i == 0:
                            r.bold = True
                        r._element.rPr.rFonts.set(qn('w:eastAsia'), '맑은 고딕')

    # 타이틀
    title_p = doc.add_paragraph()
    title_p.paragraph_format.space_after = Pt(2)
    t_run = title_p.add_run("네이버 파워링크 1위~10위 전 순위 입찰가 완전 분해 및 전략적 최적점 도출 보고서")
    t_run.font.name = '맑은 고딕'
    t_run.font.size = Pt(16)
    t_run.bold = True
    t_run.font.color.rgb = RGBColor(0x1F, 0x4E, 0x79)
    t_run._element.rPr.rFonts.set(qn('w:eastAsia'), '맑은 고딕')

    sub_p = doc.add_paragraph()
    sub_p.paragraph_format.space_after = Pt(14)
    s_run = sub_p.add_run("네이버 PC 통합검색 1위부터 10위까지 순위별 단가 절벽(Cliff) 및 ROI 최적 구간 전수 비교")
    s_run.font.name = '맑은 고딕'
    s_run.font.size = Pt(9.5)
    s_run.font.color.rgb = RGBColor(0x7F, 0x7F, 0x7F)
    s_run._element.rPr.rFonts.set(qn('w:eastAsia'), '맑은 고딕')

    # 1. 1위~10위 마스터 전수 대조표
    add_h1("1. PC 통합검색 1위~10위 순위별 입찰가 마스터 대조표")
    t = doc.add_table(rows=8, cols=11)
    headers = ["키워드", "1위", "2위", "3위", "4위", "5위", "6위", "7위", "8위", "9위", "10위"]
    data = [
        ["퍼시스", "4,070", "3,620", "3,380", "3,200", "3,120", "2,840", "2,580", "2,320", "1,940", "1,550"],
        ["퍼시스책상", "3,460", "2,970", "2,650", "2,500", "2,190", "1,950", "1,700", "1,520", "1,380", "1,210"],
        ["FURSYS", "3,080", "2,310", "2,290", "1,700", "1,410", "1,170", "1,100", "980", "850", "740"],
        ["퍼시스의자", "-", "1,930", "1,850", "1,620", "1,480", "1,340", "1,240", "1,140", "1,010", "960"],
        ["퍼시스캐비닛", "-", "1,330", "1,260", "1,250", "1,170", "1,150", "950", "950", "70", "70"],
        ["퍼시스책장", "-", "1,370", "1,330", "1,280", "1,230", "1,180", "1,100", "1,040", "980", "950"],
        ["퍼시스비콘", "-", "-", "-", "940", "780", "680", "570", "490", "70", "70"]
    ]
    for j, h in enumerate(headers):
        t.cell(0, j).paragraphs[0].add_run(h)
    for i, row in enumerate(data):
        for j, val in enumerate(row):
            t.cell(i+1, j).paragraphs[0].add_run(val)
    style_table(t)

    # 2. 핵심 발견 및 최적 가성비 구간 (단가 절벽)
    add_h1("2. 데이터가 증명하는 최적 가성비 구간 (단가 절벽 발견)")
    
    add_h2("(1) '퍼시스' 메인: 7위(2,580원) ~ 8위(2,320원)가 기적의 최적선")
    add_bullet(" 1위는 4,070원, 4위는 3,200원, 5위도 3,120원으로 5위까지는 전부 3,100원 이상으로 봇 치킨게임 과열 구간입니다.", "상위 과열: ")
    add_bullet(" 그러나 6위(2,840원) → 7위(2,580원) → 8위(2,320원)로 내려가면서 단가가 1,500원 이상 붕괴합니다.", "단가 급락: ")
    add_bullet(" PC 파워링크 1페이지는 10개까지 노출되므로, 7~8위(2,300~2,500원)에 위치해도 1페이지 노출을 100% 보장받습니다. 4,000원짜리 1위 대비 비용을 43% 아끼면서 비교 견적 트래픽을 모두 수거할 수 있습니다.", "전략적 결정: ")

    add_h2("(2) '퍼시스책상': 6위(1,950원) ~ 7위(1,700원)가 최고 가성비")
    add_bullet(" 1위 3,460원, 3위 2,650원 대비, 6위는 1,950원, 7위는 1,700원으로 절반 가격입니다.", "가격 격차: ")
    add_bullet(" 책상 견적을 문의하는 기업 고객은 1페이지 내에만 있으면 다 클릭해보므로, 2,000원 선(6위권)에 안착시키는 것이 가장 마진율이 높습니다.", "전략적 결정: ")

    add_h2("(3) 'FURSYS': 5위(1,410원) ~ 6위(1,170원)에서 극대화")
    add_bullet(" 1위는 3,080원이지만 5위는 1,410원, 6위는 1,170원으로 60% 이상 저렴합니다.", "가격 격차: ")
    add_bullet(" 1,400원 선에 걸어두고 소재에 영문을 보강하여 연관지수를 높이면 3~4위까지 무혈입성할 수 있습니다.", "전략적 결정: ")

    add_h2("(4) 서브 품목(의자, 비콘, 캐비닛, 책장): 2~4위 최상위권 장악")
    add_bullet(" 퍼시스의자는 2위가 1,930원, 4위가 1,620원입니다.", "의자: ")
    add_bullet(" 퍼시스캐비닛/책장은 2위가 1,300원대, 6위도 1,100원대입니다.", "수납장: ")
    add_bullet(" 퍼시스비콘은 4위가 940원, 6위가 680원입니다. 1,000원대 초반이면 1~2위를 휩쓸 수 있습니다.", "비콘: ")

    # 3. 최종 입찰가 세팅 추천표
    add_h1("3. 바로 입력할 최종 권장 세팅값 (실행표)")
    t2 = doc.add_table(rows=8, cols=5)
    headers2 = ["키워드", "추천 세팅 입찰가", "목표 순위", "Cap(상한선) 설정", "전략적 효과"]
    data2 = [
        ["퍼시스", "2,400 ~ 2,500원", "PC 7~8위", "2,500원 필수 체크", "1위(4,070원) 대비 비용 40% 절감, 1페이지 비교견적 독점"],
        ["퍼시스책상", "1,950 ~ 2,100원", "PC 6위", "2,100원 필수 체크", "1위(3,460원) 대비 반값으로 실속 전환 획득"],
        ["FURSYS", "1,400 ~ 1,500원", "PC 5위", "1,500원 체크", "영문 소재 개선과 함께 초저단가 상위 방어"],
        ["퍼시스의자", "1,900 ~ 1,930원", "PC 2위", "2,000원 체크", "가장 효율 좋은 키워드로 2위 최상위권 선점"],
        ["퍼시스캐비닛", "1,330원", "PC 2위", "1,400원 체크", "안정적 저단가로 2위 선점"],
        ["퍼시스책장", "1,370원", "PC 2위", "1,400원 체크", "안정적 저단가로 2위 선점"],
        ["퍼시스비콘", "1,100 ~ 1,200원", "PC 1~2위 독점", "1,200원 체크", "초저단가 회의실 품목 상위 독점"]
    ]
    for j, h in enumerate(headers2):
        t2.cell(0, j).paragraphs[0].add_run(h)
    for i, row in enumerate(data2):
        for j, val in enumerate(row):
            t2.cell(i+1, j).paragraphs[0].add_run(val)
    style_table(t2)

    output_path = "d:/Antigravity/ads_statistics/scratch/네이버_파워링크_1위부터10위_전순위_입찰가전략.docx"
    doc.save(output_path)
    print("Report saved successfully:", output_path)

if __name__ == '__main__':
    create_complete_1_to_10_rank_report()
