#!/usr/bin/env python3
"""Valida a Base_Cientifica (esquema 2.0): integridade entre perguntas, regras e evidências.

Uso:  python validar_base.py          # modo estrito: só regras validadas pela equipe contam como ativas
      python validar_base.py --dev    # desenvolvimento: regras pendentes contam como ativas
Sai com código 1 se houver erros.
"""
import glob
import json
import os
import sys

BASE = os.path.dirname(os.path.abspath(__file__))
DEV = "--dev" in sys.argv
REPO_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(BASE)))
if REPO_ROOT not in sys.path:
    sys.path.insert(0, REPO_ROOT)

from apps.assistant.scientific_base import synchronize_rule_validation_statuses

NIVEIS = {"hipotese": 0, "parcial": 1, "evidencia": 2}
RELACOES = {"efeito_experimental", "associacao", "contexto", "ausencia_de_evidencia"}
ORIGENS = {"resumo_do_artigo", "trecho_do_artigo", "comunicado_de_imprensa", "fonte_secundaria"}
FRAGEIS = {"comunicado_de_imprensa", "fonte_secundaria"}  # sozinhas, só sustentam "hipotese"
STATUS = {"pendente", "validada", "rejeitada"}
ACOES = {
    "inserir_sessao", "distribuir_revisoes", "antecipar_inicio", "fixar_horario", "replanejar_falha",
    "limitar_bloco", "inserir_pausa", "sinalizar_ambiente", "evitar_faixa_horaria", "ordenar_prioridade",
    "dividir_em_passos", "restricao_metodo", "restricao_mensagem",
}
OPERADORES = {"em": "unica", "contem_algum": "multipla", "nao_contem": "multipla"}

erros, avisos = [], []


def erro(msg):
    erros.append(msg)


def carregar(caminho):
    with open(caminho, encoding="utf-8") as arquivo:
        return json.load(arquivo)


def sem_numeros(valor):
    """Parâmetros do planejador não podem trazer números: valores são 'a_calibrar', texto ou booleano."""
    if isinstance(valor, bool):
        return True
    if isinstance(valor, (int, float)):
        return False
    if isinstance(valor, dict):
        return all(sem_numeros(v) for v in valor.values())
    if isinstance(valor, list):
        return all(sem_numeros(v) for v in valor)
    return True


# ------------------------------------------------------------------ carga
perguntas = {}
dados = carregar(os.path.join(BASE, "perguntas.json"))
for pergunta in dados["perguntas"]:
    if pergunta["id"] in perguntas:
        erro(f"{pergunta['id']}: pergunta duplicada")
    codigos = [o["codigo"] for o in pergunta["opcoes"]]
    if len(codigos) != len(set(codigos)):
        erro(f"{pergunta['id']}: códigos de opção repetidos")
    perguntas[pergunta["id"]] = {"tipo": pergunta["tipo"], "opcoes": set(codigos)}

evidencias, artigos = {}, set()
for caminho in sorted(glob.glob(os.path.join(BASE, "ART-*", "evidencias.json"))):
    artigo = carregar(caminho)
    artigos.add(artigo["id"])
    if artigo.get("versao_do_esquema") != "2.0":
        erro(f"{artigo['id']}: versao_do_esquema diferente de 2.0")
    for ev in artigo["evidencias"]:
        ev_id = ev["id_evidencia"]
        if ev_id in evidencias:
            erro(f"{ev_id}: evidência duplicada")
        if not ev_id.startswith(artigo["id"] + "-"):
            erro(f"{ev_id}: o id deve começar com {artigo['id']}-")
        if ev["tipo_de_relacao"] not in RELACOES:
            erro(f"{ev_id}: tipo_de_relacao inválido ({ev['tipo_de_relacao']})")
        if ev["origem_da_informacao"] not in ORIGENS:
            erro(f"{ev_id}: origem_da_informacao inválida ({ev['origem_da_informacao']})")
        if ev["status_validacao"] not in STATUS:
            erro(f"{ev_id}: status_validacao inválido")
        if "aplicacao" in ev:
            erro(f"{ev_id}: 'aplicacao' pertence às regras, não à evidência")
        evidencias[ev_id] = ev

regras_path = os.path.join(BASE, "regras.json")
regras_document = carregar(regras_path)
regras = regras_document["regras"]
status_originais = [regra["status_validacao"] for regra in regras]
mudancas_status = synchronize_rule_validation_statuses(regras, evidencias)


def suporte_maximo(regra, evs):
    """Nível mais alto que as evidências ligadas permitem. Evidências frágeis sozinhas valem só como hipótese."""
    firmes = [e for e in evs if e["origem_da_informacao"] not in FRAGEIS]
    tipos = {e["tipo_de_relacao"] for e in firmes}
    if "efeito_experimental" in tipos or (regra["tipo"] == "restricao" and "ausencia_de_evidencia" in tipos):
        return "evidencia"
    if "associacao" in tipos:
        return "parcial"
    return "hipotese"


ids_regras, perguntas_usadas, evidencias_usadas = set(), set(), set()
for regra in regras:
    rid = regra["id"]
    if rid in ids_regras:
        erro(f"{rid}: regra duplicada")
    ids_regras.add(rid)
    if regra["status_validacao"] not in STATUS:
        erro(f"{rid}: status_validacao inválido")
    if regra["nivel_de_suporte"] not in NIVEIS:
        erro(f"{rid}: nivel_de_suporte inválido")
        continue
    if not regra.get("mensagem_ao_aluno", "").strip():
        erro(f"{rid}: falta mensagem_ao_aluno")
    if regra["acao"]["tipo"] not in ACOES:
        erro(f"{rid}: ação desconhecida ({regra['acao']['tipo']})")
    if not sem_numeros(regra["acao"]["parametros"]):
        erro(f"{rid}: parâmetro numérico sem fonte; use 'a_calibrar'")

    gatilho = regra["gatilho"]
    if gatilho["modo"] == "qualquer" and not gatilho["condicoes"]:
        erro(f"{rid}: gatilho 'qualquer' sem condições")
    for cond in gatilho["condicoes"]:
        pid = cond["pergunta"]
        if pid not in perguntas:
            erro(f"{rid}: pergunta inexistente {pid}")
            continue
        perguntas_usadas.add(pid)
        if cond["operador"] not in OPERADORES:
            erro(f"{rid}: operador inválido {cond['operador']}")
        elif OPERADORES[cond["operador"]] != perguntas[pid]["tipo"]:
            erro(f"{rid}: operador {cond['operador']} não serve para pergunta {perguntas[pid]['tipo']} ({pid})")
        for resposta in cond["respostas"]:
            if resposta not in perguntas[pid]["opcoes"]:
                erro(f"{rid}: resposta inexistente {pid}={resposta}")

    evs = []
    for ev_id in regra["evidencias"]:
        if ev_id not in evidencias:
            erro(f"{rid}: evidência inexistente {ev_id}")
        else:
            evs.append(evidencias[ev_id])
            evidencias_usadas.add(ev_id)
    if regra["nivel_de_suporte"] != "hipotese" and not evs:
        erro(f"{rid}: nível '{regra['nivel_de_suporte']}' exige ao menos uma evidência")
    elif NIVEIS[regra["nivel_de_suporte"]] > NIVEIS[suporte_maximo(regra, evs)]:
        erro(f"{rid}: nível '{regra['nivel_de_suporte']}' acima do que as evidências sustentam ('{suporte_maximo(regra, evs)}')")

for pid in sorted(set(perguntas) - perguntas_usadas):
    avisos.append(f"{pid}: nenhuma regra usa esta pergunta")
for ev_id in sorted(set(evidencias) - evidencias_usadas):
    avisos.append(f"{ev_id}: não é usada por nenhuma regra (contexto)")

if erros:
    for regra, status_original in zip(regras, status_originais):
        regra["status_validacao"] = status_original
else:
    if mudancas_status:
        with open(regras_path, "w", encoding="utf-8") as arquivo:
            json.dump(regras_document, arquivo, ensure_ascii=False, indent=2)
            arquivo.write("\n")
        print(
            "Status de regras sincronizados automaticamente: "
            + ", ".join(f"{rid}={status}" for rid, status in mudancas_status)
        )

ativas = []
for regra in regras:
    evs = [evidencias.get(ev_id) for ev_id in regra["evidencias"]]
    pronta = all(e is not None and e["status_validacao"] == "validada" for e in evs)
    pronta = pronta and regra["status_validacao"] == "validada"
    if pronta or (DEV and regra["status_validacao"] != "rejeitada"):
        ativas.append(regra["id"])

# ------------------------------------------------------------------ relatório
por_nivel = {n: sum(1 for r in regras if r["nivel_de_suporte"] == n) for n in NIVEIS}
print(f"{len(artigos)} artigos, {len(evidencias)} evidências, {len(perguntas)} perguntas, {len(regras)} regras")
print("Regras por nível:", ", ".join(f"{n}={c}" for n, c in por_nivel.items()))
validadas = sum(1 for e in evidencias.values() if e["status_validacao"] == "validada")
print(f"Evidências validadas: {validadas}/{len(evidencias)}")
print(f"Regras ativas ({'modo dev' if DEV else 'modo estrito'}): {len(ativas)}/{len(regras)}")
for aviso in avisos:
    print("aviso:", aviso)
for e in erros:
    print("ERRO:", e)
print("OK" if not erros else f"{len(erros)} erro(s)")
sys.exit(1 if erros else 0)
