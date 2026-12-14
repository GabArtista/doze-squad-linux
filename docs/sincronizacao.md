# Sincronização das versões

Cada branch tem uma entrada própria: `claude-code`, `codex`, `crewai` ou `openai`. A branch `main` é espelho de `codex` e existe para preservar URLs e clones. Não abra PR para mesclar formatos. O snapshot anterior `versoes/v0.1.0` fica como registro da edição agregada.

A Mangaba usa exclusivamente a URL da branch `claude-code`, com perfis canônicos em `.claude/agents/`; não importa as outras branches neste fluxo. A detecção na prévia depende da plataforma. O vínculo e publicação do escritório são ações separadas.

Para atualizar: alterar a definição canônica, regenerar ou revisar as adaptações sem carregar dados privados; verificar nomes, contagens, Markdown, planos locais e metadados. Publicar as quatro branches a partir da mesma revisão de origem e avançar `main` para o mesmo commit da `codex` sem reescrever histórico. Testes locais não substituem executar cada runtime nem validar a prévia Mangaba. Preserve os links e rótulos de estado do README.
