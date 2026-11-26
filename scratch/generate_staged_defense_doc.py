# -*- coding: utf-8 -*-
import docx
from docx.shared import Pt, Inches, RGBColor
from docx.oxml import parse_xml
from docx.oxml.ns import qn, nsdecls

def create_staged_defense_manual():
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
    t_run = title_p.add_run("퍼시스 파워링크 2년 실전 노하우 기반 '단계적 계단식 방어 입찰 룰북'")
    t_run.font.name = '맑은 고딕'
    t_run.font.size = Pt(16)
    t_run.bold = True
    t_run.font.color.rgb = RGBColor(0x1F, 0x4E, 0x79)
    t_run._element.rPr.rFonts.set(qn('w:eastAsia'), '맑은 고딕')

    sub_p = doc.add_paragraph()
    sub_p.paragraph_format.space_after = Pt(14)
    s_run = sub_p.add_run("기본 1순위 타깃 → 과열 시 2순위 → 더 심화 시 3순위 (마지노선 4위) 단계별 매뉴얼")
    s_run.font.name = '맑은 고딕'
    s_run.font.size = Pt(9.5)
    s_run.font.color.rgb = RGBColor(0x7F, 0x7F, 0x7F)
    s_run._element.rPr.rFonts.set(qn('w:eastAsia'), '맑은 고딕')

    # 1. 2년 실전 경험의 핵심 원칙 정립
    add_h1("1. 2년 현장 데이터가 증명한 핵심 입찰 원칙")
    add_bullet(" 기본값은 항상 '1순위 노출'이 정답입니다. 주문 전환의 60~70%가 최상단에서 발생하기 때문입니다.", "원칙 1 (기본 포지션): ")
    add_bullet(" 그러나 상위 경쟁사들이 자동입찰 봇으로 4천 원대 이상 치킨게임을 걸어오면, 무작정 1위를 고집하다 비즈머니가 고갈되므로 '2순위 ➡️ 3순위'로 한 계단씩 내려서 방어합니다.", "원칙 2 (계단식 후퇴): ")
    add_bullet(" 오늘 0원 사태에서 확인되었듯, '5위 이하'로 내려가면 노출 뷰가 무너지며 주문 자체가 증발합니다. 따라서 우리 몰의 '절대 마지노선은 4순위'입니다.", "원칙 3 (절대 마지노선): ")

    # 2. 단계별 대응 시나리오 표
    add_h1("2. 상황별 단계적(계단식) 입찰 대응 시나리오 표")
    t = doc.add_table(rows=5, cols=5)
    headers = ["단계", "경쟁 및 시장 상황", "목표 순위", "퍼시스 메인 입찰가", "행동 가이드라인"]
    data = [
        ["1단계 (평시/정상)", "단가 안정 (1위 3,000원대 초반 이하)", "1순위 유지", "3,800 ~ 4,000원", "트래픽 및 주문 100% 흡수 (카페24 일매출 1,000만 원 견인)"],
        ["2단계 (경쟁 1차과열)", "1위 4천원 초과, 봇 치킨게임 시작", "2순위 후퇴", "3,620원 선", "1위 총알받이 피하고 2위에서 80% 유입 유지"],
        ["3단계 (현재 상황 ⭐)", "상위 2~3개사 동시 봇 가동 과열", "3순위 후퇴 (현재)", "3,380원 선", "현재 세팅값. 3위에서 유입 회복하면서 오후 소진 속도 관망"],
        ["4단계 (마지노선 방어)", "오후 비즈머니 소진율 과다(25만 원 초과)", "4순위 임시 방어", "3,200원 선", "최후 마지노선. 4위 유지하며 경쟁사 일예산 소진 대기 (5위 이하는 금지)"]
    ]
    for j, h in enumerate(headers):
        t.cell(0, j).paragraphs[0].add_run(h)
    for i, row in enumerate(data):
        for j, val in enumerate(row):
            t.cell(i+1, j).paragraphs[0].add_run(val)
    style_table(t)

    # 3. 오늘 오후 관망 및 판단 기준
    add_h1("3. 오늘 목요일 오후 관망 및 판단 기준 (Check-Point)")
    add_bullet(" 현재 3순위(퍼시스 3,380원 / 퍼시스책상 2,650원 / FURSYS 2,290원)를 그대로 고정해 둡니다.", "① 현상 유지: ")
    add_bullet(" 오후 2시~3시경 네이버 광고센터 비즈머니 소진액을 확인합니다. 총 소진액이 5~7만 원 선에서 완만하게 유지되면 3순위 성공입니다.", "② 1차 점검 (14:00): ")
    add_bullet(" 만약 오후 3시 이전에 비즈머니가 10만 원 이상 급격히 소진되면서 부담이 커질 경우에만, 4순위(퍼시스 3,200원 / 책상 2,500원)로 한 단계만 더 내려서 방어합니다.", "③ 2차 액션 기준: ")
    add_bullet(" 오후 업무시간 동안 카페24의 장바구니 담김 및 신규 결제가 1~2건 이상 다시 올라오기 시작하는지 함께 대조합니다.", "④ 주문 회복 대조: ")

    output_path = "d:/Antigravity/ads_statistics/docs/퍼시스_파워링크_계단식_방어입찰_실전룰북.docx"
    doc.save(output_path)
    print("Report saved successfully:", output_path)

if __name__ == '__main__':
    create_staged_defense_manual()
