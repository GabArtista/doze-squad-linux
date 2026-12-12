# Laboratório descartável com bwrap

Este exercício demonstra o SSH/HTTP sintético em namespaces Linux no próprio computador. Ele não instala ferramentas, chama `sudo`, lê diretórios pessoais nem acessa rede externa. Não equivale a uma VM, container engine, servidor isolado ou teste de produção.

## Pré-requisitos e execução

Use Linux com `bwrap` (bubblewrap), Python 3 e os binários `ssh`, `sshd`, `ssh-keygen` em `/usr`, `/lib` e `/lib64` acessíveis somente para leitura. O usuário deve ser comum, nunca root. O ambiente precisa permitir user, PID e network namespaces e loopback local. O pacote não tenta instalar ou contornar restrições.

1. Confira a receita revisada e as dependências. Não execute se o código mudou sem nova revisão.
2. Rode `python3 scripts/bwrap_lab.py --preflight-only`. Isso não cria estado do serviço: verifica namespaces user/network/PID distintos, UID não privilegiado, `CapEff` zerado, `CapBnd` reportado, interfaces, rotas IPv4/IPv6, usuário fictício, diretórios pessoais ausentes, montagens somente leitura e `/tmp` como tmpfs.
3. Rode `python3 scripts/bwrap_lab.py`. Leia o plano. Digite `AUTORIZAR LAB BWRAP ISOLADO` para autorizar a entrada no sandbox; depois digite `APLICAR NO LAB SSH LOCAL` para autorizar separadamente a aplicação temporária. Qualquer recusa encerra sem iniciar o serviço.
4. A saída registra fingerprint SSH efêmera, aplicação repetida, saúde HTTP, falha sintética, cópia/restauração do estado e confirmação de serviço saudável e processo encerrado.

A execução visível da demo interativa pode receber os dois textos de autorização pelo stdin, em linhas separadas, para automatização de teste. Não use credenciais nesse exercício.

## O que a barreira verifica

`bwrap_lab.py` cria os namespaces user, network e PID; monta `/usr`, `/lib` e `/lib64` em leitura e mascara `/usr/local` com tmpfs vazio; também monta os dispositivos mínimos, `/proc` novo, tmpfs em `/tmp` e o script SSH revisado como arquivo somente leitura e as fixtures `/etc/passwd`, `/etc/group` e NSS fornecidas por memfd. A sessão de laboratório recebe ambiente limpo (`PATH`, `HOME`, `TMPDIR` e identificadores de namespace). Ela verifica que namespaces user/network/PID são distintos, UID não é root, `CapEff` é zero, interfaces/rotas limitam-se a loopback e diretórios pessoais não existem. O campo `CapBnd` é lido e reportado; pode refletir o conjunto herdado do host mesmo com `CapEff` zerado, e não é alegado como vazio. A mesma prova é repetida dentro do processo que executa o exercício; se qualquer condição falhar, não inicia o SSH.

O modo SSH executado diretamente também escolhe apenas `/usr/bin/ssh`, `/usr/sbin/sshd` e `/usr/bin/ssh-keygen`, sem consultar o `PATH` do chamador. Seus subprocessos recebem ambiente mínimo, sem agente SSH, variáveis de proxy, `PYTHONPATH` ou configurações herdadas.

Somente o namespace escreve em seus diretórios temporários. Chaves SSH, configuração, serviço e backup ficam nesse tmpfs e desaparecem ao sair. O serviço escuta apenas em `127.0.0.1`; a chave autoriza operações fixas do helper, não comandos arbitrários.

## Limites

O código do runtime em `/usr` e bibliotecas em `/lib` e `/lib64` vêm do host, porém são montados em modo somente leitura. `/usr/local` do host fica oculto por tmpfs vazio, verificado em cada preflight. O kernel e a implementação bwrap também são do host. Os namespaces e a raiz mínima reduzem a exposição, mas não são uma VM e não provam isolamento contra falhas do kernel/bwrap. O SSH usa a mesma identidade numérica do usuário iniciador dentro do sandbox, mapeada para uma conta fictícia pelo `passwd` sintético; essa conta não é provisionada no host. A restauração copia um JSON de laboratório e verifica o serviço sintético, não restaura banco de dados ou sistema real.

`CapBnd` é sempre obtido do `/proc/self/status` e impresso como hexadecimal. A barreira exige `CapEff` igual a zero, mas não exige que `CapBnd` seja zero sem medi-lo: valores efetivos e permitidos descrevem conjuntos distintos. No ensaio desta sessão, ambos foram observados como `0000000000000000`; esse resultado é específico ao ambiente e deve ser conferido novamente em cada execução.

Se bwrap falhar ao criar namespaces, resolver identidade, montar paths ou abrir loopback, a execução retorna erro e não tenta fallback. Nesta sessão, a política de execução padrão bloqueou a configuração de loopback (`NETLINK_ROUTE: Operation not permitted`); a verificação e os testes só passaram ao autorizar o ensaio local restrito. Isso é específico ao confinamento do Codex e não deve ser resolvido instalando, usando sudo ou acessando outro host.

## Evidência desta execução

Em 12/12/2026, o ensaio executado com namespaces locais autorizados passou em `python3 -m unittest discover -s tests -p 'test_bwrap_lab.py' -v` (3 testes) e `python3 -m unittest discover -s tests -p 'test_ssh_lab.py' -v` (3 testes). Cobrem prova sem gravação, recusa de consentimento, ciclo SSH/HTTP com restauração e limpeza, e isolamento do ambiente SSH frente a PATH/variáveis hostis. O pré-teste explícito reportou UID comum 1000, namespaces user/PID/rede distintos, `CapEff=0`, `CapBnd=0` medido nesta execução, interfaces `["lo"]`, `/home` e `/root` ausentes, `/usr`, `/lib`, `/lib64` e script em leitura, `/usr/local` mascarado e vazio, `/tmp` tmpfs. Isso comprova apenas este sandbox e esta versão do host.

**Capacidades:** a prova exige `CapEff` vazio e registra `CapBnd`, mas não valida `CapPrm`, `CapInh` ou `CapAmb` como vazios. Não afirmar que o processo não possa adquirir capacidades dentro do namespace; o sandbox compartilha o kernel e não é fronteira equivalente a VM.
