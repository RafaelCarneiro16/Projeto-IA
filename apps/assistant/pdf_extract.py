"""Executed as an isolated process; never imports Django or executes PDF actions."""
import hashlib
import json
import re
import sys
from pathlib import Path

from pypdf import PdfReader, overwrite_configuration


def readable_text(text):
    value = text.strip()
    corrupt = sum(char == '\ufffd' or (ord(char) < 32 and char not in '\n\r\t') for char in value)
    return len(value) >= 40 and '\ufffd' not in value and corrupt / max(1, len(value)) < .02


def extract(path, max_pages, progress_path=None, enable_ocr=True):
    overwrite_configuration(maximum_declared_stream_length=16000000, zlib_maximum_output_length=16000000,
        lzw_maximum_output_length=16000000, run_length_maximum_output_length=16000000,
        array_based_stream_maximum_output_length=16000000, stream_decoding_work_maximum_length=32000000,
        page_tree_maximum_entries=max_pages*4, jbig2dec_binary=None)
    reader = PdfReader(path, strict=False)
    if reader.is_encrypted:
        raise ValueError('encrypted')
    if len(reader.pages) > max_pages:
        raise ValueError('pages')
    chunks, headings, ocr_pages, seen = [], [], [], set()
    page_texts={}
    total_characters = 0
    duplicate_count = 0
    for page_number, page in enumerate(reader.pages, 1):
        # Refuse giant inflated streams before text extraction.
        contents = page.get_contents()
        if contents and len(contents.get_data()) > 16 * 1024 * 1024:
            raise ValueError('stream')
        text = page.extract_text() or ''
        page_texts[page_number]=text
        if progress_path:
            Path(progress_path).write_text(json.dumps({'progress':int(page_number/max(1,len(reader.pages))*45),'phase':'extracting'}))
        total_characters += len(text)
        if total_characters > 1500000:
            raise ValueError('text')
        if not readable_text(text):
            ocr_pages.append(page_number)
    ocr_method='disabled'
    recovered=[]
    if ocr_pages and enable_ocr:
        if progress_path:
            Path(progress_path).write_text(json.dumps({'progress':50,'phase':'ocr'}))
        try:
            if __package__:
                from .ocr import recognize_pages
            else:
                from ocr import recognize_pages
            recognized,ocr_method=recognize_pages(path,ocr_pages)
            for number,text in recognized.items():
                if readable_text(text):
                    page_texts[number]=text; recovered.append(number)
        except Exception:
            ocr_method='failed'
    ocr_pages=[p for p in ocr_pages if p not in recovered]
    visual_review=[number for number,text in page_texts.items() if re.search(r'\b(figura|grafico|gráfico|diagrama|tabela|figure|chart)\b',text,re.I) or len(re.findall(r'[∫∑√∂≤≥]',text))>=3]
    total_characters=0
    for page_number,text in page_texts.items():
        if page_number in ocr_pages:
            continue
        total_characters+=len(text)
        if total_characters>1500000:
            raise ValueError('text')
        lines = [line.strip() for line in text.splitlines() if 8 <= len(line.strip()) <= 120]
        for line in lines[:2]:
            if line not in headings and len(headings) < 50:
                headings.append(line)
        for offset in range(0, len(text), 1200):
            part = text[offset:offset+1400].strip()
            if not part:
                continue
            fingerprint = hashlib.sha256(re.sub(r'\s+', ' ', part).lower().encode()).hexdigest()
            if fingerprint in seen:
                duplicate_count += 1
                continue
            seen.add(fingerprint)
            chunks.append({'page': page_number, 'text': part, 'fingerprint': fingerprint})
    words = re.findall(r'\w+', ' '.join(c['text'] for c in chunks))
    exercise_signals = sum(1 for word in words if word.lower() in ('exercício', 'exercícios', 'questão', 'questões', 'demonstre', 'calcule'))
    return {'pages': len(reader.pages), 'chunks': chunks, 'analysis': {'headings': headings, 'ocr_pages': ocr_pages,
        'characters': total_characters, 'words': len(words), 'exercise_signals': exercise_signals,
        'density_words_per_page': round(len(words)/max(1,len(reader.pages))), 'duplicate_chunks': duplicate_count,
        'ocr_recovered_pages':recovered,'ocr_method':ocr_method,
        'visual_review_pages':visual_review,
        'complexity': 'experimental: requer revisão do usuário; não infere compreensão por páginas'}}


if __name__ == '__main__':
    try:
        from process_limits import constrain
        limited=constrain()
        result=extract(sys.argv[1],int(sys.argv[2]),sys.argv[3] if len(sys.argv)>3 else None,sys.argv[4]!='0' if len(sys.argv)>4 else True)
        result['analysis']['memory_limit_active']=limited
        print(json.dumps(result, ensure_ascii=True))
    except Exception:
        print(json.dumps({'error': 'PDF não interpretável, criptografado ou acima dos limites de processamento.'}))
        sys.exit(1)
