#!/usr/bin/env python3
"""Optional CrewAI runner. --plan is local-only; --run explicitly invokes the configured LLM."""
import argparse
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parent
ORDER = ('coordenacao-ambiente_task', 'arquitetura-linux_task', 'hardening-defensivo_task', 'containers-opcional_task', 'observabilidade_task', 'backup-recuperacao_task', 'qa-operacional_task')

def load_config():
    try:
        import yaml
    except ImportError as exc:
        raise SystemExit("Instale PyYAML no ambiente CrewAI autorizado.") from exc
    return (yaml.safe_load((ROOT / "config/agents.yaml").read_text(encoding="utf-8")),
            yaml.safe_load((ROOT / "config/tasks.yaml").read_text(encoding="utf-8")))

def build_crew(agents_cfg, tasks_cfg, api, model):
    llm = api.LLM(model=model)
    agents = {key: api.Agent(config=row, llm=llm, tools=[], allow_delegation=False, allow_code_execution=False)
              for key, row in agents_cfg.items()}
    tasks = []
    for row in (tasks_cfg[key] for key in ORDER):
        task_config = {key: value for key, value in row.items() if key != "agent"}
        tasks.append(api.Task(config=task_config, agent=agents[row["agent"]]))
    return api.Crew(agents=list(agents.values()), tasks=tasks, process=api.Process.sequential)

def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--plan", action="store_true", help="exibe contagens sem inicializar CrewAI")
    mode.add_argument("--run", action="store_true", help="após confirmação, executa kickoff no provedor selecionado")
    parser.add_argument("--model", help="identificador explícito do modelo CrewAI (sem chave/segredo)")
    args = parser.parse_args(argv)
    if args.run and not args.model:
        parser.error("--run exige --model com provedor/modelo explicitamente escolhido")
    if args.plan and args.model:
        parser.error("--model só se aplica a --run")
    agents_cfg, tasks_cfg = load_config()
    if set(ORDER) != set(tasks_cfg) or any(row.get("agent") not in agents_cfg for row in tasks_cfg.values()):
        parser.error("Ordem ou agentes incompatíveis com o YAML")
    if args.plan:
        print("Ordem: " + " → ".join(ORDER))
        print(f"Plano local: {len(agents_cfg)} agentes; {len(tasks_cfg)} tarefas. Nenhum provedor chamado.")
        return 0
    print("--run pode transmitir o briefing ao provedor configurado e gerar custos.")
    if input("Digite EXECUTAR CREW AUTORIZADA para continuar: ").strip() != "EXECUTAR CREW AUTORIZADA":
        print("Execução cancelada.")
        return 2
    os.environ["OTEL_SDK_DISABLED"] = "true"
    os.environ["CREWAI_DISABLE_TELEMETRY"] = "true"
    try:
        from crewai import Agent, Crew, Process, Task
    except ImportError as exc:
        raise SystemExit("CrewAI não está instalado neste ambiente autorizado.") from exc
    from crewai import LLM
    api = type("CrewAPI", (), {"Agent": Agent, "Crew": Crew, "LLM": LLM, "Process": Process, "Task": Task})
    crew = build_crew(agents_cfg, tasks_cfg, api, args.model)
    briefing = (ROOT / "fixtures/briefing.txt").read_text(encoding="utf-8")
    print(crew.kickoff(inputs={"briefing": briefing}))
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
