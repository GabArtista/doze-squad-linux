<p align="center"><sub>DOZE TECH &nbsp; / &nbsp; SQUADS ABERTOS</sub></p>
<h1 align="center">Servidor e Ambiente Linux</h1>
<p align="center"><img src="docs/doze-capa.svg" alt="Uma mão sustenta uma esfera de vidro acima das nuvens, sob céu azul." width="100%"></p>
<h2 align="center">Do inventário à recuperação.</h2>
<p align="center"><strong>INVENTÁRIO  &nbsp; → &nbsp;  PREPARAÇÃO  &nbsp; → &nbsp;  RECUPERAÇÃO</strong></p>

Planeje um ambiente autorizado, organize a segurança defensiva e teste recuperação localmente antes de levar qualquer mudança a um servidor real.

**7 perfis de especialistas** · **Exemplos fictícios** · [Licença MIT](LICENSE)

[Começo rápido](#começo-rápido) · [Fluxo](docs/fluxo.md) · [Papéis](docs/papeis.md) · [Perfis Claude Code](.claude/agents/) · [Exemplo](exemplos/caso.md) · [Escolher plataforma](#escolher-plataforma)

## Comece nesta branch

**Claude Code · v0.1.0.** Os 7 perfis oficiais do pacote ficam em [`.claude/agents/`](.claude/agents/). Abra o repositório na raiz do projeto no Claude Code e solicite um perfil com dados fictícios. Para a Mangaba, copie **[https://github.com/GabArtista/doze-squad-linux/tree/claude-code](https://github.com/GabArtista/doze-squad-linux/tree/claude-code)** e confira a lista de 7 perfis antes de publicar. Os perfis não mudaram desde a prévia anterior; a prévia desta branch em si não foi reconfirmada.

## Escolher plataforma

<table aria-label="Escolher plataforma"><tbody>
<tr><td width="50%"><a href="https://github.com/GabArtista/doze-squad-linux/tree/claude-code"><img src="docs/visual/claude.svg" alt="Claude Code: Perfis originais, 07 perfis" width="100%"></a></td><td width="50%"><a href="https://github.com/GabArtista/doze-squad-linux/tree/codex"><img src="docs/visual/codex.svg" alt="Codex: Skills de projeto, v0.1.0" width="100%"></a></td></tr>
<tr><td width="50%"><a href="https://github.com/GabArtista/doze-squad-linux/tree/crewai"><img src="docs/visual/crewai.svg" alt="CrewAI: Plano e configuração, v0.1.0" width="100%"></a></td><td width="50%"><a href="https://github.com/GabArtista/doze-squad-linux/tree/openai"><img src="docs/visual/openai.svg" alt="OpenAI / ChatGPT: Pacote de referência, v0.1.0" width="100%"></a></td></tr>
</tbody></table>

| Plataforma | Branch | Entrada |
|---|---|---|
| Claude Code | [`claude-code`](https://github.com/GabArtista/doze-squad-linux/tree/claude-code) | Perfis Claude Code e link para a Mangaba. |
| Codex | [`codex`](https://github.com/GabArtista/doze-squad-linux/tree/codex) | Skills na raiz do projeto. A `main` espelha esta branch. |
| CrewAI | [`crewai`](https://github.com/GabArtista/doze-squad-linux/tree/crewai) | Configuração, fixture sintética e plano sem provedor. |
| OpenAI / ChatGPT | [`openai`](https://github.com/GabArtista/doze-squad-linux/tree/openai) | Manifesto e skills de referência. Não é uma listagem. |

[Como manter as versões sincronizadas](docs/sincronizacao.md) · [Snapshot anterior](https://github.com/GabArtista/doze-squad-linux/tree/versoes/v0.1.0)

Pacote local para revisão de arquitetura, preparação, segurança defensiva e operação de ambientes. Containers e Kubernetes são opções, não pré-requisitos. Perfis `.claude/agents/` são descrições no formato documental Claude Code; a prévia de importação é separada da execução.

Comece por [fluxo](docs/fluxo.md), [papéis](docs/papeis.md), [fontes](docs/fontes.md) e [exemplo fictício](exemplos/caso.md). Produto recebe o contrato do ambiente e os requisitos operacionais; este pacote assume o desenho e a preparação do ambiente.

Nenhuma configuração altera sistemas por si só. A pessoa responsável autoriza alvos, janela, ferramentas, permissões e custos, aprova mudanças e decide release. Não se acessa produção nesta entrega. Não sondar alvos, explorar vulnerabilidades ou automatizar contenção.

Antes de compartilhar, revisar autoria, licença, histórico e dados; os novos artefatos estão sob licença MIT em LICENSE. Depois de autorização específica do repositório público e destino, conferir na prévia nomes, descrições, caminhos, contagem e commit. Registrar resultado e pedir aprovação específica antes de vincular e publicar. O repositório é público no GitHub; esta documentação não implica uma publicação na Mangaba.

## Começo rápido

Para pessoas de negócio e equipes que desejam organizar o trabalho com agentes. Você precisa de Python 3 para a conferência local; para executar perfis, precisa também de um ambiente compatível e suas permissões. Nada exige credenciais para o exemplo.

1. Leia [o guia de uso](docs/guia.md) e [o caso fictício](exemplos/caso.md).
2. Na pasta deste repositório, execute `python3 scripts/verificar.py`. O resultado esperado informa o número de perfis e `erros: 0`.
3. Use o caso para preencher a entrada e compare a resposta com os critérios no guia. No Claude Code, siga a documentação oficial para iniciar no diretório e solicitar um perfil; a disponibilidade e ferramentas dependem do ambiente. Este teste estático não executa modelos.

Para ver uma demonstração executável somente em sandbox temporário local, rode `python3 scripts/lab_demo.py`. O script apresenta o plano e exige confirmação literal antes de gravar arquivos temporários. Use `--keep` para preservar a pasta sintética após a execução. O fluxo não usa SSH nem prova provisionamento em servidor.

Mapa: `.claude/agents/` contém perfis; `docs/` contém fluxo, papéis, fontes, guia e matriz; `exemplos/` contém um caso fictício; `scripts/` contém a verificação local. A vitrine Mangaba é uma possível apresentação futura, separada da execução no Claude Code.

## Laboratório SSH com serviço local

Em Linux com Python 3, `ssh`, `sshd` e `ssh-keygen`, conta não root e permissão para portas em loopback, execute `python3 scripts/ssh_lab.py`. Confira o plano e digite `APLICAR NO LAB SSH LOCAL` somente se aceitar as alterações temporárias propostas. O exercício gera chaves temporárias, fixa a chave de host, inicia SSH em `127.0.0.1`, provisiona um pequeno serviço HTTP sob a conta atual, repete a aplicação e verifica saúde, falha e recuperação de backup; encerra processos e remove o diretório ao final. Para repetir os testes: `python3 -m unittest discover -s tests -v`.

O SSH termina na própria máquina e não em uma VM isolada. Não instala serviço de sistema, não aceita alvo externo nem prova operação, recuperação ou segurança de servidor real. A simulação de arquivo descrita no guia é um exercício complementar; o laboratório SSH tem requisitos adicionais e pode falhar onde conexões locais forem bloqueadas. Não use credenciais reais.

A receita para executar o cenário em container rootless sem rede no runtime está em [lab-container/README.md](lab-container/README.md). Ela aguarda teste porque nenhuma engine foi encontrada nesta máquina. O build da imagem precisa de acesso autorizado a repositórios e é uma etapa separada; não execute se a política do laboratório não permitir downloads.

## Laboratório local bwrap

Quando não houver engine de container, `scripts/bwrap_lab.py` oferece um exercício em namespaces Linux com user, rede e PID separados. Ele verifica o isolamento antes de pedir autorização; exige uma confirmação para entrar no laboratório e outra para aplicar estado sintético. O exercício só usa loopback e arquivos temporários dentro do tmpfs. Veja [o guia do bwrap](docs/bwrap-lab.md) para pré-requisitos, evidências, limites e diagnóstico. Não é VM nem teste de produção.

Os perfis Claude declaram uma lista mínima de ferramentas no frontmatter. A sessão e o operador precisam configurar permissões efetivas; listas textuais não substituem controles de segurança. Pesquisa online, testes por shell e outras capacidades exigem configuração e autorização explícitas; não foram testadas no Claude Code nesta revisão.

## Outros squads da Doze Tech

- [Desenvolvimento de Produto](https://github.com/GabArtista/dozetech-squad-desenvolvimento-de-produto)
- [Observatório e Tomada de Decisão](https://github.com/GabArtista/doze-squad-observatorio)

## Suporte e contato comercial

Precisa de ajuda com o squad ou quer conversar sobre um projeto com a Doze Tech?

- **Site:** [tech.dozecrew.com](https://tech.dozecrew.com/)
- **GitHub:** [GabArtista](https://github.com/GabArtista)
- **WhatsApp:** [(12) 99716-5911](https://wa.me/5512997165911)
- **E-mail:** [gabrielw.dev@gmail.com](mailto:gabrielw.dev@gmail.com)

Para suporte, inclua o nome do squad e a branch usada. Não envie chaves, senhas ou dados de clientes.
