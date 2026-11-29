"""Independent reference matching. Metrics remain provisional until human review."""
from .intents import normalize


def evaluate_knowledge(data, reference):
    expected = reference['concepts']
    matched = set(); unknown = []
    for concept in data['concepts']:
        names = {normalize(s) for s in [concept['name'], *concept.get('aliases', [])]}
        hits = {item['name'] for item in expected if names & {normalize(s) for s in [item['name'], *item.get('aliases', [])]}}
        matched.update(hits)
        if not hits: unknown.append(concept['name'])
    edges = {(normalize(p), normalize(c['name'])) for c in data['concepts'] for p in c['prerequisites']}
    aliases = {normalize(alias): normalize(item['name']) for item in expected for alias in [item['name'], *item.get('aliases', [])]}
    mapped_edges = {(aliases.get(a, a), aliases.get(b, b)) for a, b in edges}
    reference_edges = {(normalize(a), normalize(b)) for a, b in reference.get('prerequisites', [])}
    return {'reference_review': reference.get('review_status', 'pending'),
        'concept_recall_proxy': len(matched) / max(1, len(expected)),
        'concept_precision_proxy': (len(data['concepts']) - len(unknown)) / max(1, len(data['concepts'])),
        'prerequisite_recall_proxy': len(mapped_edges & reference_edges) / max(1, len(reference_edges)),
        'matched': sorted(matched), 'missing': sorted({c['name'] for c in expected} - matched),
        'unmatched_requires_human_review': unknown, 'questions_identified': len(data['questions']),
        'note': 'Correspondência por nomes/aliases não equivale a precisão semântica nem eficácia pedagógica. Conceitos não mapeados exigem revisão, não são automaticamente erros.'}
