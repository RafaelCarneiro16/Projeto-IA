import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import time

from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import transaction

from .intents import normalize
from .models import AgentPolicy, Document, DocumentChunk, ScientificEvidence


def validate_uploads(files, policy):
    if len(files) > policy.files_per_message:
        raise ValidationError(f'Envie no máximo {policy.files_per_message} arquivos por mensagem.')
    for upload in files:
        if upload.size <= 0 or upload.size > policy.file_mb * 1024 * 1024:
            raise ValidationError(f'Cada PDF deve ter até {policy.file_mb} MB.')
        if Path(upload.name).suffix.lower() != '.pdf' or upload.content_type not in ('application/pdf', 'application/octet-stream'):
            raise ValidationError('Envie apenas arquivos PDF.')
        signature = upload.read(5)
        upload.seek(0)
        if signature != b'%PDF-':
            raise ValidationError('O conteúdo do arquivo não corresponde a um PDF.')


def attach_files(message, uploads):
    for upload in uploads:
        digest = hashlib.sha256()
        for block in upload.chunks():
            digest.update(block)
        upload.seek(0)
        document = Document.objects.filter(conversation=message.conversation, sha256=digest.hexdigest()).first()
        if not document:
            document = Document(conversation=message.conversation, name=Path(upload.name).name[:180], sha256=digest.hexdigest(), size_bytes=upload.size)
            document.file.save(f'{digest.hexdigest()}.pdf', upload, save=False)
            document.save()
        message.documents.add(document)


def extract_pdf(path, policy, progress_callback=None):
    try:
        if progress_callback is None:
            result = subprocess.run([sys.executable, str(Path(__file__).with_name('pdf_extract.py')), str(path), str(policy.max_pages)],
                                    capture_output=True, text=True, timeout=settings.AGENT_PDF_TIMEOUT, encoding='utf-8')
        else:
            with tempfile.TemporaryDirectory(prefix='eleva-progress-') as directory:
                progress=Path(directory)/'progress.json'
                process=subprocess.Popen([sys.executable,str(Path(__file__).with_name('pdf_extract.py')),str(path),str(policy.max_pages),str(progress),'1' if settings.AGENT_OCR_ENABLED else '0'],stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True,encoding='utf-8')
                started=time.monotonic()
                try:
                    while True:
                        try:
                            stdout,stderr=process.communicate(timeout=.5)
                            break
                        except subprocess.TimeoutExpired:
                            if progress.is_file():
                                try: progress_callback(json.loads(progress.read_text()))
                                except (ValueError,OSError): pass
                            if time.monotonic()-started>settings.AGENT_PDF_TIMEOUT:
                                raise subprocess.TimeoutExpired('PDF',settings.AGENT_PDF_TIMEOUT)
                    result=subprocess.CompletedProcess(process.args,process.returncode,stdout,stderr)
                finally:
                    if process.poll() is None:
                        process.kill(); process.communicate()
        if result.returncode:
            return None
        parsed = json.loads(result.stdout)
        if not isinstance(parsed.get('chunks'), list):
            return None
        return parsed
    except (subprocess.TimeoutExpired, OSError, ValueError):
        return None


def process_document(document, *, force=False):
    if not force and document.status in ('ready', 'partial', 'failed'):
        return
    Document.objects.filter(pk=document.pk).update(status='processing',phase='extracting',progress=1)
    # Reuse processed content only within this user's private boundary.
    cached=None if force else Document.objects.filter(conversation__user_id=document.conversation.user_id,sha256=document.sha256,status__in=['ready','partial'],analysis__engine_version='pdf-local-v3').exclude(pk=document.pk).first()
    parsed=None
    if cached:
        parsed={'pages':cached.pages,'analysis':cached.analysis,'chunks':list(cached.chunks.values('page','text','fingerprint','embedding','embedding_version'))}
    if parsed is None:
        def report(value):
            Document.objects.filter(pk=document.pk).update(progress=min(65,max(1,int(value.get('progress',1)))),phase=value.get('phase','extracting')[:40])
        parsed = extract_pdf(document.file.path, AgentPolicy.current(),report)
    if parsed is None:
        Document.objects.filter(pk=document.pk).update(status='failed',phase='failed',progress=100, warning='Não foi possível interpretar o PDF dentro dos limites. Envie uma versão menor, sem senha ou com texto selecionável.')
        return
    with transaction.atomic():
        document = Document.objects.select_for_update().get(pk=document.pk)
        document.chunks.all().delete()
        DocumentChunk.objects.bulk_create([DocumentChunk(document=document, **chunk) for chunk in parsed['chunks']])
        document.pages, document.analysis = parsed['pages'], parsed['analysis']
        document.analysis['engine_version']='pdf-local-v3'
        document.analysis['cache_reused']=bool(cached)
        document.status = 'partial' if parsed['analysis']['ocr_pages'] or parsed['analysis'].get('visual_review_pages') else 'ready'
        document.warning = 'Algumas páginas continuam ilegíveis após a tentativa local de OCR; revise a cobertura.' if document.status == 'partial' else ''
        if parsed['analysis'].get('visual_review_pages'):
            document.warning='Há sinais de tabelas, fórmulas ou figuras que exigem revisão visual; texto/OCR não garante a interpretação desses elementos.'
        document.save(update_fields=['pages', 'analysis', 'status', 'warning'])
    Document.objects.filter(pk=document.pk).update(phase='indexing',progress=70)
    from . import semantic
    chunks=list(document.chunks.all())
    try:
        indexed=semantic.index_chunks(chunks)
    except Exception:
        indexed=False
        document.warning=(document.warning+' A indexação semântica não foi concluída; a busca lexical permanece disponível.').strip()
    if not indexed and not document.warning:
        document.warning='Índice semântico local indisponível; a busca lexical permanece disponível.'
    from .knowledge import analyze_chunks
    document.analysis.update(analyze_chunks(chunks))
    document.analysis['semantic_indexed']=indexed
    document.progress=100; document.phase='complete'
    document.save(update_fields=['analysis','progress','phase','warning','updated_at'])


def tokenize(text):
    return {word for word in re.findall(r'[a-z0-9]{3,}', normalize(text)) if word not in {'para', 'como', 'uma', 'dos', 'das', 'que', 'com', 'por', 'meu', 'minha', 'sobre', 'estudo'}}


def material_context(conversation):
    """Read private exercise sheets in page order, even for generic follow-ups."""
    from django.db.models import Sum
    from django.db.models.functions import Length

    documents = list(conversation.documents.order_by('created_at', 'pk'))
    coverage = []
    sources = []
    for document in documents:
        chunks = document.chunks.order_by('page', 'pk')
        total = chunks.aggregate(chars=Sum(Length('text')))['chars'] or 0
        coverage.append({'document_id': str(document.pk), 'source': document.name,
                         'pages': document.pages, 'status': document.status,
                         'warning': document.warning, 'extracted_chars': total})
        if document.status not in ('ready', 'partial'):
            continue
        for chunk in chunks[:200]:
            sources.append({'source': document.name, 'document_id': str(document.pk),
                            'page': chunk.page, 'text': chunk.text, 'kind': 'private',
                            'retrieval': 'document_order'})
    return sources, coverage


def retrieve(conversation, query, *, limit=6):
    """Bounded local lexical RAG; only this conversation and approved science."""
    from . import semantic
    from django.core.cache import cache
    version_data=[list(conversation.documents.values_list('pk','status','phase','progress','updated_at')),
        list(ScientificEvidence.objects.filter(approved=True).values_list('pk','updated_at','article__version')),semantic.version()]
    cache_key='eleva-rag:'+str(conversation.pk)+':'+hashlib.sha256((query+str(limit)+str(version_data)).encode()).hexdigest()
    cached=cache.get(cache_key)
    if cached is not None:
        return cached
    terms = tokenize(query)
    try:
        query_embedding=semantic.query_vector(query) if semantic.available() else []
    except Exception:
        query_embedding=[]
    candidates = []
    from django.db.models import Q
    match = Q()
    accent_classes = {'a': '[aáàâãä]', 'e': '[eéêèë]', 'i': '[iíìîï]', 'o': '[oóòôõö]', 'u': '[uúùûü]', 'c': '[cç]'}
    for word in sorted(terms)[:20]:
        pattern = ''.join(accent_classes.get(char, re.escape(char)) for char in word)
        match |= Q(text__iregex=pattern)
    chunks = DocumentChunk.objects.filter(document__conversation=conversation, document__status__in=['ready', 'partial'])
    if terms and not query_embedding:
        chunks = chunks.filter(match)
    for chunk in chunks.select_related('document').order_by('document_id', 'page', 'pk')[:10000]:
        lexical=len(terms & tokenize(chunk.text))/max(1,len(terms))
        neural=semantic.similarity(query_embedding,chunk.embedding) if chunk.embedding_version==semantic.version() else 0
        if lexical==0 and neural<.32: continue
        score=.65*neural+.35*lexical
        candidates.append((score, {'source': chunk.document.name, 'document_id': str(chunk.document_id), 'page': chunk.page, 'text': chunk.text[:1500], 'kind': 'private','retrieval':'semantic_local' if neural else 'lexical','score':round(score,4)}))
    science = ScientificEvidence.objects.filter(approved=True, article__status__in=['ready', 'partial'])
    if terms and not query_embedding:
        science = science.filter(match)
    for evidence in science.select_related('article').order_by('pk')[:200]:
        lexical=len(terms & tokenize(evidence.text))/max(1,len(terms))
        neural=semantic.similarity(query_embedding,evidence.embedding) if evidence.embedding_version==semantic.version() else 0
        if lexical==0 and neural<.32: continue
        score=.65*neural+.35*lexical
        candidates.append((score, {'source': evidence.article.citation, 'page': evidence.page, 'text': evidence.text[:1500], 'kind': 'science','retrieval':'semantic_local' if neural else 'lexical','article_version':evidence.article.version,'score':round(score,4)}))
    candidates.sort(key=lambda c: -c[0])
    selected, fingerprints = [], set()
    for score, candidate in candidates:
        fingerprint = hashlib.sha256(candidate['text'].encode()).hexdigest()
        if fingerprint not in fingerprints:
            selected.append(candidate)
            fingerprints.add(fingerprint)
        if len(selected) >= limit:
            break
    cache.set(cache_key,selected,300)
    return selected
