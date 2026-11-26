# -*- coding: utf-8 -*-
import docx
from docx.shared import Pt, Inches, RGBColor
from docx.oxml import parse_xml
from docx.oxml.ns import qn, nsdecls

def create_strategic_bidding_direction():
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
    t_run = title_p.add_run("퍼시스 파워링크 실시간 노출 분석 기반 입찰가 전략 및 방향성 수립")
    t_run.font.name = '맑은 고딕'
    t_run.font.size = Pt(16)
    t_run.bold = True
    t_run.font.color.rgb = RGBColor(0x1F, 0x4E, 0x79)
    t_run._element.rPr.rFonts.set(qn('w:eastAsia'), '맑은 고딕')

    sub_p = doc.add_paragraph()
    sub_p.paragraph_format.space_after = Pt(14)
    s_run = sub_p.add_run("노출 현황 분석지: 서울 서초구 서초동 | 주요 경쟁사 순위 구도 및 실질 CPC 대조")
    s_run.font.name = '맑은 고딕'
    s_run.font.size = Pt(9.5)
    s_run.font.color.rgb = RGBColor(0x7F, 0x7F, 0x7F)
    s_run._element.rPr.rFonts.set(qn('w:eastAsia'), '맑은 고딕')

    # 1. 서초동 노출 화면 분석
    add_h1("1. 서울 서초동 기준 실시간 노출 화면 정밀 분석")
    add_bullet(" 1위 퍼시스몰(fursysmall.com) → 2위 퍼시스 공식판매점 /기업전용(leadersopc.com) → 3위 퍼시스 기업 전용(fursys-project.com) → 4위 퍼시스 전국 상담 가능! 오피스 컨설팅(fursys-officehive.com) → 5위 블로그형 대리점(blog.naver.com/pjw9733) → 6위 퍼시스 전문 컨설팅(spacenoc.co.kr)", "노출 순위 서열: ")
    add_bullet(" 1~4위 업체들이 기업 전용/오피스 컨설팅 등 대형 B2B 고객을 타깃으로 3,200원 이상의 봇 경쟁을 펼치며 고착화되어 있습니다.", "경쟁 구도: ")
    add_bullet(" 그러나 실적 표를 보면 '퍼시스' 키워드의 평균 실제 클릭당 비용(CPC)은 3,018원에 달해 전체 비용의 절반 이상(57,348원)을 단 1개 키워드가 삼키고 있습니다. 반면 '퍼시스책상'은 평균 CPC 2,172원, '퍼시스의자'는 1,402원으로 훨씬 경제적입니다.", "실제 CPC 성과: ")

    # 2. 입찰가 방향성 3대 원칙
    add_h1("2. 입찰가를 어떻게 가져가야 하는가? (핵심 방향성 3대 원칙)")

    add_h2("방향 1: 1~3위 '치킨게임 경쟁'은 버리고, '실속형 4~5위'에 안착")
    add_bullet(" 비즈머니를 계속 충전할 자금력이 있더라도, 1클릭에 3,300원씩 내는 것은 대리점 영업 마진(보통 15~25%) 대비 명백한 손해입니다.", "수익성 관점: ")
    add_bullet(" 네이버 PC 파워링크는 1페이지에 10개까지 노출되며, 기업 구매 담당자(총무팀, 대표)는 1위만 누르고 끝내지 않고 1위부터 5위까지 3~4개 업체를 비교 견적합니다.", "고객 행동 패턴: ")
    add_bullet(" 따라서 3,380원짜리 1~3위 자리는 남들에게 비싸게 태우게 두고, 우리는 4~5위(2,000원~2,500원 선)에 자리를 잡아 클릭 단가를 30~40% 절감한 상태로 비교 견적 풀에 들어가는 것이 가장 현명합니다.", "실행 방향: ")

    add_h2("방향 2: '대표 키워드'는 방어, '구매 전환 키워드'에 예산 공격적 재배치")
    add_bullet(" 실적 데이터를 보면 '퍼시스'는 클릭당 3,018원인데 반해, 실제 구매 의도가 뚜렷한 '퍼시스의자'(1,402원), '퍼시스책상'(2,172원), '퍼시스캐비닛'(1,344원)은 절반 이하 가격입니다.", "단가 격차: ")
    add_bullet(" '퍼시스'라는 단어 자체는 단순 브랜드 인지나 카탈로그 검색 유입이 많지만, '퍼시스책상', '퍼시스비콘', '모션데스크', '중역가구' 등은 당장 사무실에 가구가 필요한 실제 바이어입니다.", "전환 품질: ")
    add_bullet(" 따라서 메인 '퍼시스'는 입찰가 2,400원~2,500원으로 Cap을 씌워 방어하고, 남는 예산으로 책상/의자/회의실/수납장 키워드의 순위를 1~2위로 끌어올리는 공격적 배분이 정답입니다.", "배분 전략: ")

    add_h2("방향 3: 'FURSYS' 영문 키워드의 구조적 낭비 해결 (연관지수 4점)")
    add_bullet(" 현재 FURSYS 입찰가를 1,700원으로 낮추셨는데, 연관지수가 4/10점으로 낮아 1,700원을 써도 노출 경쟁력이 떨어집니다.", "원인: ")
    add_bullet(" 광고 제목/설명 문구에 영문 'FURSYS'를 직접 추가하여 연관지수를 8~10점으로 올리면, 1,200원~1,500원만 써도 3~4위에 바로 안착할 수 있습니다.", "해결책: ")

    # 3. 확정 실행 입찰가 세팅표
    add_h1("3. 바로 적용할 실전 입찰가 세팅 권장표")
    t = doc.add_table(rows=8, cols=5)
    headers = ["키워드", "현재 변경한 값", "최종 권장 세팅가", "전략적 역할", "실행 효과"]
    data = [
        ["퍼시스", "3,200원", "2,400 ~ 2,500원", "비교견적 4~5위 안착", "CPC 3,000원대 → 2,400원대로 절감하면서 노출 유지"],
        ["퍼시스책상", "2,500원", "2,200 ~ 2,400원", "메인 품목 3~4위 방어", "전환율 대비 적정 마진 확보"],
        ["FURSYS", "1,700원", "1,700원 (현행 유지)", "영문 틈새 트래픽", "소재에 영문 추가 후 품질지수 상승 시 1,400원으로 하향"],
        ["퍼시스의자", "2,170원", "2,170원 (현행 유지)", "효자 품목 (CPC 1,400원대)", "현재도 효율이 매우 좋으므로 그대로 유지"],
        ["퍼시스캐비닛", "1,510원", "1,510 ~ 1,600원", "고마진 서브 1~2위 공격", "경쟁이 적고 단가가 싸므로 상위권 점유"],
        ["퍼시스책장", "1,410원", "1,410 ~ 1,500원", "고마진 서브 1~2위 공격", "경쟁이 적고 단가가 싸므로 상위권 점유"],
        ["퍼시스비콘", "1,230원", "1,300 ~ 1,400원", "회의실 전문 1위 공격", "CPC 886원으로 매우 저렴, 공격적 상위 노출"]
    ]
    for j, h in enumerate(headers):
        t.cell(0, j).paragraphs[0].add_run(h)
    for i, row in enumerate(data):
        for j, val in enumerate(row):
            t.cell(i+1, j).paragraphs[0].add_run(val)
    style_table(t)

    output_path = "d:/Antigravity/ads_statistics/scratch/퍼시스_파워링크_입찰가_방향성_및_전략수립.docx"
    doc.save(output_path)
    print("Report saved successfully:", output_path)

if __name__ == '__main__':
    create_strategic_bidding_direction()
