1단계: PDF에서 핵심 정보 파싱
PDF에 정형화된 패턴이 있어서 정규식으로 추출 가능:
pythonimport re

def parse_rejection_pdf(pdf_text):
    parsed = {}
    
    # 출원번호
    parsed['application_number'] = re.search(
        r'출\s*원\s*번\s*호\s+(\d{2}-\d{4}-\d{7})', pdf_text
    ).group(1)
    
    # 발명명
    parsed['title'] = re.search(
        r'발\s*명\s*의\s*명\s*칭\s+(.+?)(?=수신)', pdf_text
    ).group(1).strip()
    
    # 거절 법조항 (여러 개일 수 있음)
    legal_basis = re.findall(
        r'특허법\s*제(\d+)조(?:제(\d+)항)?', pdf_text
    )
    parsed['legal_basis'] = list(set([f"제{a}조" + (f"제{b}항" if b else "") 
                                       for a, b in legal_basis]))
    
    # 거절 사유 카테고리 매핑
    if '제29조' in str(parsed['legal_basis']):
        if '제2항' in str(parsed['legal_basis']):
            parsed['rejection_type'] = '진보성 부정'
        elif '제1항' in str(parsed['legal_basis']):
            parsed['rejection_type'] = '신규성 부정'
    elif '제42조' in str(parsed['legal_basis']):
        parsed['rejection_type'] = '기재 불비'
    
    # 거절된 청구항 번호
    parsed['rejected_claims'] = re.search(
        r'심사 대상 청구항\s*:\s*(.+?)항', pdf_text
    ).group(1)
    
    # 인용발명
    parsed['cited_inventions'] = re.findall(
        r'인용발명\s*\d+\s*:\s*(.+?)(?=\n|인용발명|\d+\.)', pdf_text
    )
    
    # 거절 이유 본문 (가장 중요!)
    parsed['rejection_body'] = extract_section(
        pdf_text, '[거절결정의 이유]', '4. 결론'
    )
    
    return parsed
2단계: 이 PDF에서 파싱되는 결과
python{
    'application_number': '10-2019-0074461',
    'title': '표시 장치 및 표시 장치의 제조 방법',
    'legal_basis': ['제29조제2항', '제62조'],
    'rejection_type': '진보성 부정',
    'rejected_claims': '1, 2, 3, 4, 5, 7, 8, 9, 10, 11, 12, 13, 17, 18, 19, 20',
    'cited_inventions': [
        '공개특허공보 제10-2017-0130003호(2017.11.28.)',
        '일본 공개특허공보 특개2015-170655호(2015.09.28.)',
        '일본 공개특허공보 특개2007-149888호(2007.06.14.)'
    ],
    'rejection_body': '... 3. 보정 및 의견서 검토 ... (긴 본문)'
}