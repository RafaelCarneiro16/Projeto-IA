"""Study-style questionnaire: questions, scoring and plain-language feedback.

Pure Python (no Django), so it can be tested and reused by the planner without a database.
Items are original statements inspired by well-known constructs: conscientiousness (Big Five,
e.g. Mini-IPIP), procrastination (Tuckman) and self-regulated learning (MSLQ). They are NOT a
validated Portuguese adaptation of those scales; say so in the poster.
"""

from dataclasses import dataclass

SCALE_MIN, SCALE_MAX = 1, 5
LOW_MAX, HIGH_MIN = 2.5, 3.5


@dataclass(frozen=True)
class Question:
    key: str
    dimension: str
    text: str
    reverse: bool = False  # reverse-scored items are flipped (6 - answer) before averaging


QUESTIONS = (
    Question("org_1", "organizacao", "Costumo planejar o que vou estudar antes de começar a semana."),
    Question("org_2", "organizacao", "Muitas vezes começo a estudar sem saber exatamente o que vou fazer.", reverse=True),
    Question("adi_1", "adiamento", "Deixo trabalhos e estudos para a última hora."),
    Question("adi_2", "adiamento", "Costumo começar os estudos com bastante antecedência.", reverse=True),
    Question("dis_1", "distracao", "Me distraio com facilidade quando estudo por muito tempo seguido."),
    Question("dis_2", "distracao", "Consigo manter a concentração por longos períodos.", reverse=True),
    Question("rot_1", "rotina", "Prefiro estudar sempre nos mesmos horários."),
    Question("rot_2", "rotina", "Meus horários de estudo mudam bastante de um dia para o outro.", reverse=True),
    Question("pre_1", "pressao", "Rendo mais quando o prazo está perto."),
    Question("pre_2", "pressao", "A pressão de um prazo curto atrapalha meu estudo.", reverse=True),
)
QUESTION_KEYS = frozenset(question.key for question in QUESTIONS)

# label, text for a high score, text for a low score, short trait for a high score, short trait for a low score
DIMENSIONS = {
    "organizacao": (
        "Organização",
        "Você costuma planejar antes de começar. O plano pode ter menos folga entre os blocos.",
        "Você costuma começar sem um roteiro. O plano será mais detalhado e terá mais folga entre os blocos.",
        "gosta de planejar com antecedência",
        "precisa de um roteiro detalhado e de folga entre os blocos",
    ),
    "adiamento": (
        "Adiamento",
        "Você tende a deixar as coisas para perto do prazo. O plano vai antecipar seus blocos antes das provas.",
        "Você costuma começar cedo. O plano não precisa concentrar blocos perto das provas.",
        "tende a deixar para perto do prazo",
        "costuma começar com antecedência",
    ),
    "distracao": (
        "Distração",
        "Você perde o foco em sessões longas. O plano usa blocos mais curtos e com pausas.",
        "Você mantém o foco por bastante tempo. O plano pode usar blocos mais longos.",
        "rende melhor em blocos curtos com pausas",
        "aguenta blocos longos de estudo",
    ),
    "rotina": (
        "Rotina",
        "Você prefere horários fixos. O plano repete os mesmos horários ao longo da semana.",
        "Seus horários variam. O plano pode usar horários diferentes a cada dia.",
        "prefere horários fixos",
        "tem horários variáveis",
    ),
    "pressao": (
        "Pressão",
        "Você rende mais perto do prazo. O plano reserva blocos na reta final, sem deixar tudo para o fim.",
        "A pressão atrapalha o seu estudo. O plano distribui o estudo de forma mais uniforme.",
        "rende mais perto do prazo",
        "prefere estudo distribuído ao longo do tempo",
    ),
}
NEUTRAL_TEXT = "Você ficou no meio-termo, então o plano não faz ajustes especiais aqui."


def compute_scores(answers):
    """Mean per dimension on a 1-5 scale (higher = more of the dimension). Unanswered items are skipped."""
    values = {}
    for question in QUESTIONS:
        answer = answers.get(question.key)
        if answer is None:
            continue
        if not SCALE_MIN <= answer <= SCALE_MAX:
            raise ValueError(f"Resposta fora da escala para {question.key}: {answer}")
        score = SCALE_MIN + SCALE_MAX - answer if question.reverse else answer
        values.setdefault(question.dimension, []).append(score)
    return {dimension: sum(items) / len(items) for dimension, items in values.items()}


def level(score):
    if score <= LOW_MAX:
        return "low"
    if score >= HIGH_MIN:
        return "high"
    return "mid"


def describe(scores):
    """Feedback for the student: tendencies, never labels about who they are."""
    result = []
    for dimension, (label, high_text, low_text, _, _) in DIMENSIONS.items():
        if dimension not in scores:
            continue
        current = level(scores[dimension])
        text = {"high": high_text, "low": low_text, "mid": NEUTRAL_TEXT}[current]
        result.append({"dimension": dimension, "label": label, "score": round(scores[dimension], 1), "level": current, "text": text})
    return result


def traits(scores):
    """Short phrases for the planner or an LLM prompt. Never send the raw answers."""
    phrases = []
    for dimension, (_, _, _, high_trait, low_trait) in DIMENSIONS.items():
        if dimension in scores:
            current = level(scores[dimension])
            if current != "mid":
                phrases.append(high_trait if current == "high" else low_trait)
    return phrases


def procrastination_level(scores):
    """The single 1-5 value stored on the profile, derived from the 'adiamento' score (half rounds up)."""
    return max(SCALE_MIN, min(SCALE_MAX, int(scores["adiamento"] + 0.5)))
