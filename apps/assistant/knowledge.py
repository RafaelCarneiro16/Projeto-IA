"""Explainable local structure/semantics; candidates never become approved science."""
from collections import Counter
import re

from .documents import tokenize
from .semantic import similarity


def analyze_chunks(chunks):
    groups=[]; relationships=[]
    for chunk in chunks:
        words=tokenize(chunk.text)
        if not words: continue
        keywords=[word for word,_ in Counter(re.findall(r'[\w]{4,}',chunk.text.lower())).most_common(6)]
        group=None
        for candidate in groups:
            overlap=len(words & candidate['_words'])/max(1,min(len(words),len(candidate['_words'])))
            neural=similarity(chunk.embedding,candidate['_embedding'])
            if overlap>.65 or neural>.78:
                group=candidate; break
        if group is None:
            group={'topic':' / '.join(keywords[:3]),'pages':[],'similar_chunks':0,'_words':words,'_embedding':chunk.embedding}
            groups.append(group)
        group['pages']=sorted(set(group['pages']+[chunk.page])); group['similar_chunks']+=1
        for match in re.finditer(r'(?:pr[eé]-requisito[s]?|antes de estudar|depende de|requer conhecimento de)\s*[:\-]?\s*([^.!?\n]{5,180})',chunk.text,re.I):
            relationships.append({'page':chunk.page,'candidate':match.group(1).strip(),'status':'requires_user_review'})
    text=' '.join(c.text for c in chunks)
    words=re.findall(r'\w+',text)
    math_count=len(re.findall(r'[=∫∑√±≤≥∂]|\b(?:demonstre|prove|calcule)\b',text,re.I))
    long_words=sum(len(w)>11 for w in words)
    complexity=min(5,max(1,round(1+math_count/max(1,len(words))*25+long_words/max(1,len(words))*12)))
    return {'topic_groups':[{k:v for k,v in g.items() if not k.startswith('_')} for g in groups[:100]],
        'possible_dependencies':relationships[:100],'semantic_method':'multilingual-local-embeddings' if any(c.embedding for c in chunks) else 'lexical-overlap',
        'complexity_estimate':complexity,'math_operator_signals':math_count,'technical_word_ratio':round(long_words/max(1,len(words)),3),
        'scientific_validation':False}
