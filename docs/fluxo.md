# Fluxo e governança

| Etapa | Entrada → saída | Responsabilidade e decisão |
|---|---|---|
| Descoberta | Responsável, serviço, ambiente, ativos, versões, dados, rede e restrições → inventário com lacunas | Coordenação; pessoa valida escopo |
| Arquitetura | Requisitos de produto e operação → alternativas, topologia, dependências e custo | Arquitetura; pessoa escolhe; containers são opcionais |
| Planejamento | Baseline → controles, mudanças, pré-condições, janela, riscos, verificação e reversão | Linux, segurança e recuperação; pessoa autoriza execução específica |
| Laboratório | Cenário sintético → teste local, resultados e limitações | Responsável técnico; QA revê independentemente |
| Operação proposta | Sinais, metas e cobertura → métricas, logs, traces quando úteis, alertas, encaminhamento e runbooks | Observabilidade; responsável define metas e custos |
| Recuperação | Dados e requisitos → plano de backup, retenção, restore isolado, RPO/RTO propostos | Recuperação; não afirmar restore sem evidência |
| Release e revisão | Versão, riscos, evidência, plano de reversão → recomendação | QA independente; pessoa decide release e autorização de execução |

## Smoke após release: plano, não execução

Definir previamente ambiente e alvo precisos, responsável, janela, permissão, operações somente leitura e não invasivas, limites de frequência, evidências sanitizadas e condição de parada. Conferir sinais disponíveis e uma jornada explicitamente autorizada sem carga ou alteração de dados. Parar ao encontrar erro, efeito inesperado, alvo divergente ou autorização ausente; comunicar o responsável. Planejar rollback com dono, pré-condições e evidência, sem executá-lo automaticamente. Nesta entrega nenhum alvo real é acessado ou testado.

Acompanhamento contínuo depende de infraestrutura e configuração aprovadas; esta documentação não cria monitoramento. Dados ausentes significam estado desconhecido. Contenção automatizada está fora do escopo.

## Demonstração implementada

`scripts/lab_demo.py` implementa a sequência local plano → consentimento → estado desejado → segunda aplicação idempotente → verificação funcional → sinal sintético → restauração. Opera numa pasta temporária, apaga-a ao terminar por padrão e pode preservá-la com `--keep`. Esta evidência simula propriedades do fluxo; não prova configuração Linux, acesso SSH, monitoramento real ou recuperação de servidor.
