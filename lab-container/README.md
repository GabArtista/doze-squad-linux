# Laboratório descartável em container

Receita ainda não executada: esta sessão não tem Docker, Podman, Compose ou outra engine. Ela descreve build e execução isolados para validação futura por operador. Não representa certificação de isolamento.

## Pré-requisitos

- Engine rootless já instalada e iniciada pelo responsável; Docker Compose v2 ou Podman Compose compatível.
- Imagem base **já disponível localmente e previamente aprovada**, denominada `local/ssh-python-lab:approved`, com Python 3, cliente e servidor OpenSSH, `/run/sshd` adequado e conta UID/GID 10001. O pacote não cria nem obtém essa imagem; sem ela, pare. Não faça pull nem instale pacotes.
- Usuário comum, nunca root, e recursos suficientes para um container de até 256 MiB, 1 CPU e 64 processos.

Confira engine sem alterá-la ou instalar pacotes: `command -v docker`, `docker compose version`, `command -v podman`, `podman compose version`. Rode somente os comandos da engine que já existir. Se indisponível, pare; não use sudo nem instale.

## Plano, revisão e consentimento

1. Leia o Containerfile, Compose e `scripts/ssh_lab.py`. O contexto do build é o repositório Linux, sem mount do host, segredo, socket de engine ou diretório de dados.
2. Execute `docker image inspect local/ssh-python-lab:approved` e registre o ID e proveniência da imagem local. Se não existir, pare. A tag pode mudar; fixe um digest aprovado antes de repetir em outra máquina. Não obtenha imagens pela rede.
3. Revise o plano de build local e execução. Consentimento para build não autoriza a etapa de escrita do laboratório. A execução pede sua frase literal dentro do container antes de gerar chaves e estado temporários.
4. Após verificar a imagem local e aprovar o plano, construa sem rede: `docker build --pull=false --network=none -f lab-container/Containerfile -t local/ssh-squad-lab:reviewed .`. Se a base não estiver disponível localmente, pare; não tente baixar. Podman e Compose alternativos não foram testados.
5. Execute os testes automatizados em container rootless e sem rede: `docker compose -f lab-container/compose.yaml run --rm ssh-lab`. Eles exercitam consentimento recusado e fluxo de SSH/HTTP apenas no loopback do container.
6. Para demonstrar o prompt interativo, após revisar o comando, execute `docker compose -f lab-container/compose.yaml run --rm ssh-lab python3 scripts/ssh_lab.py`. Digite `APLICAR NO LAB SSH LOCAL` para autorizar somente o cenário temporário. Digitar qualquer outra coisa cancela.
7. Observe resultado de aplicação repetida, HTTP saudável, falha sintética, backup e restauração, confirmação pós-restore e limpeza de processo. A saída deve indicar sucesso nesses campos; qualquer falha encerra como erro. Não há aplicação em servidor real.

## Limites e validação necessária

`network_mode: none` remove interfaces de rede externas do container; os testes SSH e HTTP usam loopback dentro dele. A engine ainda controla o host e a proteção depende da configuração rootless e do kernel. O processo de SSH usa conta sem privilégios, chave efêmera e host key pinada para a execução; o protocolo remoto aceita somente operações fixas. O teste demonstra estado sintético e um serviço HTTP local, não instala pacotes de serviço no SO, não valida backup de banco, nem prova segurança do host ou do runtime. O build proposto não faz downloads; a imagem base local deve ser inspecionada e aprovada antes do uso.

Antes de declarar isolamento validado, um operador deve confirmar engine rootless, versão, configuração, imagem/digest, resultado do config-check, teste, limites de rede/capacidades/mounts, processo limpo e remoção do container. Registrar versão e saída sem segredos. Nenhuma engine estava instalada nesta sessão; portanto todos esses itens estão pendentes.
