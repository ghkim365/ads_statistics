# -*- coding: utf-8 -*-
import docx
from docx.shared import Pt, Inches, RGBColor
from docx.oxml import parse_xml
from docx.oxml.ns import qn, nsdecls

def create_bid_strategy_report():
    doc = docx.Document()

    # 페이지 여백
    for s in doc.sections:
        s.top_margin = Inches(0.8)
        s.bottom_margin = Inches(0.8)
        s.left_margin = Inches(0.8)
        s.right_margin = Inches(0.8)

    # 기본 스타일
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
                tcMar = parse_xml(r'<w:tcMar {}><w:top w:w="100" w:type="dxa"/><w:bottom w:w="100" w:type="dxa"/><w:left w:w="150" w:type="dxa"/><w:right w:w="150" w:type="dxa"/></w:tcMar>'.format(nsdecls('w')))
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
    t_run = title_p.add_run("비즈머니 소진율 기반 파워링크 입찰가 유지 및 방어 실행 가이드")
    t_run.font.name = '맑은 고딕'
    t_run.font.size = Pt(16)
    t_run.bold = True
    t_run.font.color.rgb = RGBColor(0x1F, 0x4E, 0x79)
    t_run._element.rPr.rFonts.set(qn('w:eastAsia'), '맑은 고딕')

    sub_p = doc.add_paragraph()
    sub_p.paragraph_format.space_after = Pt(14)
    s_run = sub_p.add_run("잔여 비즈머니: 483,858원 | 어제 실적: 126,180원 | 현재 소진율: 13% (19,325원)")
    s_run.font.name = '맑은 고딕'
    s_run.font.size = Pt(9.5)
    s_run.font.color.rgb = RGBColor(0x7F, 0x7F, 0x7F)
    s_run._element.rPr.rFonts.set(qn('w:eastAsia'), '맑은 고딕')

    # 1. 비즈머니 현황 분석
    add_h1("1. 비즈머니 현황 및 속도 진단")
    add_bullet(" 483,858원 보유 (어제 일 소진 126,180원 기준 약 3.8일 치 예산)", "잔여 비즈머니: ")
    add_bullet(" 오전 10시 40분 기준 19,325원 소진 (어제 대비 13% 수준)", "현재 소진 추이: ")
    add_bullet(" 오전 10시 40분은 B2B 업무 트래픽이 집중되는 시간대로, 어제 일 소진액(12.6만 원)의 13%만 소진되었다는 것은 현재 상위 3개 키워드에서 1~3위 무리한 입찰을 자제하여 불필요한 예산 급격 소진이 억제되고 있음을 뜻합니다.", "속도 진단: ")
    add_bullet(" 만약 4위 평균가(3,200원)에 맞춰 입찰을 상향했다면, 지금 시간대에 이미 5~7만 원 이상 소진되었을 것입니다. 현재 소진 속도는 매우 긍정적이며 방어가 유효한 상태입니다.", "시사점: ")

    # 2. 키워드별 구체적 입찰가 유지 수치표
    add_h1("2. 키워드별 구체적 입찰가 유지 수치표")
    t = doc.add_table(rows=8, cols=6)
    headers = ["키워드", "현재 설정가", "조정 유지 입찰가", "최대 입찰가(Cap)", "목표 순위", "관리 전략"]
    data = [
        ["퍼시스", "3,380원", "1,800 ~ 2,000원", "2,000원", "PC 5위 이하 / 관망", "4위 경쟁 이탈, 치킨게임 봇 거품 빠질 때까지 관망"],
        ["퍼시스책상", "2,650원", "1,600 ~ 1,800원", "1,800원", "PC 4~5위 방어", "단가 급등 억제, 책상 품목 상담 전환 마진 확보"],
        ["FURSYS", "2,290원", "1,500 ~ 1,700원", "1,700원", "PC 4~5위", "광고그룹 분리 및 소재에 FURSYS 삽입 (품질지수 개선)"],
        ["퍼시스의자", "2,170원", "2,170원 (현상유지)", "2,200원", "PC 3~4위", "전환율 양호, 현행 단가 그대로 유지"],
        ["퍼시스캐비닛", "1,510원", "1,510원 (현상유지)", "1,600원", "PC 2~3위", "가격 안정권, 예산 상시 유지"],
        ["퍼시스책장", "1,410원", "1,410원 (현상유지)", "1,500원", "PC 2~3위", "가격 안정권, 고효율 롱테일"],
        ["퍼시스비콘", "1,230원", "1,230 ~ 1,350원", "1,400원", "PC 1~2위", "초안정 저단가, 적극 노출로 고마진 전환 유도"]
    ]
    for j, h in enumerate(headers):
        t.cell(0, j).paragraphs[0].add_run(h)
    for i, row in enumerate(data):
        for j, val in enumerate(row):
            t.cell(i+1, j).paragraphs[0].add_run(val)
    style_table(t)

    # 3. 입찰가 유지 및 운영 4대 룰
    add_h1("3. 입찰가 유지 및 실전 운영 4대 규칙")
    add_h2("규칙 1: [옵션: 최대 입찰가(Cap)]를 체크하고 '2,000원'을 절대 한도로 설정")
    add_bullet("관리시스템에서 입찰가를 직접 낮추는 것과 동시에, 입찰가 변경 창의 [v] 옵션: 최대 입찰가에 2,000원(책상은 1,800원)을 반드시 입력합니다.")
    add_bullet("경쟁사 입찰봇이 4위가를 3,500원, 4,000원으로 더 밀어올려도 내 광고는 절대 2,000원 초과 금액으로 과금되지 않아 비즈머니 급속 고갈을 원천 차단합니다.")

    add_h2("규칙 2: 2~3일간 '순위 양보(PC 5위 이하)' 작전 유지")
    add_bullet("상위 1~4위 봇을 돌리는 업체들은 일 예산이 한정되어 있거나, 클릭당 3천 원대 비용을 며칠간 감당하지 못해 비즈머니가 고갈되거나 상한을 내리게 됩니다.")
    add_bullet("내가 4위에 맞불을 놓지 않고 5위권으로 비켜서 있으면, 경쟁사들끼리 비싼 단가로 비즈머니를 빠르게 소진하며 자멸하게 됩니다.")

    add_h2("규칙 3: 비즈머니 일 소진 한도(Daily Budget) 안전장치 가동")
    add_bullet("현재 보유 비즈머니가 약 48만 원이므로, '퍼시스_PC' 캠페인 또는 광고그룹 일일 허용 예산을 80,000원~100,000원으로 제한 설정해 두는 것을 권장합니다.")
    add_bullet("오후 피크타임에 이상 트래픽이나 어뷰징 클릭이 들어오더라도 하루 최대 8~10만 원 선에서 멈추도록 통제할 수 있습니다.")

    add_h2("규칙 4: FURSYS 키워드의 품질지수(연관지수) 개선 작업")
    add_bullet("현재 4/10점으로 낮은 FURSYS 키워드는 1,700원으로 입찰가를 낮춰두고, 광고 소재 제목/설명에 영문 'FURSYS'를 넣어 8점 이상으로 끌어올립니다.")
    add_bullet("품질지수가 개선되면 나중에 1,500원 이하로 입찰해도 상위권 노출이 가능해집니다.")

    output_path = "d:/Antigravity/ads_statistics/scratch/네이버_검색광고_입찰가_유지및방어_실행가이드.docx"
    doc.save(output_path)
    print("Report saved successfully:", output_path)

if __name__ == '__main__':
    create_bid_strategy_report()
