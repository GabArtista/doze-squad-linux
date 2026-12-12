# Fonte → decisão → verificação

| Fonte | Decisão aplicada | Arquivo e evidência de aceite | Situação |
|---|---|---|---|
| Documentação Claude Code, link em fontes | Perfis Markdown com nome e descrição | `.claude/agents/`; `python3 scripts/verificar.py` confere estrutura local | Fato documentado; importação Mangaba é lacuna |
| Fontes públicas temáticas em fontes | Papéis especializados, critérios e evidências | `fluxo.md`, `papeis.md`, `guia.md` e `exemplos/caso.md` | Aplicação é inferência de projeto; execução não foi testada |
| Contexto local de papéis e handoff | Responsabilidade, limites e revisão por pessoa | `fluxo.md` e perfis | Conceitos reescritos; direitos e licença a revisar |
| Pedido e limites do responsável | Exemplos fictícios e aprovação antes de ação externa | `README.md` e guia | Estrutura inspecionável; plataforma não impõe esses limites automaticamente |

| NIST SP 800-34 | Planejar recuperação e teste isolado | perfil `backup-recuperacao`, `fluxo.md` | Fonte pública; restauração não executada |
| OpenTelemetry observability primer | Escolher métricas, logs e traces conforme utilidade | perfil `observabilidade`, `fluxo.md` | Fonte pública; nenhuma instrumentação instalada |

A verificação estática não comprova qualidade da resposta, funcionamento em runtime, segurança de execução ou importação.
