# Como incorporar os artigos científicos

A equipe pode cadastrar, processar, revisar e atualizar artigos sem alterar código.
A base institucional está separada dos PDFs privados. Não há artigos reais
cadastrados no estado entregue; as fixtures são apenas testes em banco temporário.

## 1. Organizar e cadastrar

Guarde PDFs com texto selecionável, quando possível. Digitalizações podem passar
pelo OCR local; confira o texto reconhecido antes de aprovar qualquer evidência.

No Django Admin, use **Assistente IA → Scientific articles → Adicionar**:

- PDF original, título e referência bibliográfica real são obrigatórios.
- Preencha autores, ano, DOI, URL da fonte, categoria e tags quando disponíveis.
- Não use nomes de artigos ou resultados inventados para preencher campos.
- O limite por mensagem do chat não limita a quantidade de artigos institucionais.
  O limite por arquivo/páginas é configurado na política administrativa.

Para importação em lote, coloque PDFs e um manifesto JSON na mesma pasta:

```json
[
  {
    "file": "artigo.pdf",
    "title": "SUBSTITUIR PELO TÍTULO REAL",
    "citation": "SUBSTITUIR PELA REFERÊNCIA REAL",
    "authors": "SUBSTITUIR PELOS AUTORES",
    "year": null,
    "doi": "",
    "source_url": "",
    "category": "Aprendizagem",
    "tags": ["revisão"]
  }
]
```

O exemplo contém campos a preencher, não representa uma referência científica.
Execute com os metadados reais:

```powershell
.\.venv\Scripts\python.exe manage.py import_scientific_articles CAMINHO\artigos.json
.\.venv\Scripts\python.exe manage.py agent_worker --once
```

O importador aceita somente PDFs dentro da pasta do manifesto. Repetir o mesmo
PDF/título/DOI não duplica o cadastro. O processamento reutiliza conteúdo já
extraído quando apropriado, mas nunca copia aprovações de outro artigo.

## 2. Conferir o processamento

O worker extrai páginas, texto, cabeçalhos e sinais de estrutura. Em digitalizações,
tenta OCR local. O arquivo original fica preservado. A área `extracted` contém
trechos e páginas; advertências identificam conteúdo ilegível ou parcial.

O sistema propõe **trechos literais candidatos** que mencionam aprendizagem,
resultados ou temas relacionados. Isso não é uma conclusão científica nem uma
aprovação automática. Frases podem ser irrelevantes ou incompletas; é obrigatório
avaliar o estudo original e seu contexto.

## 3. Revisar evidências

Abra **Scientific evidence** e filtre por artigo, categoria ou revisão pendente.

1. Compare trecho, página e contexto com o PDF original.
2. Registre a interpretação no campo próprio, separada da citação literal.
3. Confira método, população, limitações e aplicabilidade à ELEVA.
4. Selecione **Aprovada** ou **Rejeitada**. Também existem ações em lote para
   trechos que já foram efetivamente revisados.

O backend impede aprovar um trecho que não corresponda à página extraída.
A administração registra revisor, data e auditoria. Somente evidências aprovadas
entram no RAG; rejeitadas e pendentes não fundamentam respostas.

As evidências aprovadas recebem embeddings multilíngues locais para recuperação
semântica. Não há cobrança OpenAI nem envio do artigo ao fornecedor. Se o modelo
local falhar, a revisão continua disponível e a recuperação lexical permanece
ativa, identificada como tal.

## 4. Associar evidências a regras

Em **Planning rules**, informe nome, evidência aprovada e justificativa.
Parâmetros aceitos:

| Parâmetro | Faixa |
| --- | --- |
| `difficulty_weight` | 0 a 5 |
| `relevance_weight` | 0 a 5 |
| `review_fraction` | 0 a 0,5 |
| `break_minutes` | 0 a 30 |

Exemplo de estrutura, **sem valor científico validado**:

```json
{"difficulty_weight": 1, "relevance_weight": 2, "review_fraction": 0.2, "break_minutes": 5}
```

Não ativar esses números como se tivessem sido demonstrados por um artigo.
A equipe deve justificar a transformação de uma evidência em um parâmetro
operacional e validá-lo. Regras sem evidências continuam identificadas como
heurísticas experimentais.

Alterar uma regra cria uma revisão anterior e incrementa sua versão. As propostas
armazenam parâmetros e referências utilizados. Uma proposta pendente precisa ser
regenerada se regras ou evidências mudarem antes da confirmação.

## 5. Atualizar conhecimento

Editar PDF ou metadados relevantes de um artigo preserva a versão anterior,
o caminho do original, a extração e o estado das evidências em **Article revisions**.
Uma troca de PDF enfileira novo processamento. Aprovações anteriores são revogadas
até nova revisão; regras dependentes deixam de ser utilizadas nesse intervalo.

Para reconstruir embeddings depois de uma atualização do modelo local:

```powershell
.\.venv\Scripts\python.exe manage.py reindex_documents --science
```

Para refazer OCR/extração de documentos privados de uma conta, sem chamar a LLM:

```powershell
.\.venv\Scripts\python.exe manage.py reindex_documents --user ID --force
```

## 6. Validar academicamente

Depois da importação e aprovação:

1. Definir casos com objetivo, materiais, esforço de referência, disponibilidade,
   prazos e compromissos conhecidos.
2. Fixar versões dos artigos, evidências, regras e modelo antes da comparação.
3. Comparar distribuição igualitária, LLM isolada e agente híbrido usando o mesmo
   caso e recursos. Execuções extensivas da LLM real exigem nova autorização.
4. Usar `evaluate_agent` para cobertura, cobertura ponderada, eficiência do esforço,
   conflitos, sobreposições, prazos, tempo de execução, tokens e custos informados.
5. Fazer avaliação humana cega da clareza, viabilidade e qualidade percebida,
   com rubrica definida antes de ver qual método gerou cada plano.
6. Registrar falhas e revisar parâmetros. Não transformar um teste sintético de
   infraestrutura em uma alegação de eficácia pedagógica.

O avaliador não usa a própria LLM para julgar sua resposta. Resultados de LLM
isolada permanecem `not_run` até fornecer uma execução real e sua procedência.
