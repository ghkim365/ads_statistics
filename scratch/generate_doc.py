# -*- coding: utf-8 -*-
import docx
from docx.shared import Pt, Inches, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement, parse_xml
from docx.oxml.ns import qn, nsdecls

def create_report():
    doc = docx.Document()

    # 페이지 여백
    sections = doc.sections
    for s in sections:
        s.top_margin = Inches(0.8)
        s.bottom_margin = Inches(0.8)
        s.left_margin = Inches(0.8)
        s.right_margin = Inches(0.8)

    # 기본 스타일 설정
    normal_style = doc.styles['Normal']
    normal_style.font.name = '맑은 고딕'
    normal_style.font.size = Pt(10)
    normal_style.font.color.rgb = RGBColor(0x33, 0x33, 0x33)
    normal_style._element.rPr.rFonts.set(qn('w:eastAsia'), '맑은 고딕')

    def add_p(text="", bold=False, space_after=4, color=None):
        p = doc.add_paragraph()
        p.paragraph_format.space_after = Pt(space_after)
        p.paragraph_format.line_spacing = 1.2
        if text:
            run = p.add_run(text)
            run.font.name = '맑은 고딕'
            run.font.size = Pt(10)
            run.bold = bold
            run._element.rPr.rFonts.set(qn('w:eastAsia'), '맑은 고딕')
            if color:
                run.font.color.rgb = color
        return p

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

    def add_bullet(text, bold_prefix="", level=0):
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
            # 행 높이
            trPr = row._tr.get_or_add_trPr()
            trHeight = parse_xml(r'<w:trHeight {} w:val="320" w:hRule="atLeast"/>'.format(nsdecls('w')))
            trPr.append(trHeight)
            for j, cell in enumerate(row.cells):
                tcPr = cell._tc.get_or_add_tcPr()
                if i == 0:
                    shd = parse_xml(r'<w:shd {} w:fill="F2F4F7"/>'.format(nsdecls('w')))
                    tcPr.append(shd)
                # 안쪽 여백
                tcMar = parse_xml(r'<w:tcMar {}><w:top w:w="100" w:type="dxa"/><w:bottom w:w="100" w:type="dxa"/><w:left w:w="150" w:type="dxa"/><w:right w:w="150" w:type="dxa"/></w:tcMar>'.format(nsdecls('w')))
                tcPr.append(tcMar)
                # 폰트 지정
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
    t_run = title_p.add_run("네이버 검색광고 파워링크 입찰가 급등 원인 분석 및 실전 대응 전략 보고서")
    t_run.font.name = '맑은 고딕'
    t_run.font.size = Pt(16)
    t_run.bold = True
    t_run.font.color.rgb = RGBColor(0x1F, 0x4E, 0x79)
    t_run._element.rPr.rFonts.set(qn('w:eastAsia'), '맑은 고딕')

    sub_p = doc.add_paragraph()
    sub_p.paragraph_format.space_after = Pt(14)
    s_run = sub_p.add_run("대상 키워드군: 퍼시스 브랜드 검색광고 (퍼시스, 퍼시스책상, FURSYS 등) | 기준일: 2026-10-15")
    s_run.font.name = '맑은 고딕'
    s_run.font.size = Pt(9)
    s_run.font.color.rgb = RGBColor(0x7F, 0x7F, 0x7F)
    s_run._element.rPr.rFonts.set(qn('w:eastAsia'), '맑은 고딕')

    # 1. 현황 진단 요약
    add_h1("1. 현황 진단 요약 (관리화면 및 노출 현황)")
    
    t = doc.add_table(rows=8, cols=6)
    headers = ["키워드", "현재 설정 입찰가", "PC 4위 예상 입찰가", "광고 연관지수", "상태/진단", "권장 대응"]
    data = [
        ["퍼시스", "3,380원", "3,200원", "10/10 (양호)", "노출권 바닥 단가 비정상 폭등", "입찰가 Cap (1,800~2,000원) 설정 후 관망"],
        ["퍼시스책상", "2,650원", "2,500원", "10/10 (양호)", "주요 메인 품목 동반 치킨게임", "입찰가 Cap (1,600~1,800원) 방어"],
        ["FURSYS", "2,290원", "1,700원", "4/10 (평균)", "연관지수 패널티 + 단가 갭 큼", "그룹 분리 & 소재 영문 최적화 (2,290원→1,700원)"],
        ["퍼시스의자", "2,170원", "-", "10/10 (양호)", "핵심 서브 카테고리", "전환율 대비 CPA 적정선 유지"],
        ["퍼시스캐비닛", "1,510원", "-", "10/10 (양호)", "안정적 가격대 유지", "예산 집중 유지 (고효율 방어)"],
        ["퍼시스책장", "1,410원", "-", "9/10 (양호)", "안정적 가격대 유지", "예산 집중 유지 (고효율 방어)"],
        ["퍼시스비콘", "1,230원", "-", "10/10 (양호)", "세부 회의실 품목 최저가 수준", "예산 비중 확대 (고수익 롱테일)"]
    ]
    for j, h in enumerate(headers):
        t.cell(0, j).paragraphs[0].add_run(h)
    for i, row in enumerate(data):
        for j, val in enumerate(row):
            t.cell(i+1, j).paragraphs[0].add_run(val)
    style_table(t)

    # 2. 입찰가 폭등의 핵심 원인 심층 분석
    add_h1("2. 입찰가 폭등의 핵심 원인 심층 분석")

    add_h2("(1) 상위 4개사 간 자동입찰(입찰봇) 치킨게임에 따른 '하한선 연쇄 상승'")
    add_bullet(" 보통 특정 대리점이 1위를 차지하려고 경쟁할 때는 1~2위만 3천 원대 이상으로 튀고, 3~4위는 1천 원대 후반에 머무는 것이 일반적인 패턴입니다.", "현상: ")
    add_bullet(" 그러나 PC 통합검색 4위 평균 입찰가가 '퍼시스' 3,200원, '퍼시스책상' 2,500원에 달한다는 것은 최소 4개 이상의 주요 공식/전문 대리점(퍼시스몰, 퍼시스프로젝트오피스, 퍼시스오피스하이브 등)이 동시에 '1~4위 유지 자동입찰 솔루션'을 10원~50원 단위 가산 방식으로 가동 중임을 의미합니다.", "원인: ")
    add_bullet(" 상대방 봇이 올리면 내 봇이 따라 올리고, 다시 상대 봇이 맞대응하면서 노출권 전체의 바닥 단가 자체가 시스템 상한선까지 연쇄 견인되는 구조적 거품입니다.", "결과: ")

    add_h2("(2) 네이버 파워링크 2nd Price Auction(차순위 입찰 과금)에 따른 수익성 붕괴 위험")
    add_bullet(" 파워링크는 내가 적어낸 금액이 아니라 '내 바로 뒷 순위 경쟁자의 입찰가 + 10원'이 실제 클릭당 비용(CPC)으로 결제됩니다.", "과금 구조: ")
    add_bullet(" 4위 예상 입찰가가 3,200원이라는 것은 1~3위에 노출되는 순간 클릭 1회당 3,200원~3,380원이 실시간으로 빠져나간다는 뜻입니다.", "실제 부담: ")
    add_bullet(" 사무용 B2B 가구의 일반적인 견적/상담 전환율(2~3%) 감안 시, 문의 1건을 얻기 위해 클릭 비용으로만 10만 원~17만 원이 소진되어 정상 마진을 확보할 수 없는 적자 구조로 전락합니다.", "CPA 영향: ")

    add_h2("(3) FURSYS 키워드의 광고 연관지수 4/10 패널티")
    add_bullet(" '퍼시스'와 '퍼시스책상'은 연관지수가 10/10(양호)인 반면, 영문 'FURSYS'는 4/10(평균)에 불과합니다.", "문제점: ")
    add_bullet(" 네이버 검색광고 알고리즘은 [입찰가 × 품질지수(연관지수)]로 노출 순위를 결정하므로, 연관지수가 낮으면 남들보다 30%~50% 더 높은 단가를 적어내야만 동일 순위에 노출됩니다. 즉, 비효율적으로 돈을 태우고 있는 상태입니다.", "메커니즘: ")

    add_h2("(4) 브라우저 시크릿 모드 검색이 무의미한 기술적 배경")
    add_bullet(" 개인 브라우저에서 '시크릿 창'을 열어 검색하더라도 무의미합니다. 네이버 검색엔진은 검색자의 IP 지역, 시간대, 유저 세그먼트, 실시간 서빙 버킷(URL 파라미터 buckets=impression-neo-SA_SERVING...)에 따라 순위와 광고 노출 여부를 다르게 분기합니다.", "동적 서빙: ")
    add_bullet(" 정확한 순위 점검은 네이버 광고관리시스템의 [도구 > 광고 노출 현황 검사] 또는 [도구 > 키워드 도구]를 통해 고정 환경에서 조회해야 객관적입니다.", "정확한 확인법: ")

    # 3. 즉시 실행 전략
    add_h1("3. 즉각적인 실전 대응 전략 (액션 플랜)")

    add_h2("Action 1: 메인 키워드 '옵션: 최대 입찰가(Cap)' 강제 한도 설정")
    add_bullet("관리시스템 입찰가 일괄 변경 창에서 [v] 옵션: 최대 입찰가 체크박스를 반드시 활성화합니다.")
    add_bullet("수익 방어 기준선(퍼시스: 1,800원~2,000원, 퍼시스책상: 1,600원~1,800원)을 상한선으로 입력합니다.")
    add_bullet("순위별 평균가가 3,200원 이상 치솟더라도 내가 설정한 상한선 이상으로는 과금되지 않아 예산 폭탄을 완벽히 방어합니다.")

    add_h2("Action 2: 4위 맞춤 상향 대신 5위 이하/최소 노출 단가로 관망 (순위 양보 작전)")
    add_bullet("현재 4위 예상가인 3,200원으로 맞춤 상향할 경우 경쟁사의 입찰 봇이 이를 즉시 감지하여 3,250원, 3,300원으로 추가 인상하여 치킨게임에 휘말립니다.")
    add_bullet("따라서 입찰가를 과감하게 낮추어 PC 5위권 이하 또는 정상 기준가로 설정하고, 2~3일간 상위 경쟁사의 일일 비즈머니 소진 추이 및 입찰봇 설정 변경을 관망하는 것이 현명합니다.")

    add_h2("Action 3: 고효율 중·하위 세부 카테고리(롱테일)로 광고비 재배치")
    add_bullet("메인 키워드에서 절감된 예산을 연관지수 9~10점이고 단가가 1,200원~1,500원대인 안정적 키워드('퍼시스책장', '퍼시스캐비닛', '퍼시스비콘', '퍼시스의자')로 재배치합니다.")
    add_bullet("추가 확장 키워드: '퍼시스 모션데스크 모델명', '퍼시스 회의용테이블', '사무실 인테리어 가구 견적', '퍼시스 납품 견적' 등 구매 전환 목적이 명확한 롱테일 키워드를 발굴해 등록합니다.")

    add_h2("Action 4: 영문 'FURSYS' 키워드 그룹 분리 및 소재 최적화")
    add_bullet("현재 혼합되어 있는 'A_퍼시스' 그룹에서 'FURSYS'를 별도 광고그룹(예: 'A_영문_FURSYS')으로 분리합니다.")
    add_bullet("광고 제목 및 확장 소재 설명 문구에 영문 브랜드명 'FURSYS'를 직접 포함시켜 연관지수를 4/10에서 8~10/10으로 개선합니다.")
    add_bullet("연관지수가 올라가면 예상 4위 단가(1,700원)보다 훨씬 저렴한 단가로도 상위 노출이 가능해집니다.")

    add_h2("Action 5: 시간대/요일별 노출 가중치 최적화")
    add_bullet("B2B 기업 가구 및 견적 문의는 평일 업무시간에 집중됩니다. 야간(20:00~08:00) 및 주말에는 입찰가 가중치를 50~70%로 낮추고, 평일 09:00~18:00 골든타임에만 가중치 100%를 적용하여 불필요한 클릭 비용을 방어합니다.")

    doc.save("d:/Antigravity/ads_statistics/scratch/네이버_검색광고_퍼시스_입찰가급등_원인분석_및_대응전략.docx")
    print("Document successfully created.")

if __name__ == '__main__':
    create_report()
