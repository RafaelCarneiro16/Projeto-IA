"""Offline provenance checks; textual matches never approve scientific claims."""
import hashlib
import json
import re
import unicodedata
from pathlib import Path, PurePosixPath
from zipfile import ZipFile


BASE_DIRECTORY = Path(__file__).with_name('scientific_base')


def normalize_source(text):
    """Normalize PDF ligatures, wrapped words and whitespace, without paraphrasing."""
    text = unicodedata.normalize('NFKC', text)
    text = re.sub(r'(?<=\w)[\-‐]\s*\n\s*(?=\w)', '', text)
    return re.sub(r'\s+', ' ', text).strip()


def audit_scientific_base(base_directory=BASE_DIRECTORY, archive=None):
    """Check metadata and, optionally, quoted passages against the supplied ZIP.

    Does not write files, call a provider, access the database or change approval.
    PDF pages are one-based, independent of journal/repository pagination.
    """
    errors, articles, seen = [], [], set()
    archive_hash = None
    bundle = None
    try:
        if archive is not None:
            archive_hash = hashlib.sha256(Path(archive).read_bytes()).hexdigest()
            bundle = ZipFile(archive)
        for path in sorted(Path(base_directory).glob('ART-*/evidencias.json')):
            article = json.loads(path.read_text(encoding='utf-8'))
            identity = article['id']
            source = article.get('fonte_documental', {})
            if not source:
                errors.append(f'{identity}: falta fonte_documental')
                continue
            entry = source.get('entrada_zip', '')
            member = PurePosixPath(entry)
            if not entry or member.is_absolute() or '..' in member.parts or '\\' in entry:
                errors.append(f'{identity}: entrada ZIP inválida')
            if not re.fullmatch(r'[0-9a-f]{64}', source.get('sha256_pdf', '')):
                errors.append(f'{identity}: hash do PDF inválido')
            page_count = source.get('total_paginas_pdf')
            if type(page_count) is not int or page_count < 1:
                errors.append(f'{identity}: total de páginas inválido')
                page_count = 0
            pages = None
            if bundle:
                if source.get('sha256_zip') != archive_hash:
                    errors.append(f'{identity}: arquivo ZIP diverge do registrado')
                try:
                    raw = bundle.read(entry)
                except KeyError:
                    errors.append(f'{identity}: PDF ausente no ZIP')
                else:
                    if hashlib.sha256(raw).hexdigest() != source.get('sha256_pdf'):
                        errors.append(f'{identity}: conteúdo do PDF diverge do registrado')
                    from io import BytesIO
                    from pypdf import PdfReader
                    reader = PdfReader(BytesIO(raw))
                    if len(reader.pages) != page_count:
                        errors.append(f'{identity}: quantidade de páginas diverge do PDF')
                    pages = [None] * len(reader.pages)
                    # Extract only cited pages; keep large reference sections out of memory.
                    for evidence in article['evidencias']:
                        for number in evidence.get('rastreabilidade', {}).get('paginas_pdf', []):
                            if type(number) is int and 1 <= number <= len(pages) and pages[number-1] is None:
                                pages[number-1] = normalize_source(reader.pages[number-1].extract_text() or '')
            tracked = pending = 0
            for evidence in article['evidencias']:
                eid = evidence['id_evidencia']
                if eid in seen or not re.fullmatch(re.escape(identity) + r'-E[1-9][0-9]*', eid):
                    errors.append(f'{eid}: identificador inválido ou duplicado')
                seen.add(eid)
                if evidence.get('status_validacao') == 'pendente':
                    pending += 1
                if not evidence.get('descricao', '').strip() or not evidence.get('limitacoes', '').strip():
                    errors.append(f'{eid}: descrição ou limitações ausentes')
                trace = evidence.get('rastreabilidade')
                if not trace:
                    errors.append(f'{eid}: falta rastreabilidade')
                    continue
                numbers = trace.get('paginas_pdf', [])
                valid_pages = bool(numbers) and all(type(n) is int and 1 <= n <= page_count for n in numbers)
                if not valid_pages or len(set(numbers)) != len(numbers):
                    errors.append(f'{eid}: páginas PDF inválidas')
                quote = trace.get('trecho_fonte', '')
                if not isinstance(quote, str) or len(quote.strip()) < 30:
                    errors.append(f'{eid}: trecho insuficiente')
                elif trace.get('sha256_trecho') != hashlib.sha256(quote.encode('utf-8')).hexdigest():
                    errors.append(f'{eid}: hash do trecho inválido')
                elif pages is not None and valid_pages:
                    text = ' '.join(pages[n-1] or '' for n in numbers)
                    if normalize_source(quote) not in text:
                        errors.append(f'{eid}: trecho não encontrado nas páginas indicadas')
                    else:
                        tracked += 1
                if trace.get('conferencia_textual_nao_equivale_aprovacao') is not True:
                    errors.append(f'{eid}: falta distinguir conferência textual de aprovação')
                if evidence.get('lote_extracao') == 'artigos-2026-11-29' and not evidence.get('temas'):
                    errors.append(f'{eid}: novo achado sem temas de recuperação')
            articles.append({'id': identity, 'evidencias': len(article['evidencias']),
                             'pendentes': pending, 'trechos_conferidos': tracked})
    finally:
        if bundle:
            bundle.close()
    return {'articles': articles, 'evidence_count': len(seen),
            'source_checked': archive is not None, 'errors': errors}
