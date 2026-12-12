#!/usr/bin/env python3
"""Run the reviewed SSH lab inside a minimal, local bubblewrap namespace."""
from __future__ import annotations

import argparse
import json
import os
import socket
import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
SSH_LAB = REPO / "scripts" / "ssh_lab.py"
CONSENT = "AUTORIZAR LAB BWRAP ISOLADO"
APPLY_CONSENT = "APLICAR NO LAB SSH LOCAL"


def ns_id(path: str) -> str:
    return os.readlink(path)


def sandbox_args(bwrap: str, script: Path, passwd_fd: int, group_fd: int,
                 nsswitch_fd: int, host_user: str, host_net: str,
                 host_pid: str) -> list[str]:
    return [
        bwrap,
        "--unshare-user", "--unshare-net", "--unshare-pid",
        "--die-with-parent", "--new-session",
        "--ro-bind", "/usr", "/usr",
        "--tmpfs", "/usr/local",
        "--ro-bind", "/lib", "/lib",
        "--ro-bind", "/lib64", "/lib64",
        "--proc", "/proc", "--dev", "/dev", "--tmpfs", "/tmp",
        "--dir", "/tmp/lab-home",
        "--dir", "/etc", "--file", str(passwd_fd), "/etc/passwd",
        "--file", str(group_fd), "/etc/group",
        "--file", str(nsswitch_fd), "/etc/nsswitch.conf",
        "--dir", "/sandbox",
        "--ro-bind", str(script), "/sandbox/ssh_lab.py",
        "--clearenv",
        "--setenv", "PATH", "/usr/sbin:/usr/bin",
        "--setenv", "HOME", "/tmp/lab-home",
        "--setenv", "TMPDIR", "/tmp",
        "--setenv", "HOST_USER_NS", host_user,
        "--setenv", "HOST_NET_NS", host_net,
        "--setenv", "HOST_PID_NS", host_pid,
        "--chdir", "/tmp",
    ]


PROBE_BODY = r'''
import json, os, socket, pwd
def check_isolation():
    problems = []
    user_ns = os.readlink('/proc/self/ns/user')
    net_ns = os.readlink('/proc/self/ns/net')
    pid_ns = os.readlink('/proc/self/ns/pid')
    user_ns_isolated = user_ns != os.environ['HOST_USER_NS']
    if not user_ns_isolated: problems.append('user namespace herdado')
    if net_ns == os.environ['HOST_NET_NS']: problems.append('network namespace herdado')
    if pid_ns == os.environ['HOST_PID_NS']: problems.append('PID namespace herdado')
    if os.getuid() == 0 or os.geteuid() == 0: problems.append('processo sandbox privilegiado')
    status = open('/proc/self/status', encoding='ascii').read().splitlines()
    caps = {line.split(':', 1)[0]: line.split(':', 1)[1].strip().lower()
            for line in status if ':' in line}
    cap_eff = caps.get('CapEff')
    cap_bnd = caps.get('CapBnd')
    if cap_eff is None or int(cap_eff, 16) != 0:
        problems.append('capacidades efetivas não estão zeradas')
    if cap_bnd is None:
        problems.append('conjunto de capacidades permitidas não pôde ser lido')
    interfaces = sorted(name for _idx, name in socket.if_nameindex())
    if interfaces != ['lo']: problems.append('interfaces inesperadas: ' + repr(interfaces))
    routes4 = open('/proc/net/route', encoding='ascii').read().splitlines()[1:]
    if any(line.split()[0] != 'lo' for line in routes4 if line.split()): problems.append('rota IPv4 não-loopback presente')
    routes6 = open('/proc/net/ipv6_route', encoding='ascii').read().splitlines()
    if any(line.split()[-1] != 'lo' for line in routes6 if line.split()): problems.append('rota IPv6 não-loopback presente')
    if os.path.exists('/home') or os.path.exists('/root'): problems.append('diretório pessoal visível')
    passwd = open('/etc/passwd', encoding='utf8').read().splitlines()
    group = open('/etc/group', encoding='utf8').read().splitlines()
    if len(passwd) != 1 or not passwd[0].startswith('labuser:'): problems.append('passwd não é fixture mínima')
    if len(group) != 1 or not group[0].startswith('labgroup:'): problems.append('group não é fixture mínima')
    try:
        if pwd.getpwuid(os.getuid()).pw_name != 'labuser': problems.append('NSS não resolve usuário fictício')
    except KeyError:
        problems.append('NSS não resolve UID fictício')
    mounts = {}
    for line in open('/proc/self/mountinfo', encoding='utf8'):
        fields = line.split()
        if len(fields) > 6:
            mounts[fields[4]] = (set(fields[5].split(',')), line.split(' - ', 1)[1] if ' - ' in line else '')
    for path in ('/usr', '/lib', '/lib64', '/sandbox/ssh_lab.py'):
        if path not in mounts or 'ro' not in mounts[path][0]:
            problems.append(path + ' não está montado somente leitura')
    tmp_mount = mounts.get('/tmp')
    if not tmp_mount or 'tmpfs' not in tmp_mount[1]: problems.append('/tmp não é tmpfs isolado')
    usr_local_mount = mounts.get('/usr/local')
    if not usr_local_mount or 'tmpfs' not in usr_local_mount[1]: problems.append('/usr/local não está mascarado por tmpfs')
    try:
        usr_local_empty = not os.listdir('/usr/local')
    except OSError:
        usr_local_empty = False
    if not usr_local_empty: problems.append('/usr/local contém conteúdo visível')
    if not os.access('/tmp', os.W_OK): problems.append('/tmp não é gravável')
    try:
        with socket.socket() as sock: sock.bind(('127.0.0.1', 0))
    except OSError as exc: problems.append('loopback local indisponível: ' + str(exc))
    return {'ok': not problems, 'problems': problems, 'uid': os.getuid(),
            'user_namespace': user_ns, 'user_namespace_isolated': user_ns_isolated,
            'cap_eff': cap_eff, 'cap_bnd': cap_bnd,
            'net_namespace': net_ns, 'pid_namespace': pid_ns,
            'interfaces': interfaces, 'home_visible': os.path.exists('/home'),
            'root_home_visible': os.path.exists('/root'),
            'read_only_mounts': [path for path in ('/usr', '/lib', '/lib64', '/sandbox/ssh_lab.py') if path in mounts and 'ro' in mounts[path][0]],
            'tmpfs_tmp': bool(tmp_mount) and 'tmpfs' in tmp_mount[1] if tmp_mount else False,
            'usr_local_masked': bool(usr_local_mount) and 'tmpfs' in usr_local_mount[1] if usr_local_mount else False,
            'usr_local_empty': usr_local_empty}
'''


def fixture_fd(content: str) -> int:
    if not hasattr(os, "memfd_create"):
        raise RuntimeError("memfd_create indisponível; não use arquivo host como alternativa")
    fd = os.memfd_create("bwrap-lab-fixture", flags=0)
    os.write(fd, content.encode("utf-8"))
    os.lseek(fd, 0, os.SEEK_SET)
    return fd


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--preflight-only", action="store_true", help="verifica namespaces sem iniciar SSH nem gravar dados")
    args = parser.parse_args()

    if os.geteuid() == 0:
        print("Recusado: inicie como usuário comum, nunca como root.", file=sys.stderr)
        return 2
    bwrap = "/usr/bin/bwrap"
    if not os.path.isfile(bwrap) or not os.access(bwrap, os.X_OK):
        print("Recusado: bwrap indisponível; não há fallback.", file=sys.stderr)
        return 2
    for path in ("/usr/bin/python3", "/usr/sbin/sshd", "/usr/bin/ssh", "/usr/bin/ssh-keygen", "/lib", "/lib64"):
        if not os.path.exists(path):
            print(f"Recusado: dependência de runtime não encontrada: {path}", file=sys.stderr)
            return 2
    if not SSH_LAB.is_file():
        print("Recusado: script de laboratório revisado ausente.", file=sys.stderr)
        return 2

    host_user = ns_id("/proc/self/ns/user")
    host_net, host_pid = ns_id("/proc/self/ns/net"), ns_id("/proc/self/ns/pid")
    uid, gid = os.getuid(), os.getgid()
    passwd_fd = fixture_fd(f"labuser:x:{uid}:{gid}:Synthetic Lab:/tmp/lab-home:/usr/bin/dash\n")
    group_fd = fixture_fd(f"labgroup:x:{gid}:labuser\n")
    nsswitch_fd = fixture_fd("passwd: files\ngroup: files\nshadow: files\n")
    try:
        base = sandbox_args(bwrap, SSH_LAB, passwd_fd, group_fd, nsswitch_fd,
                            host_user, host_net, host_pid)
        probe_code = PROBE_BODY + "\nreport=check_isolation(); print(json.dumps(report, sort_keys=True)); raise SystemExit(0 if report['ok'] else 5)\n"
        probe_cmd = base + ["--", "/usr/bin/python3", "-I", "-c", probe_code]
        probe = subprocess.run(probe_cmd, pass_fds=(passwd_fd, group_fd, nsswitch_fd), text=True,
                               capture_output=True, timeout=15, check=False,
                               env={"PATH": "/usr/bin:/usr/sbin", "LC_ALL": "C"})
        print("Pré-verificação do isolamento:")
        print(probe.stdout.strip() or probe.stderr.strip())
        try:
            report = json.loads(probe.stdout.strip().splitlines()[-1])
        except (ValueError, IndexError):
            print("Recusado: não foi possível interpretar a prova de isolamento.", file=sys.stderr)
            return 3
        if probe.returncode or not report.get("ok"):
            print("Recusado: isolamento incompleto; SSH e aplicação não foram iniciados.", file=sys.stderr)
            return 3
        if args.preflight_only:
            print("Pré-verificação concluída; nenhum arquivo de serviço foi criado.")
            return 0

        print("Plano separado da autorização de aplicação:")
        print("1. Entrar somente em user/net/PID namespaces novos; /usr e código revisado somente leitura.")
        print("2. Usar passwd/group sintéticos injetados por memfd; HOME e /tmp são tmpfs sem arquivos do host.")
        print("3. Executar apenas o ssh_lab.py revisado, que cria chaves efêmeras e SSH/HTTP em loopback local.")
        print("4. Testar saúde, conteúdo repetido, falha sintética, backup/restauração e limpeza; sem interface ou rota externa.")
        try:
            answer = input(f"Digite exatamente: {CONSENT}\n> ")
        except EOFError:
            answer = ""
        if answer != CONSENT:
            print("Cancelado antes de iniciar o laboratório SSH.")
            return 2
        try:
            apply_answer = input(f"Confirme separadamente a aplicação temporária digitando: {APPLY_CONSENT}\n> ")
        except EOFError:
            apply_answer = ""
        if apply_answer != APPLY_CONSENT:
            print("Cancelado antes de iniciar o laboratório SSH.")
            return 2
        # Revalidate isolation in the exact namespaces that will run the SSH lab.
        # The lab itself asks separately for consent before it writes any state.
        run_code = (PROBE_BODY + "\nreport=check_isolation(); print('Prova no namespace de execução:'); "
                    "print(json.dumps(report, sort_keys=True));\nif not report['ok']: raise SystemExit(3)\n"
                    "import runpy, sys\nsys.argv=['/sandbox/ssh_lab.py']\nrunpy.run_path('/sandbox/ssh_lab.py', run_name='__main__')\n")
        command = base + ["--", "/usr/bin/python3", "-I", "-c", run_code]
        for fd in (passwd_fd, group_fd, nsswitch_fd):
            os.lseek(fd, 0, os.SEEK_SET)
        result = subprocess.run(command, pass_fds=(passwd_fd, group_fd, nsswitch_fd),
                                input=APPLY_CONSENT + "\n", text=True, check=False, timeout=60,
                                env={"PATH": "/usr/bin:/usr/sbin", "LC_ALL": "C"})
        return result.returncode
    except (OSError, subprocess.SubprocessError, RuntimeError) as exc:
        print(f"Recusado: a pré-verificação ou execução isolada falhou: {exc}", file=sys.stderr)
        return 3
    finally:
        os.close(passwd_fd)
        os.close(group_fd)
        os.close(nsswitch_fd)


if __name__ == "__main__":
    raise SystemExit(main())
