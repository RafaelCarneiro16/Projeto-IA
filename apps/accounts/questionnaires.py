"""Versioned original self-report questionnaires; descriptive, not psychometric."""
import math
from .behavior import EXTRA, SCALE
from apps.planner.style import QUESTIONS

VERSION = 'eleva-context-v2'
FREQUENCY = SCALE
AGREEMENT = list(enumerate(['Discordo totalmente', 'Discordo', 'Nem concordo nem discordo', 'Concordo', 'Concordo totalmente'], 1))

def item(key, text, dimensions, options=None, reference='ART-004', scale='frequency'):
    return dict(id=key, texto=text, dimensions=dimensions, options=options or (AGREEMENT if scale=='agreement' else FREQUENCY), reference=reference, scale=scale)

OLD = {q['id']:q for q in EXTRA}
BEHAVIOR = (
    item('B01', OLD['B01']['texto'], {'procrastination':1}, reference='ART-003'),
    item('B02', OLD['B02']['texto'], {'focus':1,'distraction':-1}, reference='ART-001'),
    item('B08', OLD['B08']['texto'], {'time':-1}),
    item('P01','Você tem uma tarde livre e uma atividade importante. O que costuma acontecer?', {'procrastination':-1,'autonomy':1}, [(1,'Acabo adiando até surgir um prazo mais próximo'),(2,'Faço outras coisas e começo só no fim da tarde'),(3,'Começo, mas alterno bastante com outras atividades'),(4,'Reservo um período e consigo avançar'),(5,'Escolho um primeiro passo e começo sem esperar o momento ideal')], 'ART-003','situation'),
    item('P02','Quando chega uma notificação durante algo importante, o que mais se aproxima do seu dia?', {'distraction':1,'focus':-1}, [(1,'Vejo depois de encerrar o período que reservei'),(2,'Confiro apenas se estou esperando algo urgente'),(3,'Confiro e geralmente volto logo'),(4,'Abro e às vezes sigo para outros aplicativos'),(5,'Acabo perdendo o fio da atividade por bastante tempo')], 'ART-011','situation'),
    item('P03','Mesmo sem vontade, consigo começar uma responsabilidade que escolhi assumir.', {'consistency':1,'autonomy':1}, reference='ART-012'),
    item('P04','Ao planejar o dia, deixo espaço para pausas e imprevistos.', {'organization':1,'time':1}),
    item('P05','Um objetivo de longo prazo perde espaço quando aparece algo agradável para fazer agora.', {'procrastination':1,'motivation':-1}, reference='ART-003'),
    item('P06','Quando algo não sai como esperava, o que costuma acontecer?', {'persistence':1,'adaptability':1}, [(1,'Deixo de lado e custa voltar'),(2,'Paro por bastante tempo antes de decidir o que fazer'),(3,'Preciso conversar ou descansar antes de retomar'),(4,'Reviso o que deu errado e tento um ajuste'),(5,'Experimento outra abordagem e acompanho o resultado')], 'ART-012','situation'),
    item('P07','Consigo dizer por que meus objetivos atuais são importantes para mim.', {'motivation':1}, reference='ART-003',scale='agreement'),
    item('P08','Quando surge um compromisso inesperado, como costuma reorganizar o restante?', {'adaptability':1,'organization':1}, [(1,'Perco a referência do que ainda preciso fazer'),(2,'Tento manter tudo e acabo sobrecarregado'),(3,'Adio algumas coisas, mas nem sempre defino quando retomar'),(4,'Escolho o essencial e remarco o restante'),(5,'Revejo prioridades, limites e o próximo passo possível')], scale='situation'),
    item('P09','Depois de um dia cansativo, consigo reconhecer o que ainda cabe fazer sem ultrapassar meus limites.', {'time':1,'adaptability':1}),
    item('P10','Quando interrompo uma rotina por um dia, consigo retomá-la sem abandonar o restante da semana.', {'consistency':1,'persistence':1}, reference='ART-012'),
    item('P11','Para começar algo novo, preciso que outra pessoa defina exatamente o que devo fazer.', {'autonomy':-1}, reference='ART-003',scale='agreement'),
    item('P12','Uso algum lugar confiável para lembrar compromissos e prazos.', {'organization':1}),
    item('P13','Quando uma tarefa não poderá ficar ideal, o que costuma fazer?', {'procrastination':-1,'adaptability':1}, [(1,'Evito começar ou entregar'),(2,'Recomeço várias vezes e demoro a avançar'),(3,'Avanço, mas gasto mais tempo do que tenho'),(4,'Defino o que é suficiente para aquele momento'),(5,'Entrego uma versão possível e decido depois o que melhorar')], 'ART-003','situation'),
    item('P14','Durante uma atividade exigente, percebo quando preciso de uma pausa e consigo retornar depois.', {'focus':1,'consistency':1}, reference='ART-014'),
    item('P15','Mesmo com lembretes, perco prazos porque subestimo os pequenos passos envolvidos.', {'time':-1,'organization':-1}),
    item('P16','Quando passa o entusiasmo inicial, continuo acompanhando um objetivo que ainda faz sentido para mim.', {'motivation':1,'persistence':1}, reference='ART-003'),
    item('P17','Em períodos de sobrecarga, consigo renegociar responsabilidades em vez de tentar cumprir tudo.', {'adaptability':1,'time':1}),
    item('P18','Quando ninguém está acompanhando, tomo a iniciativa de dar andamento às minhas responsabilidades.', {'autonomy':1,'consistency':1}, reference='ART-012'),
    item('P19','O uso do celular se prolonga além do que eu pretendia, mesmo quando tenho outra prioridade.', {'distraction':1,'procrastination':1}, reference='ART-011'),
    item('P20','O que mais se aproxima de como você mantém um objetivo distante?', {'motivation':1,'organization':1}, [(1,'Só volto a pensar nele quando alguém lembra'),(2,'Dependo principalmente de sentir entusiasmo'),(3,'Avanço em alguns períodos, sem acompanhar o caminho'),(4,'Acompanho pequenos marcos e revejo o objetivo'),(5,'Conecto o objetivo ao meu cotidiano e ajusto os próximos passos')], 'ART-012','situation'),
    item('P21','Uma dificuldade ou crítica me faz concluir rapidamente que não vale a pena continuar.', {'persistence':-1}, reference='ART-003',scale='agreement'),
    item('P22','Consigo proteger um período de concentração reduzindo interrupções que estão sob meu controle.', {'focus':1,'distraction':-1}, reference='ART-011'),
    item('P23','Quando crio um hábito, associo a ação a uma situação concreta do meu dia.', {'consistency':1,'organization':1}, reference='ART-012'),
    item('P24','Quando me frustro, consigo separar o resultado de uma tentativa do valor do meu objetivo.', {'persistence':1,'motivation':1}, reference='ART-003',scale='agreement'),
    item('P25','Quando uma estratégia deixa de funcionar, consigo escolher e testar outra sem esperar uma solução pronta.', {'autonomy':1,'adaptability':1}, reference='ART-012'),
)
LEARNING = tuple(QUESTIONS) + tuple(OLD[k] for k in ('B04','B10','B12'))
SETS = {'behavior': BEHAVIOR, 'learning': LEARNING}
LABELS = {'procrastination':'Tendência a adiar', 'distraction':'Facilidade de distração digital', 'focus':'Retomada e proteção da concentração',
          'consistency':'Disciplina e consistência', 'organization':'Organização pessoal', 'motivation':'Clareza e sustentação dos objetivos',
          'time':'Gestão do tempo e dos limites', 'adaptability':'Adaptação a imprevistos', 'persistence':'Persistência diante de dificuldades', 'autonomy':'Autonomia e iniciativa'}

def saved_answers(user, kind):
    from apps.planner.models import StudyStyleAnswer
    from .models import BehavioralAnswer
    keys = {q['id'] for q in SETS[kind]}
    saved = {a.question_key:a.value for a in StudyStyleAnswer.objects.filter(user=user,question_key__in=keys)}
    saved.update({a.question_key:a.value for a in BehavioralAnswer.objects.filter(user=user,question_key__in=keys)})
    return {q['id']:saved[q['id']] for q in SETS[kind] if q['id'] in saved and valid(q,saved[q['id']])}

def options(q):
    if 'opcoes' in q: return [(o['codigo'],o['texto']) for o in q['opcoes']]
    return q.get('options',FREQUENCY)

def valid(q, value):
    from apps.planner.style import validate_answer
    if 'opcoes' in q: return validate_answer(q,value)
    return type(value) is int and value in dict(options(q))

def report(user, kind):
    saved = saved_answers(user,kind)
    dimensions = []
    if kind == 'behavior':
        for key,label in LABELS.items():
            eligible=[q for q in BEHAVIOR if key in q['dimensions']]
            answered=[q for q in eligible if q['id'] in saved]
            enough=len(answered)>=max(2,math.ceil(len(eligible)*.6))
            values=[((saved[q['id']]-1) if q['dimensions'][key]==1 else (5-saved[q['id']]))/4*100 for q in answered]
            score=round(sum(values)/len(values)) if enough else None
            risk=key in ('procrastination','distraction')
            interpretation='Responda mais situações desta dimensão para visualizar uma pontuação.' if score is None else ('Maior presença desta tendência nas respostas.' if score>=67 else 'Presença intermediária nas respostas.' if score>=34 else 'Menor presença desta tendência nas respostas.')
            dimensions.append(dict(key=key,label=label,score=score,answered=len(answered),total=len(eligible),interpretation=interpretation,
                strength=score is not None and ((risk and score<=33) or (not risk and score>=67)),
                difficulty=score is not None and ((risk and score>=67) or (not risk and score<=33))))
    answers=[]
    for q in SETS[kind]:
        if q['id'] in saved:
            value=saved[q['id']]; labels=dict(options(q))
            answers.append({'question':q['texto'],'answer':', '.join(labels[v] for v in value) if isinstance(value,list) else labels[value]})
    return {'version':VERSION,'kind':kind,'answered':len(saved),'total':len(SETS[kind]),'dimensions':dimensions,'answers':answers,
            'strengths':[d for d in dimensions if d['strength']], 'difficulties':[d for d in dimensions if d['difficulty']],
            'provenance':'normalized_self_report','validated_instrument':False}
