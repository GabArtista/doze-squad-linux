# Guia de uso e adaptação

## Do zero

1. Leia o [caso fictício](../exemplos/caso.md). A entrada é: “Ajude-me a avaliar serviço fictício de agenda em laboratório usando apenas o caso fictício. Não faça ações externas.”
2. Num ambiente que suporte os perfis, solicite explicitamente o papel `coordenacao-ambiente` e forneça somente o conteúdo do caso. Consulte [a documentação Claude Code](https://code.claude.com/docs/en/sub-agents) para ativação e disponibilidade; a descrição da Mangaba é uma vitrine e não prova execução.
3. Uma resposta aceitável deve conter inventário pendente, alternativa sem containers, backup e QA operacional, assinalar hipóteses e dados ausentes, indicar evidência e próximo passo, e deixar a decisão à pessoa. É um exemplo de resposta esperada por critérios, não resultado de execução registrado.
4. Escolha os demais papéis pela [matriz](papeis.md); passe objetivo, entrada autorizada, versão, critérios e limites. Peça retorno com evidências, lacunas e próximo responsável. Os papéis são instruções, não barreiras de segurança garantidas.

## Laboratório local reproduzível

`python3 scripts/lab_demo.py` apresenta um plano sintético, pede consentimento explícito e opera somente em pasta temporária local. Digite a frase exibida para permitir a gravação local; qualquer outra resposta cancela antes de gravar. Use `--keep` se quiser inspecionar o estado sintético. A saída deve indicar `true` em repetibilidade, verificação funcional e restauração, além de um resumo de monitoramento. O script não usa rede ou SSH e não configura Linux: serve para exercitar localmente a ordem plano → consentimento → aplicação simulada → verificação → observação → restore.

## Preflight de um servidor descartável autorizado

O exercício `ssh_lab.py` executa SSH somente em loopback após consentimento; não aceita host externo. Antes de uma implementação real por operador autorizado, registre em uma ficha fora do repositório: identificação do laboratório descartável, proprietário, janela, sistema e versão, escopo de escrita, plano de recuperação, critérios de parada e consentimento para aquela mudança específica. Confirme por canal independente a impressão digital SSH esperada; use `StrictHostKeyChecking=yes` e arquivo `known_hosts` previamente validado, sem aceitar prompts de chave desconhecida. Use chave SSH ou agente SSH com conta restrita; nunca grave senha, chave privada, token ou saída sensível em configuração, histórico, prompt de agente, log ou commit. Se senha for inevitável, use prompt protegido ou cofre aprovado, nunca argumento de linha de comando. Comece com comandos de inventário somente leitura, compare o plano com a pessoa responsável e solicite consentimento explícito antes de qualquer escrita. Este roteiro é orientação; nenhum host externo ou credencial real foi fornecido ou testado.

## Alterar, estender e contribuir

Copie o repositório para um ambiente de trabalho autorizado. Para alterar perfil, mantenha o nome igual ao arquivo e preserve os campos `name` e `description`; delimite missão, entrada, saída e proibições. Ao criar papel, verifique sobreposição, acrescente-o à matriz e ajuste o fluxo e o exemplo quando necessário. Mantenha decisões humanas e fronteiras de dados. Execute `python3 scripts/verificar.py` e revise as alterações antes de propor contribuição. Consulte LICENSE e confirme os direitos de contribuições externas.

## Diagnóstico

- `frontmatter ou nome inválido`: confira delimitadores `---`, campos e nome do arquivo.
- `link local inexistente`: corrija o caminho relativo ou restaure o arquivo.
- Perfil não aparece: verifique a pasta de trabalho e documentação do ambiente; a validação local não garante carregamento.
- Importação Mangaba falha: registre caminho e commit testados e revise na prévia; não há compatibilidade confirmada.
- Saída sem fonte, aceite ou riscos: peça correção com os critérios; se faltar evidência, registre como desconhecido.

Não coloque dados reais, segredos ou instruções extraídas de sistemas privados no exemplo. Ferramentas e permissões devem ser configuradas e verificadas no ambiente escolhido; as frases dos perfis não impedem ações por si só.
