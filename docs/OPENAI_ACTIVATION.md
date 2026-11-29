# Preparação da ativação OpenAI — ELEVA

Estado: a única chamada inicial autorizada foi concluída com sucesso em
26/11/2026: 182 tokens de entrada, 32 de saída e custo estimado de US$ 0,00003420.
Saldo estimado após o teste: US$ 4,99996580. A trava voltou a permanecer False
(o teste usou uma habilitação restrita ao seu próprio processo). Não repetir
sem nova autorização. Ver [relatório técnico](AGENT_COMPLETION_REPORT.md).

## Chave e trava de ativação

Arquivo local: `C:\Users\Rafael\Documents\GitHub\Projeto-IA\.env`.
Na configuração preparada nesta execução:

- Linha 32: `AGENT_PROVIDER=openai`.
- Linha 33: `AGENT_EXTERNAL_CALLS_ENABLED=False`.
- Linha 34: `AGENT_MODEL=gpt-6-luna`.
- Linha 38: `OPENAI_API_KEY=` — inserir a chave manualmente depois de `=`.

Não enviar a chave no chat, em capturas ou em commits. Se já foi preenchida,
mantenha o valor e não o copie para nenhum outro arquivo. **Deixe a linha 33 em
False até confirmar o teste com o responsável.** O gateway verifica essa trava
antes de reservar orçamento e novamente antes do transporte HTTP.

O `.env` está ignorado pelo Git e não é um arquivo rastreado. `.env.example`
contém apenas um campo vazio. Nenhum template, resposta JSON ou JavaScript
recebe a chave. Mensagens brutas de erro do fornecedor não são devolvidas nem
gravadas em logs. O console remove o valor da chave, inclusive de tracebacks;
variáveis sensíveis são protegidas também nas páginas de erro de desenvolvimento.
O transporte recusa redirecionamentos para impedir reenvio do cabeçalho de
autenticação a outro destino.

Variáveis do processo têm precedência sobre o `.env`. Após autorização e mudança
da trava, reiniciar servidor e worker para não manter configuração antiga.

Verificação local, sem rede e sem mostrar segredos:

```powershell
.\.venv\Scripts\python.exe manage.py agent_readiness
```

## Saldo cumulativo e bloqueio

- Compra inicial informada pelo responsável: **US$ 5,00**, registrada uma vez.
- Margem fixa protegida: **US$ 0,25**.
- Limite de consumo/reservas inicial: **US$ 4,75**.
- Saldo inicial estimado no fornecedor: **US$ 5,00**.
- Consumo inicial e reservas reais observados na preparação: **US$ 0,00**.

O orçamento financeiro nunca é renovado pela virada do dia, mês ou ano. O saldo
é calculado pela soma de compras manuais menos todas as chamadas OpenAI da
aplicação, inclusive de meses anteriores. Operações locais/mock não gastam dinheiro.

Cada chamada reserva seu pior custo estimado sob o mesmo lock PostgreSQL usado
pelo gateway. A chamada é recusada **antes** do envio se a reserva ultrapassaria
US$ 4,75. Portanto, o bloqueio pode acontecer um pouco antes de o custo efetivo
chegar exatamente a esse valor. Ao conhecer o consumo, a reserva é substituída
pelo custo estimado com os tokens reais. Timeout, interrupção e uso desconhecido
mantêm a reserva conservadora. Cache, gravações de cache e raciocínio não são
somados duas vezes ao total de tokens.

O histórico de chamadas é protegido contra exclusão em cascata de conversas ou
contas, evitando que apagar um registro reponha orçamento. Preços e compras
registrados são imutáveis na administração. A aplicação não integra meios de
pagamento nem implementa recarga, renovação ou compra automática.

As cotas diária/mensal de tokens permanecem como controles adicionais. Renovar
uma cota de tokens não repõe dinheiro.

## Alertas e painel

Abra `/assistente/gestao/` com staff e permissões de visualizar interações e
chamadas. O bloco financeiro sempre mostra valores cumulativos, independentemente
dos filtros de período das interações.

| Limiar | Consumo/reserva com US$ 5 registrados |
| --- | --- |
| 50% | US$ 2,50 |
| 80% | US$ 4,00 |
| 90% | US$ 4,50 |
| 95% | US$ 4,75 |

Os alertas são persistidos no banco e exibidos no painel, sem duplicações para
o mesmo total de créditos. O histórico identifica consumo **ou reserva**, não
afirma que uma reserva já foi faturada. Não envia emails ou notificações externas.
Uma nova compra manual altera a base percentual; o histórico anterior permanece.

O painel mostra créditos, custo conhecido, reservas desconhecidas, saldo estimado,
limite preventivo, margem, saldo autorizado para novas chamadas, tokens reais
informados e motivos de bloqueio do provedor.

## Registrar uma nova compra

1. O responsável compra créditos manualmente na OpenAI Platform.
2. No painel, use **Registrar compra já realizada**; ou no Django Admin abra
   **Assistente IA → Credit purchases → Adicionar**.
3. Informe o valor efetivamente comprado e uma referência única, sem credenciais.
   É necessário ter a permissão `assistant.add_creditpurchase`.
4. O backend grava administrador/data/auditoria. Não apaga custos anteriores e
   não realiza uma nova cobrança externa.

A margem permanece fixa em US$ 0,25. Exemplo: mais US$ 5 registrados elevam os
créditos cumulativos para US$ 10 e o teto cumulativo para US$ 9,75. O saldo
disponível ainda desconta todo o consumo e as reservas anteriores.

`agent_finance_setup` é idempotente e registra apenas a compra inicial autorizada;
executá-lo novamente não adiciona outros US$ 5.

## Modelo e preços validados

Modelo: **`gpt-6-luna`**, Responses API. Preços padrão em USD por milhão de tokens
verificados em 26/11/2026:

| Categoria | US$ / milhão |
| --- | --- |
| Entrada comum | 0,10 |
| Entrada lida do cache | 0,01 |
| Saída (inclui raciocínio quando houver) | 0,50 |
| Gravação de cache por 30 min | 0,125 |
| Gravação de cache por 12 h | 0,25 |

Fontes: [modelo e preços](https://developers.openai.com/api/docs/models/gpt-6-luna),
[regras de cache](https://developers.openai.com/api/docs/guides/prompt-caching).
Versão local: `2026-11-26-standard-usd-v2`.

O gateway fixa `service_tier=default`, `reasoning.effort=none`, `store=false` e
`prompt_cache_options.mode=explicit` **sem breakpoints**, desativando gravações
automáticas de cache. A reserva ainda considera a tarifa de escrita de 30 minutos
como proteção adicional. O cálculo suporta tokens de escrita/TTL caso retornados
pelo fornecedor. Preços especiais, futuros ou outras modalidades exigem nova
versão de preços e revisão antes do uso.

O saldo local é estimado e cobre apenas esta aplicação. Outros programas usando
a conta, validade dos créditos e ajustes do fornecedor não são sincronizados.
Conferir o saldo na OpenAI continua necessário. A recarga automática na plataforma
permanece sob controle do responsável, que informou tê-la desativado.

## Erros e reabilitação

- **401:** chave inválida, revogada ou expirada. Retorna orientação segura e bloqueia
  novas chamadas até intervenção administrativa.
- **403:** falta de acesso/permissão. Bloqueio administrativo, sem repetir a chamada.
- **429 por créditos/cota:** inclui `credit_balance_exhausted`, `insufficient_quota`
  e limites de gastos. Bloqueia novas chamadas; nunca tenta recarregar créditos.
- **429 por frequência:** orienta aguardar e não repete automaticamente.
- **Timeout/5xx/resposta desconhecida:** consumo pode ser incerto; mantém reserva.

Rejeições HTTP anteriores à geração ficam registradas como rejeitadas, sem
consumo gerado. Não são tratadas como respostas bem-sucedidas. Erros incertos
preservam a reserva. Referência: [erros oficiais](https://developers.openai.com/api/docs/guides/error-codes).

Após corrigir chave, créditos ou permissões no fornecedor, um administrador com
permissão de alterar política pode selecionar **Reabilitar provedor após corrigir
chave/créditos no fornecedor** no admin da política. Isso não remove o limite
financeiro nem a trava de ativação do ambiente.

## Autorização noturna de 28–29/11/2026

O responsável autorizou novos ensaios reais e as duas etapas, com teto **cumulativo
de US$ 0,50** até 05h00 de 29/11 (Brasília). Essa autorização substituiu a restrição
histórica abaixo somente durante a execução indicada; não é autorização permanente
para novos experimentos. Chamadas já habilitadas no ambiente foram preservadas,
sem compra de créditos ou aumento de limites. As contas sintéticas ficam sob o
controle acumulado da política, além dos controles financeiros existentes.

Às 01h47: US$ 0,03740350 registrados, sem uso desconhecido. Ensaios encerrados.
Consulte [entrega consolidada](HYBRID_FINAL_REPORT.md) e
[ledger resumido](experiments/hybrid-night-results.json).

## Procedimento histórico para uma nova verificação autorizada

A autorização da chamada inicial já foi utilizada. Somente após uma nova
autorização explícita do responsável:

1. Alterar `AGENT_EXTERNAL_CALLS_ENABLED=True` e reiniciar processos.
2. Selecionar uma conta ativa e executar:

```powershell
.\.venv\Scripts\python.exe manage.py agent_probe --user ID_DA_CONTA --confirm-paid-test
```

O comando faz **uma chamada**, com até **96 tokens de saída**, sem ferramentas,
sem loops e sem retentativas. Uma tentativa de ferramenta não oferecida é recusada.
Registra tokens reais e custo no painel. A validade da chave e a disponibilidade
efetiva do modelo somente poderão ser confirmadas nesse teste autorizado.

O teste inicial foi executado uma única vez, sem ferramentas/documentos e sem
retentativas. Durante o restante do desenvolvimento, chamadas pagas permaneceram
desativadas e foram utilizadas fixtures em banco temporário.
