# Padrão da base científica da ELEVA (esquema 2.0)

Substitui a estrutura de `evidencias.json` do guia anterior. O que muda: **a evidência só descreve resultados**, e a aplicação no agendamento passa a viver em **regras**, que ligam as respostas do questionário de hábitos às evidências.

## As três camadas

```
Pergunta (perguntas.json)  →  Regra (regras.json)  →  Evidência (ART-xxx/evidencias.json)
  "Como estuda?"               gatilho + ação no plano    resultado do artigo, com limites
```

1. **Evidência** (`ART-xxx_.../evidencias.json`): o que o artigo mostrou. Sem recomendações.
2. **Regra** (`regras.json`): "se a resposta X, o planejador faz Y", com a lista de evidências que a apoiam e o nível de suporte.
3. **Pergunta** (`perguntas.json`): códigos de resposta estáveis que os gatilhos das regras usam.

## Campos obrigatórios da evidência
`id_evidencia` (ART-008-E1), `descricao`, `tipo_de_relacao`, `populacao_ou_contexto`, `limitacoes`, `origem_da_informacao`, `referencia_pagina`, `status_validacao`.

- **tipo_de_relacao:** `efeito_experimental` (experimentos ou meta-análise de efeito), `associacao` (correlação, pesquisa), `contexto` (definição, descrição de hábito, teoria) ou `ausencia_de_evidencia` (usada em guarda-corpos).
- **origem_da_informacao:** `resumo_do_artigo`, `trecho_do_artigo`, `comunicado_de_imprensa` ou `fonte_secundaria`. As duas últimas são frágeis: sozinhas só sustentam hipótese, até a equipe achar o trecho no artigo.

## Nível de suporte da regra
| Nível | Quando | Como o app apresenta |
|---|---|---|
| `evidencia` | ao menos uma evidência de efeito experimental (ou de ausência de evidência, nas restrições) | "baseado em pesquisa" |
| `parcial` | só associações, ou evidência de outro contexto | "baseado em pesquisa, com ressalvas" |
| `hipotese` | sem artigo, ou só fonte frágil | "ajuste experimental do projeto" |

A regra pode declarar nível **menor** que o permitido, nunca **maior**. O `validar_base.py` confere isso.

## Regras de ouro
1. **Resultado não é recomendação.** Recomendação só existe em regra, e associação não vira regra universal.
2. **Nenhum número sem fonte.** Parâmetros do planejador valem `a_calibrar` até a equipe decidir e registrar a origem. O validador rejeita números.
3. **Só o que foi validado fica ativo.** Em produção, regra ativa = regra `validada` com todas as evidências ligadas `validadas` (conferidas no PDF, com página). Ao executar `validar_base.py`, regras com evidências vinculadas pendentes são mantidas como `pendente`; quando todas ficam `validada`, o status da regra é atualizado automaticamente. Regras rejeitadas não são revalidadas automaticamente, e regras sem evidências não são aprovadas.
4. **Guarda-corpos** (`tipo: restricao`) valem sempre: não adaptar o método ao "tipo" do aluno e não prometer nota.
5. **Autorrelato → comportamento observado.** As respostas iniciais orientam o primeiro plano; depois, o histórico real de blocos cumpridos deve ter prioridade (peso a calibrar e validar).

## Como o agente usa
1. Lê as respostas do aluno e as regras ativas cujo gatilho é satisfeito.
2. Passa as `acao` ao planejador (código determinístico), junto com a disponibilidade do cadastro.
3. O LLM só recebe o plano, os `id`s das regras aplicadas e as `mensagem_ao_aluno` (com as fontes). Nunca as respostas brutas nem os PDFs.
4. Cada ajuste no cronograma registra o `id` da regra: dá para auditar e medir.

## Fluxo da equipe
1. Baixar o PDF e nomear conforme o guia. 2. Ler o artigo e criar/editar as evidências com página. 3. Marcar `validada`. 4. Ligar a evidência a uma regra (ou criar a regra) e escolher o nível. 5. Rodar `python validar_base.py`; o comando sincroniza e salva os status das regras. 6. Revisar o diff por pull request.

Os textos estão em UTF-8 com acentos, porque aparecem para o aluno. Confirmar com o Codex se o ingestor aceita.

## Rastreabilidade dos PDFs fornecidos

O lote de 29/11/2026 mantém o esquema 2.0 e acrescenta metadados compatíveis com o carregador existente. São 96 registros em 14 artigos, incluindo 57 candidatos novos pendentes de revisão. Não há limite de três evidências por artigo.

- `fonte_documental`, no artigo: entrada no ZIP, hashes SHA-256 do ZIP e do PDF, total de páginas e cobertura da extração.
- `rastreabilidade`, na evidência: páginas físicas do PDF iniciadas em 1, trecho normalizado, hash do trecho e indicação explícita de que conferência textual não equivale a aprovação científica.
- `sistema_paginacao`, nos novos registros: `pdf_1_based`. Referências legadas podem usar numeração editorial; localizar os trechos por `rastreabilidade.paginas_pdf`.
- `temas`, `desfecho`, `lote_extracao` e `revisao`, nos candidatos novos: organização para recuperação e revisão. Não são regras de aplicação.

Execute `python scripts/audit_scientific_bundle.py --archive CAMINHO_DO_ZIP`, a partir da raiz, para comparar documentos e trechos com a fonte. Sem o arquivo original, o auditor verifica apenas integridade interna. Esse comando não altera aprovações nem o banco institucional. O relatório completo está em `docs/SCIENTIFIC_EVIDENCE_AUDIT_2026_11_29.md`.
