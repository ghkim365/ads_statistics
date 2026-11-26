import base64

with open(r'd:\Antigravity\ads_statistics\issues\bid_comparison_chart.png', 'rb') as f:
    b64 = base64.b64encode(f.read()).decode('utf-8')

html_content = f'''<!DOCTYPE html>
<html lang="ko">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>[보고] 네이버 검색광고 주요 키워드 입찰가 변동 현황 및 조정 방안</title>
    <style>
        @import url('https://fonts.googleapis.com/css2?family=Pretendard:wght@400;500;600;700;800&display=swap');

        :root {{
            --primary: #1F4E79;
            --primary-light: #2E75B6;
            --bg-page: #eaedf2;
            --bg-card: #ffffff;
            --text-main: #111827;
            --text-sub: #374151;
            --border: #ced4da;
        }}

        * {{
            box-sizing: border-box;
            margin: 0;
            padding: 0;
            word-break: keep-all;
            overflow-wrap: break-word;
        }}

        body {{
            font-family: 'Pretendard', -apple-system, BlinkMacSystemFont, 'Malgun Gothic', system-ui, Roboto, sans-serif;
            background-color: var(--bg-page);
            color: var(--text-main);
            line-height: 1.75;
            padding: 40px 20px;
            font-size: 18px;
            word-break: keep-all;
        }}

        .container {{
            max-width: 1040px;
            margin: 0 auto;
            background: var(--bg-card);
            border: 2px solid #90a4ae;
            border-radius: 14px;
            box-shadow: 0 8px 30px rgba(0, 0, 0, 0.08);
            overflow: hidden;
        }}

        .header {{
            background: linear-gradient(135deg, #0d1b2a 0%, #1b263b 100%);
            color: #ffffff;
            padding: 36px 44px 26px 44px;
            border-bottom: 4px solid #00f4fe;
            word-break: keep-all;
        }}

        .header .badge {{
            display: inline-block;
            background: rgba(0, 244, 254, 0.18);
            color: #00f4fe;
            border: 1.5px solid #00f4fe;
            padding: 4px 12px;
            border-radius: 30px;
            font-size: 13.5px;
            font-weight: 800;
            letter-spacing: 0.05em;
            margin-bottom: 12px;
        }}

        .header h1 {{
            font-size: 25px;
            font-weight: 800;
            line-height: 1.4;
            margin-bottom: 12px;
            color: #ffffff;
            letter-spacing: -0.02em;
            word-break: keep-all;
        }}

        .meta-info {{
            display: flex;
            flex-wrap: wrap;
            gap: 20px;
            font-size: 14.5px;
            color: #cfd8dc;
            border-top: 1px solid rgba(255, 255, 255, 0.15);
            padding-top: 12px;
        }}

        .meta-info span b {{
            color: #ffffff;
            font-weight: 700;
            margin-left: 6px;
        }}

        .content {{
            padding: 40px 44px;
        }}

        h2 {{
            font-size: 21.5px;
            font-weight: 800;
            color: var(--primary);
            margin-top: 36px;
            margin-bottom: 14px;
            padding-left: 12px;
            border-left: 5px solid var(--primary-light);
            display: flex;
            align-items: center;
            letter-spacing: -0.02em;
            word-break: keep-all;
        }}

        h2:first-of-type {{
            margin-top: 0;
        }}

        p {{
            font-size: 17px;
            color: var(--text-sub);
            margin-bottom: 14px;
            line-height: 1.7;
            word-break: keep-all;
        }}

        .chart-box {{
            background: #ffffff;
            border: 2px solid #ced4da;
            border-radius: 12px;
            padding: 20px 22px;
            margin: 16px 0 22px 0;
            box-shadow: 0 4px 12px rgba(0, 0, 0, 0.03);
            page-break-inside: avoid;
            break-inside: avoid;
        }}

        .chart-desc-box {{
            padding: 12px 16px;
            background: #f8fafc;
            border-radius: 8px;
            font-size: 15px;
            color: #4b5563;
            border: 1px solid #e2e8f0;
            line-height: 1.6;
            word-break: keep-all;
        }}

        table {{
            width: 100%;
            border-collapse: collapse;
            margin: 16px 0 24px 0;
            font-size: 15.5px;
            background: #ffffff;
            border: 2px solid #b0bec5;
            border-radius: 8px;
            overflow: hidden;
            page-break-inside: avoid;
            break-inside: avoid;
        }}

        th {{
            background-color: #e9ecef;
            color: #111827;
            font-size: 16px;
            font-weight: 800;
            text-align: center;
            padding: 11px 12px;
            border: 1px solid #ced4da;
            white-space: nowrap;
            word-break: keep-all;
        }}

        td {{
            padding: 11px 12px;
            border: 1px solid #ced4da;
            color: var(--text-main);
            text-align: center;
            line-height: 1.5;
            word-break: keep-all;
        }}

        td.text-left {{
            text-align: left;
            word-break: keep-all;
        }}

        td.nowrap {{
            white-space: nowrap;
        }}

        tr:nth-child(even) td {{
            background-color: #f8fafc;
        }}

        .text-bold {{
            font-weight: 800;
            color: #111827;
        }}

        .cause-grid {{
            display: grid;
            grid-template-columns: repeat(2, 1fr);
            gap: 16px;
            margin: 16px 0 22px 0;
            page-break-inside: avoid;
            break-inside: avoid;
        }}

        .cause-card {{
            background: #f8fafc;
            border: 2px solid #ced4da;
            border-radius: 10px;
            padding: 18px 20px;
            border-top: 5px solid var(--primary-light);
            word-break: keep-all;
        }}

        .cause-card h4 {{
            font-size: 17.5px;
            font-weight: 800;
            color: var(--primary);
            margin-bottom: 8px;
            word-break: keep-all;
        }}

        .cause-card p {{
            font-size: 15px;
            color: var(--text-sub);
            line-height: 1.6;
            margin: 0;
            word-break: keep-all;
        }}

        ul {{
            padding-left: 22px;
            margin-bottom: 18px;
            page-break-inside: avoid;
            break-inside: avoid;
            word-break: keep-all;
        }}

        li {{
            font-size: 16.5px;
            color: var(--text-sub);
            margin-bottom: 8px;
            line-height: 1.65;
            word-break: keep-all;
        }}

        li b {{
            color: var(--text-main);
            font-weight: 700;
        }}

        .footer {{
            background: #f1f3f5;
            border-top: 1px solid #ced4da;
            padding: 18px 44px;
            font-size: 14px;
            color: #6c757d;
            font-weight: 600;
            display: flex;
            justify-content: space-between;
            align-items: center;
        }}

        @media print {{
            body {{
                background: #ffffff !important;
                padding: 0 !important;
                font-size: 13px !important;
                color: #000000 !important;
                word-break: keep-all !important;
            }}
            .container {{
                max-width: 100% !important;
                border: none !important;
                box-shadow: none !important;
                border-radius: 0 !important;
            }}
            .header {{
                padding: 18px 24px !important;
                -webkit-print-color-adjust: exact;
                print-color-adjust: exact;
            }}
            .header h1 {{
                font-size: 19px !important;
                margin-bottom: 6px !important;
            }}
            .meta-info {{
                font-size: 12px !important;
                padding-top: 6px !important;
            }}
            .content {{
                padding: 18px 24px !important;
            }}
            h2 {{
                font-size: 15.5px !important;
                margin-top: 18px !important;
                margin-bottom: 6px !important;
                page-break-after: avoid;
                break-after: avoid;
            }}
            p {{
                font-size: 13px !important;
                line-height: 1.5 !important;
                margin-bottom: 6px !important;
            }}
            .chart-box {{
                padding: 12px !important;
                margin: 8px 0 12px 0 !important;
                border: 1px solid #ced4da !important;
                page-break-inside: avoid !important;
                break-inside: avoid !important;
            }}
            .chart-desc-box {{
                padding: 8px 10px !important;
                font-size: 12px !important;
                line-height: 1.45 !important;
            }}
            table {{
                font-size: 12px !important;
                margin: 10px 0 14px 0 !important;
                page-break-inside: avoid !important;
                break-inside: avoid !important;
            }}
            th, td {{
                padding: 6px 8px !important;
                word-break: keep-all !important;
            }}
            .cause-grid {{
                gap: 8px !important;
                margin: 8px 0 12px 0 !important;
                page-break-inside: avoid !important;
                break-inside: avoid !important;
            }}
            .cause-card {{
                padding: 10px 12px !important;
            }}
            .cause-card h4 {{
                font-size: 13.5px !important;
                margin-bottom: 4px !important;
            }}
            .cause-card p {{
                font-size: 11.5px !important;
                line-height: 1.45 !important;
            }}
            ul {{
                margin-bottom: 8px !important;
                page-break-inside: avoid !important;
                break-inside: avoid !important;
            }}
            li {{
                font-size: 12.5px !important;
                line-height: 1.45 !important;
                margin-bottom: 4px !important;
            }}
            .footer {{
                padding: 10px 24px !important;
                font-size: 11px !important;
            }}
        }}
    </style>
</head>
<body>

<div class="container">
    <div class="header">
        <div class="badge">MANAGEMENT BRIEFING / 경영 보고</div>
        <h1>네이버 검색광고 주요 키워드 입찰가 변동 현황 및 조정 방안</h1>
        <div class="meta-info">
            <span>보고일시: <b>2026년 10월 15일 (목) 13:30</b></span>
            <span>수신: <b>대표이사 귀하</b></span>
            <span>보고부서: <b>온라인 마케팅 운영팀</b></span>
            <span>문서등급: <b>대외비 (경영 보고용)</b></span>
        </div>
    </div>

    <div class="content">

        <!-- 1. 시장 상황 개요 -->
        <h2>1. 개요 및 시장 현황</h2>
        <p>
            10월 15일(목) 오전, 상위 대리점 간 상위 노출 경쟁으로 네이버 파워링크 대표 키워드의 시장 형성가가 단기간에 급등하는 현상이 확인되었습니다.<br>
            이에 어제 기준가와 오늘 시장가의 등락폭을 대조 분석하고, 시장 과열에 대응한 키워드별 조정 방안을 보고드립니다.
        </p>

        <!-- 2. 주요 키워드 어제 vs 오늘 입찰가 등락폭 비교 차트 -->
        <h2>2. 주요 키워드 어제 vs 오늘 입찰가 등락폭 비교</h2>
        <p>어제 실적 단가 대비 오늘 오전 형성된 시장 단가의 급등폭을 대조한 도식화 데이터입니다.</p>

        <div class="chart-box">
            <div style="width: 100%; text-align: center; margin-bottom: 12px;">
                <img src="data:image/png;base64,{b64}" alt="키워드별 입찰가 등락 현황 대조 차트" style="width: 100%; max-width: 820px; height: auto; display: block; margin: 0 auto; border-radius: 6px;">
            </div>
            <div class="chart-desc-box">
                • <b>대표 키워드 시장가 과열:</b> '퍼시스' 시장 1위가가 어제 2,590원에서 <b>+1,480원(+57.1%) 급등</b>하며 4,070원을 형성했습니다.<br>
                • <b>주요 가구 품목 동반 상승:</b> '퍼시스책상' 또한 <b>+1,410원(+68.8%) 상승</b>한 3,460원으로 최상단 경쟁이 가열되었습니다.
            </div>
        </div>

        <!-- 키워드별 세부 등락폭 데이터 테이블 -->
        <table>
            <thead>
                <tr>
                    <th style="width: 18%;">키워드</th>
                    <th style="width: 17%;">어제 기준가<br><span style="font-size:13px; font-weight:normal; color:#6b7280;">(10/14)</span></th>
                    <th style="width: 17%;">오늘 시장가<br><span style="font-size:13px; font-weight:normal; color:#6b7280;">(10/15)</span></th>
                    <th style="width: 20%;">시장 등락폭 (변동률)</th>
                    <th style="width: 28%;">조정 방안</th>
                </tr>
            </thead>
            <tbody>
                <tr>
                    <td class="nowrap"><b>퍼시스</b></td>
                    <td class="nowrap">2,590원</td>
                    <td class="text-bold nowrap">4,070원</td>
                    <td class="text-bold nowrap">+1,480원 (+57.1%)</td>
                    <td class="text-left">최상단 출혈 경쟁 회피, 상위 노출 유지</td>
                </tr>
                <tr>
                    <td class="nowrap"><b>퍼시스책상</b></td>
                    <td class="nowrap">2,050원</td>
                    <td class="text-bold nowrap">3,460원</td>
                    <td class="text-bold nowrap">+1,410원 (+68.8%)</td>
                    <td class="text-left">핵심 가구 상위 점유, 단가 안정 구간 관리</td>
                </tr>
                <tr>
                    <td class="nowrap"><b>FURSYS</b></td>
                    <td class="nowrap">1,570원</td>
                    <td class="text-bold nowrap">2,310원</td>
                    <td class="text-bold nowrap">+740원 (+47.1%)</td>
                    <td class="text-left">2위권 상위 노출 유지</td>
                </tr>
                <tr>
                    <td class="nowrap"><b>퍼시스의자</b></td>
                    <td class="nowrap">1,590원</td>
                    <td class="text-bold nowrap">1,930원</td>
                    <td class="text-bold nowrap">+340원 (+21.4%)</td>
                    <td class="text-left">단가 안정 구간 활용, 최상단 노출 유지</td>
                </tr>
                <tr>
                    <td class="nowrap"><b>퍼시스회의테이블</b></td>
                    <td class="nowrap">1,060원</td>
                    <td class="nowrap">1,000원</td>
                    <td class="nowrap">-60원 (-5.7%)</td>
                    <td class="text-left">하향 안정세 지속, 저단가 상위 확보</td>
                </tr>
                <tr>
                    <td class="nowrap"><b>캐비닛 / 책장</b></td>
                    <td class="nowrap">1,400~1,500원</td>
                    <td class="nowrap">1,330~1,370원</td>
                    <td class="nowrap">-70~-130원 (안정)</td>
                    <td class="text-left">고효율 품목 상위 노출 유지</td>
                </tr>
            </tbody>
        </table>

        <!-- 3. 입찰가 급등의 주요 원인 분석 -->
        <h2>3. 입찰가 급등의 주요 원인 분석</h2>
        <div class="cause-grid">
            <div class="cause-card">
                <h4>1) 상위 대리점 자동입찰 봇 경쟁 (실시간 추적 분석)</h4>
                <p>
                    최상단 1~3위를 점유하며 4,000원대 치킨게임을 주도하고 있는 대리점 3개사의 실시간 사업자 식별 정보입니다.<br>
                    • <b>1위 퍼시스몰:</b> (주)퍼시스씨앤비 (대표: 고재혁 / 201-86-27979 / 경기 성남시 수정구 복정로 77)<br>
                    • <b>2위 퍼시스 프로젝트:</b> 퍼시스 프로젝트오피스 (서울 송파구 오금로 310, 가락빌딩 9층 / 02-6956-0806)<br>
                    • <b>3위 퍼시스 오피스하이브:</b> 오피스컨설턴트 (대표: 박태환 / 562-65-00754 / 서울 송파구 오금로 310, 가락빌딩 9층)<br>
                    <span style="display:inline-block; margin-top:6px; color:#4b5563;">※ 특히 2위와 3위는 동일 건물(송파구 가락빌딩 9층) 소재 대리점으로, 봇 프로그램을 연동하여 10원 단위로 상호 맞대응하며 단가를 견인하고 있는 것으로 추정됩니다.</span>
                </p>
            </div>
            <div class="cause-card">
                <h4>2) 4분기 B2B 오피스 가구 성수기 진입</h4>
                <p>
                    10월 중순부터 시작되는 연말 기업 오피스 이전, 인테리어 견적, 잔여 예산 집행 시즌에 진입함에 따라 업계 전반의 공격적 광고비 투입량이 증가한 계절적 요인이 복합 작용했습니다.
                </p>
            </div>
        </div>

        <!-- 4. 4분기 광고 예산 배분 조정 방향 -->
        <h2>4. 4분기 광고 예산 배분 조정 방향</h2>
        <p>단가 등락이 심한 단일 브랜드 키워드의 출혈 경쟁을 피하고, 실제 견적 문의 및 전환율이 높은 품목 키워드로 예산을 균형 있게 안배합니다.</p>

        <ul>
            <li><b>고마진 세부 품목 예산 비중 확대:</b> 모션데스크 모델명, 중역가구, 회의용 테이블 등 실제 기업 발주로 연결되는 품목형 롱테일 키워드 집중</li>
            <li><b>시간대별 가중치 차등 적용:</b> B2B 기업 바이어 검색이 집중되는 평일 업무시간(09:00~17:00)에 입찰을 집중하고, 야간 및 주말은 비중을 축소하여 불필요한 누수 방지</li>
            <li><b>소재 및 품질 관리:</b> 광고 문구 및 확장소재 최적화를 지속하여 클릭률 개선을 통한 단가 안정화 도모</li>
        </ul>

    </div>

    <div class="footer">
        <div>퍼시스 온라인 마케팅 운영팀</div>
        <div>경영 보고용 문서 (D:\\Antigravity\\ads_statistics\\issues)</div>
    </div>
</div>

</body>
</html>'''

with open(r'd:\Antigravity\ads_statistics\issues\20261015_파워링크_입찰과열이슈_및_대응방안_보고서.html', 'w', encoding='utf-8') as f:
    f.write(html_content)

print('SUCCESS_WORD_BREAK_APPLIED')
