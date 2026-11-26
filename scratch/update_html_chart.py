import base64

with open(r'd:\Antigravity\ads_statistics\issues\bid_comparison_chart.png', 'rb') as f:
    b64 = base64.b64encode(f.read()).decode('utf-8')

with open(r'd:\Antigravity\ads_statistics\issues\20261015_파워링크_입찰과열이슈_및_대응방안_보고서.html', 'r', encoding='utf-8') as f:
    content = f.read()

# canvas 와 chart.js 태그를 이미지 태그로 깔끔하게 교체
start_marker = '<div class="chart-box">'
end_marker = '<!-- 키워드별 세부 등락폭 데이터 테이블 -->'

s_idx = content.find(start_marker)
e_idx = content.find(end_marker)

if s_idx != -1 and e_idx != -1:
    new_box = f'''<div class="chart-box">
            <div style="width: 100%; text-align: center; margin-bottom: 14px;">
                <img src="data:image/png;base64,{b64}" alt="키워드별 입찰가 등락 현황 대조 차트" style="width: 100%; max-width: 820px; height: auto; display: block; margin: 0 auto; border-radius: 6px;">
            </div>
            <div class="chart-desc-box">
                • <b>대표 키워드 시장가 과열:</b> '퍼시스' 시장 1위가가 어제 2,590원에서 <b>+1,480원(+57.1%) 급등</b>하며 4,070원을 형성했습니다.<br>
                • <b>주요 가구 품목 동반 상승:</b> '퍼시스책상' 또한 <b>+1,410원(+68.8%) 상승</b>한 3,460원으로 최상단 경쟁이 가열되었습니다.
            </div>
        </div>

        '''
    content = content[:s_idx] + new_box + content[e_idx:]

# 스크립트 태그 정리
js_start = content.find('<script src="https://cdn.jsdelivr.net/npm/chart.js"></script>')
if js_start != -1:
    js_end = content.rfind('</script>')
    if js_end != -1:
        content = content[:js_start] + content[js_end + 9:]

with open(r'd:\Antigravity\ads_statistics\issues\20261015_파워링크_입찰과열이슈_및_대응방안_보고서.html', 'w', encoding='utf-8') as f:
    f.write(content)

with open(r'd:\Antigravity\ads_statistics\issues\20261015_파워링크_입찰과열이슈_및_대응방안_보고서.htm', 'w', encoding='utf-8') as f:
    f.write(content)

print('SUCCESS_HTML_UPDATED')
