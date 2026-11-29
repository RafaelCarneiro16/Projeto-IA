# Especificação consolidada — ELEVA, 28/11/2026

Pedido mais recente: [ajustes do perfil e nova agenda](AJUSTES_PERFIL_E_NOVA_AGENDA.md).
Autoriza finalizar os ajustes e prosseguir automaticamente para toda a agenda;
aguardar aprovação somente depois da entrega completa. Os pontos abaixo são históricos.

Pedido atual: [Perfil progressivo e agenda](PERFIL_PROGRESSIVO_E_AGENDA.md).
Executar **somente a Etapa 1 desse novo pedido**; a nova Etapa 2 depende de aprovação
explícita posterior. As autorizações descritas abaixo pertencem às entregas anteriores.

O usuário autorizou a Etapa 2 após as correções da página Início em 28/11/2026.
Diretrizes fornecidas pelo usuário. As complementares prevalecem em conflitos.
As duas cópias abaixo preservam integralmente os anexos recebidos:

- [Interpretação inteligente de materiais](INTERPRETACAO_MATERIAIS.md).
- [Etapas de aprovação e monitoramento administrativo](ETAPAS_E_MONITORAMENTO.md).

## Ordem obrigatória

1. **Etapa 1:** somente redesign visual do assistente. Navegação global compacta,
   histórico lateral, conversa inspirada no ChatGPT, novo compositor, ferramentas,
   anexos, rolagem, responsividade, temas e testes. Disponibilizar localmente e
   interromper o trabalho para aprovação explícita. Corrigir o redesign quando solicitado.
2. **Etapa 2:** somente depois da aprovação 1, evoluir a inteligência, base científica,
   interpretação pedagógica, calibração, administração, tokens, otimização e validação.
   Ao concluir, disponibilizar para aprovação 2.

Não pedir aprovação para decisões técnicas simples. Agrupar revisões científicas,
avaliações humanas e autorizações financeiras indispensáveis. Reutilizar componentes
funcionais. Manter [o checkpoint](../AGENT_PROGRESS.md) atualizado.

## Complemento administrativo (Etapa 2 autorizada em 28/11/2026)

- Painel próprio integrado em `/administracao/`, preservando o Django Admin.
- Três níveis: usuário comum, administrador e superadministrador. Reutilizar grupos,
  permissões e autenticação do Django; proteger todas as rotas e ações no backend.
- Mostrar “Administração” na barra principal somente a contas autorizadas.
- Listar/pesquisar usuários, consultar conta e permissões, promover/revogar acesso
  administrativo, ativar/desativar contas conforme as regras existentes, configurar
  cotas individuais e consultar tokens, custos e interações por usuário.
- **Somente superadministradores** podem conceder/revogar privilégios administrativos,
  modificar orçamento global e habilitar chamadas pagas.
- Impedir elevação indevida e remoção/desativação acidental do último superadministrador,
  inclusive em operações concorrentes. Auditar as alterações administrativas.
- Preservar `createsuperuser`. Documentar promoção segura de uma conta existente a
  superadministrador; não introduzir credenciais fixas.
- Módulos: visão geral; usuários e permissões; consumo de tokens; histórico de interações;
  controle financeiro; base científica; configurações do agente; processamento documental;
  auditoria. Usar dados reais e a infraestrutura existente, com estados vazios adequados.
- Preservar privacidade de conversas, documentos e informações pessoais. Não expor chaves.
- Usar identidade New Horizon e temas modulares. Documentar URL, primeiro superadministrador
  e gestão de permissões ao entregar a Etapa 2.
- Não ampliar o orçamento financeiro automaticamente. Novos testes pagos seguem a
  autorização exigida nas diretrizes, com pendências agrupadas para o responsável.

## Critério de conclusão

Comprovar a execução técnica separadamente da eficácia pedagógica. Testes sintéticos
de interface não comprovam interpretação de materiais reais nem qualidade científica.
A Etapa 1 não autoriza novos módulos administrativos, mudanças no agente ou experimentos pagos.
