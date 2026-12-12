#!/usr/bin/env python3
"""Demonstra o ciclo em sandbox local descartável; não usa rede nem SSH."""

from __future__ import annotations

import argparse
import json
import shutil
import tempfile
from pathlib import Path

CONSENT = "APLICAR SOMENTE NO LABORATORIAL LOCAL"
DESIRED = {"service": "agenda-demo", "version": "1", "enabled": True}


def run_lab(root: Path) -> dict[str, object]:
    """Cria estado sintético idempotente, verifica, monitora e restaura backup."""
    root.mkdir(parents=True, exist_ok=True)
    state_file = root / "service.json"
    before = json.loads(state_file.read_text()) if state_file.exists() else None
    state_file.write_text(json.dumps(DESIRED, sort_keys=True) + "\n")
    after = json.loads(state_file.read_text())
    first_bytes = state_file.read_bytes()
    state_file.write_text(json.dumps(DESIRED, sort_keys=True) + "\n")
    idempotent = state_file.read_bytes() == first_bytes
    backup = root / "backup.json"
    shutil.copyfile(state_file, backup)
    check = json.loads(state_file.read_text()) == DESIRED
    monitor = {"state_present": state_file.exists(), "service_enabled": after["enabled"]}
    state_file.write_text("{}\n")
    shutil.copyfile(backup, state_file)
    restored = json.loads(state_file.read_text()) == DESIRED
    return {
        "before": before,
        "applied": after,
        "idempotent_second_apply": idempotent,
        "functional_check": check,
        "monitor": monitor,
        "restore_check": restored,
        "sandbox": str(root),
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--consent", action="store_true", help="confirma escritas apenas na pasta temporária descartável")
    parser.add_argument("--keep", action="store_true", help="preserva a pasta temporária para inspeção")
    args = parser.parse_args()
    print("PLANO: gravar estado JSON sintético, conferir, repetir, monitorar e restaurar somente em diretório temporário local.")
    print("NÃO usa SSH, rede, host real, produção, credenciais, containers ou privilégios.")
    if not args.consent:
        answer = input(f"Digite exatamente: {CONSENT}\n> ")
        if answer != CONSENT:
            print("Cancelado antes de qualquer gravação.")
            return 2
    root = Path(tempfile.mkdtemp(prefix="doze-linux-lab-"))
    try:
        result = run_lab(root)
        print(json.dumps(result, indent=2, sort_keys=True))
        ok = all(result[k] for k in ("idempotent_second_apply", "functional_check", "restore_check"))
        return 0 if ok else 1
    finally:
        if args.keep:
            print(f"Sandbox preservado para inspeção: {root}")
        else:
            shutil.rmtree(root, ignore_errors=True)


if __name__ == "__main__":
    raise SystemExit(main())
