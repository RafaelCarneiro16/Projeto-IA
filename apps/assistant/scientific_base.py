import json
from pathlib import Path


BASE_DIRECTORY = Path(__file__).with_name("scientific_base")


def load_scientific_base():
    def load_json(path):
        with path.open(encoding="utf-8") as source:
            return json.load(source)

    questionnaire = load_json(BASE_DIRECTORY / "perguntas.json")
    rules = load_json(BASE_DIRECTORY / "regras.json")["regras"]
    evidence = {}
    for path in sorted(BASE_DIRECTORY.glob("ART-*/evidencias.json")):
        article = load_json(path)
        for item in article["evidencias"]:
            evidence[item["id_evidencia"]] = {
                **item,
                "article_id": article["id"],
                "reference": article["referencia"],
            }
    return {
        "version": questionnaire["versao_do_esquema"],
        "questions": questionnaire["perguntas"],
        "rules": rules,
        "evidence": evidence,
    }


def synchronize_rule_validation_statuses(rules, evidence_by_id):
    changes = []
    for rule in rules:
        current_status = rule["status_validacao"]
        if current_status == "rejeitada":
            continue
        if current_status not in {"pendente", "validada"}:
            continue

        evidence_ids = rule["evidencias"]
        if not evidence_ids:
            # Evidence-free rules require manual review; never auto-approve or reset them.
            continue
        all_evidence_validated = True
        for evidence_id in evidence_ids:
            evidence = evidence_by_id.get(evidence_id)
            if evidence is None or evidence["status_validacao"] != "validada":
                all_evidence_validated = False
                break

        new_status = "validada" if all_evidence_validated else "pendente"
        if current_status != new_status:
            rule["status_validacao"] = new_status
            changes.append((rule["id"], new_status))
    return changes


SCIENTIFIC_BASE = load_scientific_base()
QUESTIONS = tuple(SCIENTIFIC_BASE["questions"])
QUESTION_BY_ID = {question["id"]: question for question in QUESTIONS}
QUESTION_KEYS = frozenset(QUESTION_BY_ID)


def validate_answer(question, value):
    option_codes = {option["codigo"] for option in question["opcoes"]}
    if question["tipo"] == "multipla":
        return (
            isinstance(value, list)
            and 1 <= len(value) <= question["max_respostas"]
            and all(isinstance(item, str) for item in value)
            and len(value) == len(set(value))
            and all(item in option_codes for item in value)
        )
    return isinstance(value, str) and value in option_codes


def _condition_matches(condition, answers):
    value = answers.get(condition["pergunta"])
    choices = condition["respostas"]
    if condition["operador"] == "em":
        return isinstance(value, str) and value in choices
    if condition["operador"] == "contem_algum":
        return isinstance(value, list) and all(isinstance(item, str) for item in value) and bool(set(value) & set(choices))
    if condition["operador"] == "nao_contem":
        return isinstance(value, list) and all(isinstance(item, str) for item in value) and not set(value) & set(choices)
    raise ValueError(f"Operador científico desconhecido: {condition['operador']}")


def validated_rules_for(answers):
    """Return rules whose trigger, rule review and every linked evidence are validated."""
    matches = []
    evidence_by_id = SCIENTIFIC_BASE["evidence"]
    for rule in SCIENTIFIC_BASE["rules"]:
        linked_evidence = [evidence_by_id.get(identifier) for identifier in rule["evidencias"]]
        if rule["status_validacao"] != "validada":
            continue
        if any(item is None or item["status_validacao"] != "validada" for item in linked_evidence):
            continue
        trigger = rule["gatilho"]
        conditions = trigger["condicoes"]
        if trigger["modo"] == "sempre":
            triggered = True
        elif trigger["modo"] == "qualquer":
            triggered = any(_condition_matches(condition, answers) for condition in conditions)
        else:
            raise ValueError(f"Modo de gatilho científico desconhecido: {trigger['modo']}")
        if not triggered:
            continue

        references = []
        seen_articles = set()
        for item in linked_evidence:
            if item["article_id"] in seen_articles:
                continue
            seen_articles.add(item["article_id"])
            reference = item["reference"]
            references.append({
                "article_id": item["article_id"],
                "citation": (
                    f"{', '.join(reference['autores'])} ({reference['ano']}). "
                    f"{reference['titulo']}. DOI: {reference['doi']}"
                ),
            })
        matches.append({
            "id": rule["id"],
            "name": rule["nome"],
            "support": rule["nivel_de_suporte"],
            "support_label": {
                "evidencia": "Baseado em pesquisa",
                "parcial": "Baseado em pesquisa, com ressalvas",
                "hipotese": "Ajuste experimental do projeto",
            }[rule["nivel_de_suporte"]],
            "message": rule["mensagem_ao_aluno"],
            "action": rule["acao"],
            "evidence_ids": rule["evidencias"],
            "references": references,
        })
    return matches
