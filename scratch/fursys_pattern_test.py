# -*- coding: utf-8 -*-
import requests
from bs4 import BeautifulSoup
import re

headers = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'}
test_codes = ['CH6400A', 'CHNA4311WA', 'CAC065', 'XXXXXXNOTEXIST999']

for code in test_codes:
    try:
        resp = requests.get(
            'https://fursys-store.com/product/search.html',
            params={'keyword': code},
            headers=headers,
            timeout=10
        )
        soup = BeautifulSoup(resp.text, 'lxml')
        text = soup.get_text(separator=' ', strip=True)

        no_result = '검색 결과가 없습니다' in text
        m1 = re.search(r'총\s*(\d+)\s*가지\s*상품이\s*검색되었습니다', text)
        m2 = re.search(r'총\s*(\d+)\s*개\s*의\s*상품이\s*검색되었습니다', text)
        items = soup.select('ul.prdList li')

        print(f'[{code}] no_result={no_result} m1={m1} m2={m2} li_items={len(items)}')
        # 검색수 관련 주요 텍스트만 찾기
        for pat in [r'총.{1,20}검색', r'\d+\s*가지', r'\d+\s*개.{1,10}상품']:
            found = re.findall(pat, text)
            if found:
                print(f'  패턴({pat}): {found[:3]}')
    except Exception as e:
        print(f'[{code}] 오류: {e}')
    print()
