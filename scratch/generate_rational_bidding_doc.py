# -*- coding: utf-8 -*-
import docx
from docx.shared import Pt, Inches, RGBColor
from docx.oxml import parse_xml
from docx.oxml.ns import qn, nsdecls

def create_rational_bidding_system_report():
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
                        r.font.size = Pt(9.5)
                        if i == 0:
                            r.bold = True
                        r._element.rPr.rFonts.set(qn('w:eastAsia'), '맑은 고딕')

    # 타이틀
    title_p = doc.add_paragraph()
    title_p.paragraph_format.space_after = Pt(2)
    t_run = title_p.add_run("네이버 파워링크 고정 원칙 수립: 매출 견인과 비용 통제의 황금 균형 모델")
    t_run.font.name = '맑은 고딕'
    t_run.font.size = Pt(16)
    t_run.bold = True
    t_run.font.color.rgb = RGBColor(0x1F, 0x4E, 0x79)
    t_run._element.rPr.rFonts.set(qn('w:eastAsia'), '맑은 고딕')

    sub_p = doc.add_paragraph()
    sub_p.paragraph_format.space_after = Pt(14)
    s_run = sub_p.add_run("흔들리지 않는 고정 기준: 캠페인 일예산 캡(Cap) + 1~2위 노출 점유 시스템")
    s_run.font.name = '맑은 고딕'
    s_run.font.size = Pt(9.5)
    s_run.font.color.rgb = RGBColor(0x7F, 0x7F, 0x7F)
    s_run._element.rPr.rFonts.set(qn('w:eastAsia'), '맑은 고딕')

    # 1. 고무줄 기준에 대한 반성과 근본 원인 규명
    add_h1("1. 왜 기준이 흔들렸는가? (고무줄 기준의 반성과 원인 규명)")
    add_bullet(" 입찰가를 낮추면 매출(주문)이 끊기고, 입찰가를 4천 원대로 올리면 비즈머니(비용)가 폭발하는 전형적인 '매출 vs 비용 딜레마'에 빠져 입찰가 수치 자체만 이리저리 바꿨기 때문입니다.", "원인: ")
    add_bullet(" 광고 운영의 기준은 '단가 수치를 그때그때 올렸다 내렸다' 하는 것이 아니라, '비용의 총량(일 예산)을 딱 고정해두고, 그 안에서 가장 매출 전환율이 높은 상위 순위를 공략하는 것'이어야 합니다.", "정립할 기준: ")

    # 2. 흔들리지 않는 고정 프레임워크: 3대 황금 규칙
    add_h1("2. 흔들리지 않는 고정 운영 프레임워크 (3대 절대 원칙)")

    add_h2("원칙 1: [비용 통제] 키워드 입찰가가 아니라 '캠페인 일일 허용 예산'으로 총비용을 잠근다")
    add_bullet(" 입찰가를 4,000원으로 올린다고 해서 비즈머니 48만 원이 다 털릴까 봐 불안해할 필요가 없습니다.", "비용 통제 방식: ")
    add_bullet(" 네이버 광고시스템의 [캠페인 설정 > 일일 허용 예산]을 어제 실적 수준인 '120,000원 ~ 150,000원'으로 딱 고정해 두면 됩니다.", "실행: ")
    add_bullet(" 이렇게 하면 클릭당 단가가 3,500원이든 4,000원이든, 하루 총비용은 절대 12~15만 원을 초과하지 않고 시스템이 자동으로 광고를 멈춰줍니다. 비용 위험은 이것으로 100% 종결됩니다.", "효과: ")

    add_h2("원칙 2: [매출 견인] 주력 키워드는 '1~2위'를 사수하여 주문 전환 모수를 확보한다")
    add_bullet(" 오늘 카페24에서 증명되었듯, 6~7위로 떨어지면 유입이 끊겨 0원이 됩니다. 12~15만 원 예산 범위 내에서는 '가장 살 확률이 높은 1~2위 바이어'를 유입시키는 것이 맞습니다.", "매출 근거: ")
    add_bullet(" '퍼시스'와 '퍼시스책상'은 1~2위 노출을 유지하여 하루 1,000만 원대 결제를 유도합니다.", "실행: ")

    add_h2("원칙 3: [치킨게임 봇 폭주 방지] 입찰가에 '절대 상한선(Safety Cap)'을 걸어둔다")
    add_bullet(" 1위를 노리되, 상대방 봇이 4,500원, 5,000원까지 미쳐서 올릴 때 무작정 따라 올라가지 않도록 키워드별 상한선을 3,600원~3,700원에 고정해 둡니다.", "봇 방어: ")

    # 3. 고정 세팅 확정표
    add_h1("3. 최종 확정 고정 세팅표 (더 이상 수정하지 않는 고정값)")
    t = doc.add_table(rows=8, cols=5)
    headers = ["키워드", "고정 입찰가", "최대 입찰가(Cap)", "목표 순위", "역할"]
    data = [
        ["퍼시스", "3,620원", "3,700원", "1~2위 사수", "대형 법인 유입 및 결제 견인 (어제 1,200만 원 핵심)"],
        ["퍼시스책상", "3,000원", "3,300원", "1~2위 사수", "주력 가구 고단가 매출 확보"],
        ["FURSYS", "2,310원", "2,400원", "2위 사수", "영문 틈새 바이어 유입"],
        ["퍼시스의자", "1,950원", "2,100원", "1~2위 사수", "고효율 가성비 효자 품목"],
        ["퍼시스캐비닛", "1,350원", "1,500원", "1~2위 사수", "서브 품목 상위 독점"],
        ["퍼시스책장", "1,380원", "1,500원", "1~2위 사수", "서브 품목 상위 독점"],
        ["퍼시스비콘", "1,200원", "1,300원", "1위 완전 독점", "회의실 전문 품목 1위 장악"]
    ]
    for j, h in enumerate(headers):
        t.cell(0, j).paragraphs[0].add_run(h)
    for i, row in enumerate(data):
        for j, val in enumerate(row):
            t.cell(i+1, j).paragraphs[0].add_run(val)
    style_table(t)

    # 4. 일일 예산 통제
    add_h1("4. 일일 총비용 안전장치 설정 (필수)")
    add_bullet("경로: 네이버 광고시스템 > [퍼시스_PC] 캠페인 > 캠페인 수정")
    add_bullet("항목: [일일 허용 예산]을 '설정'으로 체크하고 130,000원 입력")
    add_bullet("결과: 하루 13만 원으로 1,000만 원대 매출을 올리는 '안정적 ROAS 7,000% 시스템'이 완성되며, 더 이상 단가 변동에 일희일비하지 않아도 됩니다.")

    output_path = "d:/Antigravity/ads_statistics/docs/네이버_파워링크_비용통제와_매출견인_고정원칙.docx"
    doc.save(output_path)
    print("Report saved successfully:", output_path)

if __name__ == '__main__':
    create_rational_bidding_system_report()
