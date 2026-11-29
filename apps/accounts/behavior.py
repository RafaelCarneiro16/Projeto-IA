"""Original self-report items. No clinical scoring, weights or latent traits."""
from apps.planner.style import QUESTIONS as EXISTING_QUESTIONS

ITEMS = (
    ('B01', 'Início das atividades', 'Adio começar atividades importantes mesmo sabendo que o prazo está próximo.', 'ART-003'),
    ('B02', 'Concentração', 'Consigo voltar à atividade depois de perceber uma distração.', 'ART-001'),
    ('B03', 'Regularidade', 'Mantenho os horários de estudo que escolhi para a semana.', 'ART-004'),
    ('B04', 'Organização', 'Antes de estudar, separo os materiais de que vou precisar.', 'ART-004'),
    ('B05', 'Persistência', 'Quando um exercício é difícil, tento outra estratégia antes de parar.', 'ART-003'),
    ('B06', 'Autonomia', 'Consigo escolher uma próxima ação de estudo sem depender de outra pessoa.', 'ART-003'),
    ('B07', 'Motivação', 'Consigo relacionar o que estudo com um objetivo importante para mim.', 'ART-003'),
    ('B08', 'Estimativa do tempo', 'Levo mais tempo do que esperava para concluir atividades.', 'ART-004'),
    ('B09', 'Acompanhamento', 'Comparo o que planejei estudar com o que consegui realizar.', 'ART-004'),
    ('B10', 'Compreensão', 'Confiro se consigo explicar ou resolver algo sem consultar o material.', 'ART-001'),
    ('B11', 'Execução', 'Consigo transformar uma tarefa grande em próximos passos concretos.', 'ART-012'),
    ('B12', 'Retomada', 'Depois de perder uma sessão, tenho dificuldade para retomar os estudos.', 'ART-012'),
)
SCALE = [(1, 'Nunca'), (2, 'Raramente'), (3, 'Às vezes'), (4, 'Frequentemente'), (5, 'Quase sempre')]
EXTRA = tuple({'id': key, 'texto': text, 'dimension': dimension, 'reference': reference} for key, dimension, text, reference in ITEMS)
ALL_QUESTIONS = tuple(EXISTING_QUESTIONS) + EXTRA


def answer_summary(user):
    from apps.planner.models import StudyStyleAnswer
    from .models import BehavioralAnswer
    saved = {a.question_key: a.value for a in StudyStyleAnswer.objects.filter(user=user)}
    saved.update({a.question_key: a.value for a in BehavioralAnswer.objects.filter(user=user)})
    result = []
    for q in ALL_QUESTIONS:
        if q['id'] not in saved:
            continue
        value = saved[q['id']]
        choices = dict(SCALE) if q['id'].startswith('B') else {o['codigo']: o['texto'] for o in q['opcoes']}
        labels = [choices.get(v, '') for v in value] if isinstance(value, list) else [choices.get(value, '')]
        result.append({'question': q['texto'], 'answer': ', '.join(labels), 'key': q['id']})
    return result
