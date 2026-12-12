#!/usr/bin/env python3
"""Verificação estática local; não testa importação nem execução de agentes."""
from pathlib import Path
import re, sys
root = Path(__file__).resolve().parent.parent
errors = []
agents = sorted((root / '.claude/agents').glob('*.md'))
if not 1 <= len(agents) <= 20:
    errors.append('esperados de 1 a 20 perfis')
for path in agents:
    text = path.read_text(encoding='utf-8')
    match = re.match(r'^---\nname: ([a-z0-9-]+)\ndescription: ([^\n]+)\ntools: ([A-Za-z, ]+)\n---\n\n(.+)', text, re.S)
    if not match or match.group(1) != path.stem:
        errors.append(f'{path.name}: frontmatter ou nome inválido')
for path in root.rglob('*.md'):
    if '.git' in path.parts:
        continue
    for target in re.findall(r'\]\(([^)#]+)(?:#[^)]*)?\)', path.read_text(encoding='utf-8')):
        if not re.match(r'^(https?://|mailto:)', target) and not (path.parent / target).exists():
            errors.append(f'{path.relative_to(root)}: link local inexistente: {target}')
for error in errors:
    print('ERRO:', error)
print(f'Perfis: {len(agents)}; erros: {len(errors)}')
sys.exit(1 if errors else 0)
