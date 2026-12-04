from .planning import profile_scientific_rules, scientific_session_minutes


PROMPT = 'Qual método de estudo você recomenda para mim?'

PRACTICES = {
    'inserir_sessao': '**Autoteste.** Feche o material, responda a perguntas de memória e depois confira onde errou.',
    'distribuir_revisoes': '**Revisão espaçada.** Volte ao conteúdo em dias diferentes e comece tentando lembrar o que estudou.',
    'limitar_bloco': '**Blocos de até {minutes} minutos.** Use o tempo de foco que você informou como teto e ajuste conforme a sessão.',
    'inserir_pausa': '**Pausas curtas.** Faça uma pausa entre blocos antes de retomar o conteúdo.',
    'sinalizar_ambiente': '**Menos distrações.** Prepare o material e silencie notificações antes de começar.',
    'antecipar_inicio': '**Comece cedo.** Faça o primeiro bloco no próximo horário disponível para sobrar tempo para revisar.',
    'fixar_horario': '**Horário definido.** Escolha um dia e horário e deixe claro qual exercício vai fazer ao começar.',
    'ordenar_prioridade': '**Priorize avaliações próximas.** Considere também o peso da avaliação e a dificuldade da matéria.',
}


def recommend_study(user):
    answers, rules = profile_scientific_rules(user)
    by_action = {rule['action']['tipo']: rule for rule in rules}
    ranked = [(action, by_action[action]) for action in PRACTICES if action in by_action][:4]
    if not ranked:
        intro = (
            'Ainda não há respostas suficientes para personalizar a recomendação.'
            if not answers else 'Suas respostas ainda não indicam um ajuste específico entre as práticas avaliadas.'
        )
        return {'kind': 'study_recommendation', 'text': (
            f'{intro} Como ponto de partida, tente responder a perguntas sem consultar o material '
            'e retome o assunto em dias diferentes.'
        )}

    minutes = scientific_session_minutes(120, answers, rules)
    lines = ['Com base nas suas respostas ao questionário, experimente estas práticas:']
    references = {}
    for action, rule in ranked:
        lines.append('- ' + PRACTICES[action].format(minutes=minutes))
        for reference in rule['references']:
            references[reference['article_id']] = reference['citation']
    if references:
        lines.append('\n**Pesquisas usadas**')
        lines.extend(f'- {citation}' for citation in references.values())
    return {'kind': 'study_recommendation', 'text': '\n'.join(lines)}
