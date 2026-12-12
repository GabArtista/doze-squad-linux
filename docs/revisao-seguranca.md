# Revisão defensiva de segurança — 12/12/2026

Escopo: revisão estática do isolamento bwrap, SSH e chave de host, helper restrito, subprocessos, ambiente, imagem proposta, permissões e histórico. Nenhum alvo externo ou produção foi acessado.

- **Médio, mitigado:** a prova verificava rede/PID mas não comparava o namespace de usuário. Agora também verifica que o namespace de usuário difere e exige `CapEff` vazio, registrando `CapBnd`.
- **Médio, mitigado:** o SSH independente dependia de `PATH` herdado. Agora usa caminhos de sistema definidos e ambiente mínimo para subprocessos; chave efêmera e host key fixada continuam limitadas ao laboratório local.
- **Médio, residual:** `CapBnd` é observado, mas `CapPrm`, `CapInh` e `CapAmb` não são validados como vazios. Não se afirma impossibilidade de adquirir capacidades no namespace. O sandbox compartilha kernel e parte de `/usr`, `/lib` e `/lib64` em leitura; não equivale a VM. Requer revisão humana antes de expandir uso.
- **Dependências:** Python e OpenSSH e bwrap do host. A receita de container exige imagem base previamente aprovada e não foi executada; sua proveniência e vulnerabilidades são desconhecidas. Não há análise exaustiva de CVEs do sistema.
- **Histórico:** busca heurística de padrões comuns de segredo sem ocorrências; resultado não garante ausência de segredos.
