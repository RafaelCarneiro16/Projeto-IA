"""Local multilingual neural embeddings. Runtime has no model download or API."""
import hashlib
import json
from pathlib import Path
import threading
from functools import lru_cache

from django.conf import settings

MODEL='sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2'
REPOSITORY='Qdrant/paraphrase-multilingual-MiniLM-L12-v2-onnx-Q'
_lock=threading.RLock()
_model=None


def model_path():
    return Path(settings.AGENT_SEMANTIC_PATH)


def version():
    try:
        return 'minilm-q@'+json.loads((model_path()/'eleva-model.json').read_text())['revision'][:16]
    except (OSError,ValueError,KeyError):
        return ''


def available():
    return settings.AGENT_SEMANTIC_ENABLED and bool(version()) and (model_path()/'model_optimized.onnx').is_file()


def get_model():
    global _model
    if not available():
        return None
    with _lock:
        if _model is None:
            from fastembed import TextEmbedding
            _model=TextEmbedding(model_name=MODEL,specific_model_path=str(model_path()),local_files_only=True,threads=2)
        return _model


def vectors(texts):
    model=get_model()
    if model is None:
        return [[] for _ in texts]
    import numpy as np
    # This model has 128 input tokens. Average small overlapping passages rather
    # than silently embedding only the beginning of a document chunk.
    pieces,owners=[],[]
    for index,text in enumerate(texts):
        words=text.split()
        for offset in range(0,max(1,len(words)),32):
            pieces.append(' '.join(words[offset:offset+40])[:400] or ' ')
            owners.append(index)
    with _lock:
        encoded=list(model.embed(pieces,batch_size=32))
    result=[]
    for index in range(len(texts)):
        group=[v for v,owner in zip(encoded,owners) if owner==index]
        mean=np.mean(group,axis=0)
        mean=mean/max(float(np.linalg.norm(mean)),1e-12)
        result.append([round(float(x),7) for x in mean])
    return result


@lru_cache(maxsize=128)
def query_vector(text):
    return tuple(vectors([text[:4000]])[0])


def similarity(left,right):
    if not left or len(left)!=len(right):
        return 0.0
    return sum(a*b for a,b in zip(left,right))


def index_chunks(chunks):
    if not available():
        return False
    from .models import DocumentChunk
    chunks=[c for c in chunks if not c.embedding or c.embedding_version!=version()]
    for start in range(0,len(chunks),32):
        batch=chunks[start:start+32]
        encoded=vectors([c.text for c in batch])
        for chunk,embedding in zip(batch,encoded):
            chunk.embedding=embedding; chunk.embedding_version=version()
        DocumentChunk.objects.bulk_update(batch,['embedding','embedding_version'])
    return True
