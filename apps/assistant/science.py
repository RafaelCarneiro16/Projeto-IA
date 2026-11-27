import re

from .models import ScientificEvidence


def extract_candidates(article):
    """Propose literal excerpts only, never infer a finding or approve a claim."""
    count=0
    for chunk in article.extracted.get('chunks',[]):
        sentences=re.split(r'(?<=[.!?])\s+',chunk['text'])
        for sentence in sentences:
            if 60<=len(sentence)<=1500 and re.search(r'(estud|aprend|resultad|evid[eê]nc|observ|effect|learn|study|found|conclu|associa|mem[oó]r|revis)',sentence,re.I):
                _,created=ScientificEvidence.objects.get_or_create(article=article,page=chunk['page'],text=sentence,
                    defaults={'extraction_method':'local_literal_candidate','review_status':'pending','approved':False})
                count+=created
                if count>=150: return count
    return count
