# Servidor e Ambiente Linux · CrewAI · v0.1.0

Para ver o plano, use Python 3 com PyYAML no ambiente autorizado. Na raiz do repositório:

```sh
python3 adapters/crewai/crew_entrypoint.py --plan
```

Esperado: 7 agentes e 7 tarefas, em ordem explícita, sem importar CrewAI e sem chamar provedor. Para executar o ensaio textual, o operador precisa de um ambiente CrewAI compatível e um modelo configurado. O próprio runner pede escolha do modelo e confirmação antes de importar CrewAI ou transmitir o briefing sintético. A execução com provedor não foi validada nesta edição, pode gerar custos e não usa ferramentas de rede, código ou pesquisa nos agentes. O loop não constrói aplicações nem certifica a execução de ações. A telemetria da biblioteca é desativada no runner por configuração; isso não impede o envio intencional da fixture ao provedor escolhido. [Documentação oficial](https://docs.crewai.com/).
