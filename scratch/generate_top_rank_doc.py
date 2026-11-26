# -*- coding: utf-8 -*-
import docx
from docx.shared import Pt, Inches, RGBColor
from docx.oxml import parse_xml
from docx.oxml.ns import qn, nsdecls

def create_top_rank_strategy_report():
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
    t_run = title_p.add_run("네이버 파워링크 상위 노출(1~3위) 점유 및 품질지수 극대화 전략 보고서")
    t_run.font.name = '맑은 고딕'
    t_run.font.size = Pt(16)
    t_run.bold = True
    t_run.font.color.rgb = RGBColor(0x1F, 0x4E, 0x79)
    t_run._element.rPr.rFonts.set(qn('w:eastAsia'), '맑은 고딕')

    sub_p = doc.add_paragraph()
    sub_p.paragraph_format.space_after = Pt(14)
    s_run = sub_p.add_run("상위 노출 클릭 점유율 및 품질지수(Quality Index) 인센티브 메커니즘 분석 (2026-10-15)")
    s_run.font.name = '맑은 고딕'
    s_run.font.size = Pt(9.5)
    s_run.font.color.rgb = RGBColor(0x7F, 0x7F, 0x7F)
    s_run._element.rPr.rFonts.set(qn('w:eastAsia'), '맑은 고딕')

    # 1. 사용자 관점의 정정 및 핵심 인정
    add_h1("1. 대표님 지적이 100% 맞는 이유 (상위 노출의 절대적 가치)")
    add_bullet(" 검색광고 통계상 1위의 클릭 점유율은 약 35~40%, 2~3위는 각 15~20%로, 상위 1~3위가 전체 검색 트래픽의 70% 이상을 독점합니다. 6~7위는 3~5% 미만에 불과하므로 유입 볼륨 자체가 비교가 되지 않습니다.", "클릭 점유율 독점: ")
    add_bullet(" 네이버 검색광고의 랭킹 공식은 [입찰가 × 품질지수]입니다. 상위에 꾸준히 노출되어 클릭수와 높은 클릭률(CTR)을 누적하면 품질지수가 7개 막대(양호)로 올라가며, 실제로 차순위보다 더 낮은 입찰가로도 상위를 유지할 수 있는 할인 인센티브를 부여합니다.", "품질지수 할인 인센티브: ")
    add_bullet(" 공식 전문 대리점(퍼시스몰, 프로젝트오피스 등)이 비싼 단가를 감수하면서도 1~3위를 사수하는 진짜 이유가 바로 이 '트래픽 독점'과 '브랜드 신뢰도' 때문입니다.", "대리점 상위 사수 이유: ")

    # 2. 현실적인 딜레마와 스마트한 상위권 전략
    add_h1("2. 그렇다면 1~3위를 어떻게 스마트하게 가져가야 하는가?")
    add_bullet(" 1위를 무작정 '자동입찰(1위 유지봇)'로 걸어두면 상대방 봇과 서로 10원씩 올리며 시스템 상한선(4,000원 이상)까지 치솟아 비즈머니가 하루 만에 바닥납니다.", "문제점: ")
    add_bullet(" 따라서 '1~3위 상위 노출은 반드시 사수하되, 4,000원대 자폭 치킨게임만 피하는 정밀 핀셋 입찰'로 가져가는 것이 정답입니다.", "해결 방향: ")

    # 3. 1~3위 상위 노출 목표 전략표
    add_h1("3. 상위 1~3위 노출 목표 최종 입찰가 세팅표")
    t = doc.add_table(rows=8, cols=6)
    headers = ["키워드", "목표 순위", "세팅 추천 입찰가", "상한선(Cap)", "어제 1위 단가", "전략적 핵심"]
    data = [
        ["퍼시스", "2~3위 사수", "3,400 ~ 3,600원", "3,700원", "4,070원", "1위(4,070원) 봇 총알받이는 피하고 2~3위에서 70% 트래픽 수거"],
        ["퍼시스책상", "1~2위 사수", "3,000 ~ 3,200원", "3,300원", "3,460원", "핵심 메인 가구 상위 점유, 품질지수 10/10 인센티브 유지"],
        ["FURSYS", "2~3위 사수", "2,300 ~ 2,400원", "2,500원", "3,080원", "소재에 영문 FURSYS 추가해 품질지수 4점→8점 상승 시 단가 자동 인하"],
        ["퍼시스의자", "1~2위 사수", "1,950 ~ 2,000원", "2,100원", "2,170원", "2위 예상가가 1,930원으로 매우 저렴, 부담 없이 최상위 점유"],
        ["퍼시스캐비닛", "1~2위 사수", "1,350 ~ 1,400원", "1,500원", "1,510원", "2위 1,330원으로 저렴, 최상위권 장악으로 납품 선점"],
        ["퍼시스책장", "1~2위 사수", "1,380 ~ 1,420원", "1,500원", "1,410원", "2위 1,370원으로 저렴, 최상위권 장악"],
        ["퍼시스비콘", "1위 완전 독점", "1,200 ~ 1,300원", "1,400원", "1,230원", "4위가 940원이므로 1,200원대로 1위 단독 독점"]
    ]
    for j, h in enumerate(headers):
        t.cell(0, j).paragraphs[0].add_run(h)
    for i, row in enumerate(data):
        for j, val in enumerate(row):
            t.cell(i+1, j).paragraphs[0].add_run(val)
    style_table(t)

    # 4. 상위 노출 시 품질지수 극대화 3대 팁
    add_h1("4. 상위 노출 유지 시 네이버 품질지수 인센티브 뽑아내는 법")
    add_bullet(" 상위에 노출될 때 광고 문구가 매력적이어야 클릭률(CTR)이 높아져 네이버 시스템이 '품질지수 7개 만점'을 주고 클릭 단가를 깎아줍니다. [공식 대리점 / 기업 대량 납품 무료 견적 / 3D 레이아웃] 등 신뢰도 높은 문구를 최상단에 배치하세요.", "클릭률(CTR) 극대화: ")
    add_bullet(" 전화번호, 주소, 가격링크, 홍보문구 등 확장 소재를 꽉 채워 광고 면적(높이)을 넓히면 CTR이 20% 이상 상승하여 품질점수 상승이 빨라집니다.", "확장 소재 풀가동: ")
    add_bullet(" 1위를 굳이 4,070원 주고 고집하지 않아도, 2위(3,600원)에만 있어도 네이버 통합검색 화면 최상단 뷰에 동일하게 크고 선명하게 노출되며 품질점수 인센티브는 1위와 똑같이 받습니다.", "2~3위의 실속: ")

    output_path = "d:/Antigravity/ads_statistics/scratch/네이버_파워링크_상위노출_품질지수_극대화전략.docx"
    doc.save(output_path)
    print("Report saved successfully:", output_path)

if __name__ == '__main__':
    create_top_rank_strategy_report()
