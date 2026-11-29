# Administração da ELEVA

O painel dedicado fica em **http://127.0.0.1:8000/administracao/**.
O Django Admin permanece em **http://127.0.0.1:8000/admin/**.
A opção Administração aparece na barra lateral após autenticação de uma conta autorizada.

## Primeiro superadministrador

Preservado o comando padrão, sem credenciais fixas:

```powershell
.\.venv\Scripts\python.exe manage.py createsuperuser
```

Para promover uma conta existente, use seu nome de login (que pode ser um e-mail):

```powershell
.\.venv\Scripts\python.exe manage.py eleva_promote_superuser --username "SEU_LOGIN" --confirm
```

O comando requer acesso confiável ao terminal, uma conta ativa e uma senha utilizável.
Ele preserva a senha e audita a promoção. Sem `--confirm`, não altera privilégios.
Na sessão de 28/11/2026, o responsável autorizou a promoção da conta ID 1; ela já foi
executada, com o hash da senha conferido e preservado. Não é necessário repeti-la.

## Acessos

| Nível | Acesso |
| --- | --- |
| Usuário comum | Seus dados, conversas, PDFs e funcionalidades acadêmicas |
| Administrador | Monitoramento, usuários comuns/cotas, base científica e auditoria, conforme permissões Django |
| Superadministrador | Também concede/revoga privilégios, controla orçamento/preços e permite/pausa chamadas externas |

O grupo **ELEVA — Administradores** reúne permissões Django e `is_staff`. O painel
requer conta ativa e permissões de visualização de interações e chamadas; a gestão
de contas exige `assistant.manage_eleva_users`. Atribuir apenas `is_staff` não
concede acesso ao painel. Não há banco paralelo de identidades ou papéis.

Abra Usuários e permissões, pesquise a conta e consulte sua página. Administradores
podem definir cotas e ativar/desativar usuários comuns; não podem alterar outras contas
administrativas. Superadministradores podem selecionar o nível de acesso. Revogar o
acesso administrativo retira `is_staff`, o privilégio de superusuário e as concessões
administrativas. O último superadministrador ativo é protegido no serviço e no modelo;
o Django Admin também protege os formulários e operações de remoção em lote.

## Módulos

- Visão geral: indicadores reais, estados vazios, falhas e consumo conhecido/desconhecido.
- Usuários e permissões: pesquisa, conta, grupos, permissões efetivas, cotas e consumo.
- Consumo: entrada, saída e cache (subconjunto da entrada), gráficos por período,
  conta, modelo, componente e solicitação. Filtros não duplicam chamadas em agregações.
- Interações: metadados, documentos processados, duração e cada chamada associada,
  incluindo reservas, tokens desconhecidos e custo estimado.
- Financeiro: saldo cumulativo, margem, alertas, reservas, preços imutáveis e registro
  de créditos **já adquiridos**. O painel não compra créditos nem renova dinheiro.
- Base científica: importação de PDF com metadados, processamento, revisão humana de
  trechos literais, regras vinculadas a evidências aprovadas e versões anteriores.
- Configurações: modelo permitido, cotas, saída estruturada, limites documentais e pausa.
- Processamento documental: fila, fase, progresso, páginas e tamanho, sem acesso aos PDFs privados. Documentos com falha podem ser reenfileirados para
  extração local, sem solicitar uma chamada paga.
- Auditoria: responsável, ação, identificador e data, sem conteúdo das conversas.

A pausa administrativa é persistente no banco. Para uma consulta paga ocorrer, também
é necessária a autorização do ambiente `AGENT_EXTERNAL_CALLS_ENABLED=True`, chave
configurada, modelo/preços permitidos, cotas e saldo. A interface não exibe nem edita chaves.
Erros de autenticação/crédito mantêm bloqueio preventivo; após corrigir a causa no
servidor/fornecedor, um superadministrador confirma a correção e usa Reabilitar provedor nas Configurações
do agente, ou a ação equivalente preservada no Django Admin.

## Ciência e privacidade

PDFs privados, nomes de anexos e conteúdo das conversas não aparecem no monitoramento,
nem para superadministradores. O acesso ao download privado continua restrito ao dono.
Os PDFs institucionais da base científica são consultáveis por revisores autorizados.
A aprovação científica registra revisor e data e exige que o trecho exista na página
extraída. Alterar uma fonte invalida suas aprovações; alterar uma regra preserva a versão.
A importação de um artigo nunca equivale à aprovação de suas conclusões.

Mudanças de privilégios, cotas, ciência e finanças ficam em `AgentAudit`; operações
nativas de administração também mantêm o histórico padrão do Django.
