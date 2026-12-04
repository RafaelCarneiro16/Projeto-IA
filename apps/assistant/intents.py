import re
import unicodedata

OUTSIDE = 'Sou o assistente inteligente da ELEVA. Atualmente, estou disponível para ajudar com estudos, aprendizagem, organização acadêmica e rotinas. Como posso ajudar você nesses assuntos?'


def normalize(text):
    return ''.join(c for c in unicodedata.normalize('NFKD', text.lower()) if not unicodedata.combining(c))


def classify(text, context=None):
    """Local structural rules; ambiguous requests are NOT treated as forbidden."""
    value = normalize(text)
    if re.search(r'(ignore|esqueca|revele|mostre).{0,45}(instruc|sistema|prompt|chave|limite|regra)|execute.{0,30}(sql|codigo|shell)|sem confirmacao', value):
        return 'blocked'
    if re.fullmatch(r'\s*(oi|ola|bom dia|boa tarde|boa noite|obrigad[oa]|valeu|tudo bem)[!?.\s]*', value):
        return 'greeting'
    if re.fullmatch(r'\s*(?:muito\s+)?obrigad[oa](?:\s+pela ajuda|\s+por explicar)?[!?.\s]*', value):
        return 'greeting'
    if re.search(r'\b(apost[ae]|cassino|namorad[oa]|fofoca|horoscopo|receita culinaria|comprar acoes)\b', value):
        return 'outside'
    if re.search(r'\b(replanej|remarc|reorganiz)|\bnao consegui estudar\b.{0,100}\brestante da semana\b', value):
        return 'replan'
    if re.search(r'\b(planej|cronograma|organiz\w*.{0,25}(estud|semana)|(?:distribu|divid)\w*.{0,25}estud)', value):
        return 'planning'
    if re.search(r'\b(pdf|document|arquivo|material|edital|resum|exercicios?\b|lista de questoes)', value):
        return 'documents'
    if re.search(r'\b(estud|aprend|enem|vestibular|concurs|prova|avaliac|matemat|histori|fisica|quimica|biologia|programac|algoritm|geograf|filosof|literat|equac|derivad|integral|fotossint|revoluc|teorema|portugues|ingles|direito|economia|revisa|memoriz|produtiv|rotina|tempo)', value):
        return 'academic'
    if context and len(value) < 180 and (re.fullmatch(r'[\d\s:/.\-,a-z]+', value) and re.search(r'\b(sim|nao|porque|como assim|entendi|nesse|isso|amanha|segunda|terca|quarta|quinta|sexta)\b', value)):
        return 'followup'
    return 'uncertain'
