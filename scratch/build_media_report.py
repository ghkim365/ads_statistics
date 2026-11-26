# -*- coding: utf-8 -*-
import docx
from docx.shared import Pt, Inches, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT, WD_ALIGN_VERTICAL
from docx.oxml import OxmlElement, parse_xml
from docx.oxml.ns import qn, nsdecls

def create_report():
    doc = docx.Document()
    
    # 여백 설정
    sections = doc.sections
    for section in sections:
        section.top_margin = Inches(1.0)
        section.bottom_margin = Inches(1.0)
        section.left_margin = Inches(1.0)
        section.right_margin = Inches(1.0)
        
    # 기본 스타일 (맑은 고딕 / 10pt)
    style = doc.styles['Normal']
    font = style.font
    font.name = '맑은 고딕'
    font.size = Pt(10)
    font.color.rgb = RGBColor(0x33, 0x33, 0x33)
    
    # 헬퍼 함수: 제목 생성
    def add_custom_heading(text, level):
        p = doc.add_paragraph()
        p.paragraph_format.space_before = Pt(12)
        p.paragraph_format.space_after = Pt(6)
        run = p.add_run(text)
        run.bold = True
        run.font.name = '맑은 고딕'
        if level == 1:
            run.font.size = Pt(14)
            run.font.color.rgb = RGBColor(0x1B, 0x36, 0x5D) # Navy
        elif level == 2:
            run.font.size = Pt(12)
            run.font.color.rgb = RGBColor(0x2B, 0x5C, 0x8F)
        elif level == 3:
            run.font.size = Pt(10)
            run.font.color.rgb = RGBColor(0x33, 0x33, 0x33)
        return p

    # 타이틀
    p_title = doc.add_paragraph()
    p_title.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_title.paragraph_format.space_after = Pt(18)
    r_title = p_title.add_run("다채널 광고 성과 집계 및 매체별 기여도 정밀 분석 보고서")
    r_title.bold = True
    r_title.font.name = '맑은 고딕'
    r_title.font.size = Pt(16)
    r_title.font.color.rgb = RGBColor(0x1B, 0x36, 0x5D)

    # 서브타이틀
    p_sub = doc.add_paragraph()
    p_sub.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    p_sub.paragraph_format.space_after = Pt(12)
    r_sub = p_sub.add_run("작성일: 2026년 10월 01일 | 대상 기간: 2026-09-01 ~ 2026-09-29 | 작성: 마케팅분석팀")
    r_sub.font.name = '맑은 고딕'
    r_sub.font.size = Pt(9)
    r_sub.font.color.rgb = RGBColor(0x77, 0x77, 0x77)

    # 1. 개요 및 요약
    add_custom_heading("1. 분석 개요 및 핵심 데이터 요약", 1)
    
    p = doc.add_paragraph()
    p.add_run("본 보고서는 2026년 9월 1일부터 9월 29일까지 집계된 네이버 광고, 구글 광고 및 교차 유입, 오가닉(자연 유입) 데이터를 바탕으로 매체별 성과 및 기여 구조를 다각도로 분석한 결과입니다.")

    # 표 생성 (매체 성과)
    table = doc.add_table(rows=6, cols=7)
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    
    headers = ["매체 경로", "광고비(원)", "클릭수", "전환수", "전환매출액(원)", "전체 매출 비중", "ROAS"]
    data = [
        ["구글 광고", "1,180,641", "3,054회", "17건", "13,797,371", "12.18%", "1,168.6%"],
        ["네이버 광고", "3,784,698", "6,043회", "21건", "14,584,514", "12.87%", "385.4%"],
        ["Google → Naver (교차유입)", "-", "-", "4건", "3,468,814", "3.06%", "-"],
        ["오가닉 / 자연유입 (기타)", "-", "-", "0건", "81,470,944", "71.89%", "-"],
        ["합계 (자사몰 전체)", "4,965,339", "9,097회", "42건", "113,321,643", "100.00%", "2,282.3%"]
    ]
    
    # 헤더 작성
    hdr_cells = table.rows[0].cells
    for idx, text in enumerate(headers):
        hdr_cells[idx].text = text
        hdr_cells[idx].paragraphs[0].runs[0].font.bold = True
        hdr_cells[idx].paragraphs[0].runs[0].font.name = '맑은 고딕'
        hdr_cells[idx].paragraphs[0].runs[0].font.size = Pt(9)
        hdr_cells[idx].paragraphs[0].alignment = WD_ALIGN_PARAGRAPH.CENTER
        
        # 헤더 배경색 (Navy)
        shd = parse_xml(f'<w:shd {nsdecls("w")} w:fill="1B365D"/>')
        hdr_cells[idx]._tc.get_or_add_tcPr().append(shd)
        hdr_cells[idx].paragraphs[0].runs[0].font.color.rgb = RGBColor(0xFF, 0xFF, 0xFF)

    # 데이터 행 작성
    for r_idx, row_data in enumerate(data):
        row_cells = table.rows[r_idx + 1].cells
        for c_idx, val in enumerate(row_data):
            row_cells[c_idx].text = val
            p_cell = row_cells[c_idx].paragraphs[0]
            r_cell = p_cell.runs[0]
            r_cell.font.name = '맑은 고딕'
            r_cell.font.size = Pt(9)
            
            if r_idx == 4: # 합계 행 굵게
                r_cell.bold = True
                
            if c_idx in [1, 2, 3, 4, 5, 6]:
                p_cell.alignment = WD_ALIGN_PARAGRAPH.RIGHT
            else:
                p_cell.alignment = WD_ALIGN_PARAGRAPH.LEFT
                
            # 얼룩무늬 행 배경색
            if r_idx % 2 == 1:
                shd = parse_xml(f'<w:shd {nsdecls("w")} w:fill="F8F9FA"/>')
                row_cells[c_idx]._tc.get_or_add_tcPr().append(shd)

    doc.add_paragraph().paragraph_format.space_after = Pt(6)

    # 2. 매체별 지표 구조 분석
    add_custom_heading("2. 매체별 성과 지표 비교", 1)
    
    p = doc.add_paragraph()
    p.add_run("구글 광고는 집행 광고비 118만 원 대비 전환매출액 1,379만 원을 기록하여 ").font.name = '맑은 고딕'
    r_bold = p.add_run("ROAS 1,168.6%")
    r_bold.bold = True
    r_bold.font.name = '맑은 고딕'
    p.add_run("로 집계되었습니다. 네이버 광고는 광고비 378만 원 집행에 전환매출액 1,458만 원을 기록하여 ").font.name = '맑은 고딕'
    r_bold2 = p.add_run("ROAS 385.4%")
    r_bold2.bold = True
    r_bold2.font.name = '맑은 고딕'
    p.add_run("로 집계됩니다.").font.name = '맑은 고딕'
    
    p_info = doc.add_paragraph()
    p_info.paragraph_format.left_indent = Inches(0.2)
    r_info = p_info.add_run("참고: 단일 ROAS 지표는 개별 매체의 집행 목적 및 유입 경로 특성에 따라 차이가 나타나며, 전체 유입 경로 분석을 함께 고려할 필요가 있습니다.")
    r_info.font.name = '맑은 고딕'
    r_info.font.size = Pt(9.5)

    # 3. 매체별 유입 경로 및 역할 분석
    add_custom_heading("3. 매체별 유입 경로 및 역할 분석", 1)

    add_custom_heading("① 고객 유입 퍼널(Funnel) 단계 분석", 2)
    p = doc.add_paragraph()
    p.paragraph_format.left_indent = Inches(0.2)
    p.add_run("• ").bold = True
    p.add_run("네이버 광고: ").bold = True
    p.add_run("국내 검색 이용자 특성상 초기 브랜드 및 제품 검색 탐색 단계에서 활용되며, 이번 달 총 6,043회의 유입(클릭)을 기록하여 1차 유입 창구 역할을 합니다.\n")
    p.add_run("• ").bold = True
    p.add_run("구글 광고: ").bold = True
    p.add_run("특정 타깃 및 리마케팅/재방문 중심의 광고 집행으로 결제 전환 유저 비중이 높게 형성되어 고효율 지표로 나타납니다.")

    add_custom_heading("② 다채널 기여 및 교차 유입 데이터", 2)
    p = doc.add_paragraph()
    p.paragraph_format.left_indent = Inches(0.2)
    p.add_run("• 구글 광고 유입 후 네이버를 거쳐 최종 결제한 ").font.name = '맑은 고딕'
    p.add_run("Google → Naver 교차 유입 매출은 3,468,814원(3.06%)").bold = True
    p.add_run("으로 집계됩니다.\n").font.name = '맑은 고딕'
    p.add_run("• 이는 네이버 광고가 초기 유입 및 노출을 형성하고, 구글 광고가 전환을 마무리하는 보완적 기여 구조로 작동하고 있음을 보여줍니다.")

    add_custom_heading("③ 예산 소화 및 모수 규모", 2)
    p = doc.add_paragraph()
    p.paragraph_format.left_indent = Inches(0.2)
    p.add_run("• 구글 광고는 현재 118만 원 수준의 소액 예산으로 고효율 타깃에 집중되어 ROAS가 높게 유지되는 구조입니다.\n")
    p.add_run("• 네이버 광고는 상대적으로 유입 모수 규모가 크고 378만 원의 예산을 안정적으로 소화하며 유입 볼륨을 유지하고 있습니다.")

    # 4. 오가닉(자연 유입) 분석
    add_custom_heading("4. 오가닉(자연 유입) 분석", 1)

    add_custom_heading("① 자사몰 유입 비중 및 브랜드 직접 유입", 2)
    p = doc.add_paragraph()
    p.paragraph_format.left_indent = Inches(0.2)
    p.add_run("• 자사몰 전체 매출 1억 1,332만 원 중 ").font.name = '맑은 고딕'
    p.add_run("오가닉(자연 유입/직접 접속/자연 검색) 매출은 8,147만 원으로 전체의 71.89%").bold = True
    p.add_run("를 차지합니다.\n").font.name = '맑은 고딕'
    p.add_run("• 광고 클릭 외에 즐겨찾기, 주소 직접 입력, 브랜드 검색을 통한 재방문 구매 비중이 정착되어 있음을 보여줍니다.").font.name = '맑은 고딕'

    add_custom_heading("② 유료 광고와 오가닉 간 연관성", 2)
    p = doc.add_paragraph()
    p.paragraph_format.left_indent = Inches(0.2)
    p.add_run("• 지속적인 유료 광고 노출이 브랜드 인지도를 형성하고, 이후 오가닉 재방문 결제로 연결되는 흐름이 나타납니다.\n").font.name = '맑은 고딕'
    p.add_run("• 따라서 유료 광고는 직접 전환 발생 외에도 장기적인 오가닉 유입 및 매출을 유지하는 기반으로 작용합니다.").font.name = '맑은 고딕'

    # 5. 플랫폼 간 지표 집계 차이 분석
    add_custom_heading("5. 네이버 광고주센터 vs 카페24 대시보드 지표 수치 차이 분석", 1)

    add_custom_heading("① 전환 및 매출액 수치 격차 원인 (4,954만 원 vs 1,458만 원)", 2)
    p = doc.add_paragraph()
    p.paragraph_format.left_indent = Inches(0.2)
    p.add_run("• ").bold = True
    p.add_run("측정 기준 차이: ").bold = True
    p.add_run("네이버 광고주센터는 스크립트 기반 간접 기여 및 간편결제 포함 추정 매출인 반면, 카페24 대시보드는 자사몰 실제 결제 완료(Paid) 기반의 정산 매출입니다.\n")
    p.add_run("• ").bold = True
    p.add_run("추적 태그 설정 요인: ").bold = True
    p.add_run("네이버 추적 태그가 구매완료 외에 '장바구니 담기'나 'NPay 버튼 클릭' 등 행동 이벤트에도 설치되어 있을 경우 매출이 중복 계산될 수 있습니다.\n")
    p.add_run("• ").bold = True
    p.add_run("기여 기간 적용: ").bold = True
    p.add_run("네이버는 광고 클릭 후 14일 이내 재방문 결제 건을 모두 자사 광고 성과로 귀속시키는 기준 차이가 존재합니다.")

    add_custom_heading("② 네이버 광고비 집계 차이 원인 (3,940,637원 vs 3,784,698원)", 2)
    p = doc.add_paragraph()
    p.paragraph_format.left_indent = Inches(0.2)
    p.add_run("• ").bold = True
    p.add_run("집계 대상 캠페인 범위: ").bold = True
    p.add_run("광고주센터 캡처(3,940,637원)는 중지된 파워컨텐츠 등 전체 13개 캠페인 합산액이며, API 수집액(3,784,698원)은 주요 운영 캠페인 기준 정산액입니다 (차액 155,939원 / 3.9%).\n")
    p.add_run("• ").bold = True
    p.add_run("부가세 및 비즈머니 정산: ").bold = True
    p.add_run("비즈머니 결제 시 VAT 10% 포함 여부 및 프로모션 쿠폰 비즈머니 차감에 따른 표기 기준 차이가 적용됩니다.\n")
    p.add_run("• ").bold = True
    p.add_run("무효 클릭 환불 시점: ").bold = True
    p.add_run("매일 새벽 0시 API 수집 시점과 부정 클릭 환불액 실시간 정산 반영 시점 차이에 따른 미세 차이가 발생합니다.")

    # 6. 요약 및 운영 방향
    add_custom_heading("6. 요약 및 미디어 믹스 운영 방향", 1)
    
    p = doc.add_paragraph()
    p.add_run("1. ").bold = True
    p.add_run("지표 해석 관점: ").bold = True
    p.add_run("구글 광고의 높은 ROAS와 네이버 광고의 유입 볼륨은 각 매체의 유입 퍼널 및 예산 규모 차이에서 기인합니다.\n")
    
    p.add_run("2. ").bold = True
    p.add_run("실 정산 기준 의사결정: ").bold = True
    p.add_run("성과 판단 및 정산 보고 시에는 광고 플랫폼 추정 수치가 아닌 카페24 기반 실결제 데이터(1,458만 원)를 기본 기준으로 삼습니다.\n")

    p.add_run("3. ").bold = True
    p.add_run("미디어 믹스 유지: ").bold = True
    p.add_run("네이버 광고를 통한 유입 모수 확보와 구글 광고의 정밀 전환 역할을 유지하여, 현재의 자사몰 오가닉 및 유료 광고 성과 균형을 도모합니다.")

    # 파일 저장
    doc_path = r"d:\Antigravity\ads_statistics\analysis\Media_Contribution_Analysis_Report_v2.docx"
    doc.save(doc_path)
    print(f"Report successfully saved to {doc_path}")

if __name__ == "__main__":
    create_report()

