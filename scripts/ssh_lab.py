#!/usr/bin/env python3
"""Run a bounded SSH provisioning exercise on loopback in a temporary sandbox.

This creates throwaway SSH keys and a temporary sshd configuration, pins the
generated host key, and permits only a fixed JSON operation protocol. It never
connects to a user-supplied host or performs arbitrary remote commands.
"""
from __future__ import annotations

import json
import os
import pwd
import shlex
import signal
import socket
import subprocess
import sys
import tempfile
import time
from pathlib import Path

TOOL_PATHS = {
    "ssh": Path("/usr/bin/ssh"),
    "sshd": Path("/usr/sbin/sshd"),
    "ssh-keygen": Path("/usr/bin/ssh-keygen"),
}


def required_tool(name: str) -> str:
    path = TOOL_PATHS.get(name)
    if path is None or not path.is_file() or not os.access(path, os.X_OK):
        raise RuntimeError(f"Ferramenta necessária ausente: {name}")
    return str(path)


def clean_environment(temp_root: Path) -> dict[str, str]:
    """Do not inherit caller PATH, SSH agent, proxy, or Python environment."""
    return {
        "PATH": "/usr/bin:/usr/sbin",
        "HOME": str(temp_root),
        "TMPDIR": str(temp_root),
        "LC_ALL": "C",
    }


def run(args: list[str], *, input_text: str | None = None, timeout: int = 10,
        temp_root: Path) -> subprocess.CompletedProcess[str]:
    return subprocess.run(args, input=input_text, text=True, capture_output=True,
                          timeout=timeout, check=False, env=clean_environment(temp_root))


def choose_port() -> int:
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        return int(sock.getsockname()[1])


def sshd_quote(value: str) -> str:
    """Quote one sshd_config token, including temporary paths with spaces."""
    return '"' + value.replace("\\", "\\\\").replace('"', '\\"') + '"'


def ssh_option(name: str, value: str) -> str:
    """Format an ssh -o option containing a path with whitespace safely."""
    return f'{name}={sshd_quote(value)}'


def stop_local_service(pid_file: Path, program: Path, timeout: float = 3.0) -> bool:
    """Best-effort local fallback cleanup, restricted to this lab's exact program."""
    if not pid_file.exists():
        return True
    try:
        pid = int(pid_file.read_text(encoding="utf-8").strip())
        stat_path = Path(f"/proc/{pid}/stat")
        if not stat_path.exists():
            pid_file.unlink(missing_ok=True)
            return True
        stat = stat_path.read_text(encoding="utf-8").split()
        if len(stat) > 2 and stat[2] == "Z":
            pid_file.unlink(missing_ok=True)
            return True
        cmdline = Path(f"/proc/{pid}/cmdline").read_bytes().replace(b"\0", b" ").decode(errors="replace")
        if str(program) not in cmdline:
            return False
        os.kill(pid, signal.SIGTERM)
        deadline = time.monotonic() + timeout
        while time.monotonic() < deadline:
            try:
                stat = Path(f"/proc/{pid}/stat").read_text(encoding="utf-8").split()
                if len(stat) > 2 and stat[2] == "Z":
                    pid_file.unlink(missing_ok=True)
                    return True
                os.kill(pid, 0)
            except (ProcessLookupError, FileNotFoundError):
                pid_file.unlink(missing_ok=True)
                return True
            time.sleep(0.05)
        os.kill(pid, signal.SIGKILL)
        for _ in range(20):
            try:
                stat = Path(f"/proc/{pid}/stat").read_text(encoding="utf-8").split()
                if len(stat) > 2 and stat[2] == "Z":
                    pid_file.unlink(missing_ok=True)
                    return True
            except FileNotFoundError:
                pid_file.unlink(missing_ok=True)
                return True
            time.sleep(0.05)
        return False
    except (OSError, ValueError):
        return False


def write_remote_helper(path: Path, state_dir: Path) -> None:
    # This helper is the only command exposed through the lab SSH key.
    code = '''#!/usr/bin/env python3
import json, os, shutil, signal, subprocess, sys, time
from pathlib import Path
from urllib.request import urlopen
from urllib.error import HTTPError
root = Path(sys.argv[1])
state = root / "service.json"
backup = root / "backup.json"
service_program = root / "service.py"
port_file = root / "service.port"
pid_file = root / "service.pid"
desired = {"name": "agenda-lab", "version": 1, "enabled": True}
program = """#!/usr/bin/env python3
import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
root = Path(__file__).resolve().parent
class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path != '/health':
            self.send_error(404)
            return
        try:
            value = json.loads((root / 'service.json').read_text())
            healthy = value.get('name') == 'agenda-lab' and value.get('enabled') is True
        except (OSError, ValueError):
            healthy = False
        body = json.dumps({'status': 'up' if healthy else 'down'}).encode()
        self.send_response(200 if healthy else 503)
        self.send_header('Content-Type', 'application/json')
        self.send_header('Content-Length', str(len(body)))
        self.end_headers()
        self.wfile.write(body)
    def log_message(self, *_args):
        pass
server = ThreadingHTTPServer(('127.0.0.1', 0), Handler)
(root / 'service.port').write_text(str(server.server_address[1]))
server.serve_forever()
"""
def health():
    if not port_file.exists():
        return {"http_status": 0, "state": "down"}
    try:
        response = urlopen('http://127.0.0.1:' + port_file.read_text().strip() + '/health', timeout=2)
    except HTTPError as exc:
        response = exc
    with response:
        return {"http_status": response.status, "state": json.loads(response.read()).get('status')}
request = json.load(sys.stdin)
op = request.get("op")
if op == "apply":
    state.write_text(json.dumps(desired, sort_keys=True) + "\\n")
    service_program.write_text(program)
    service_program.chmod(0o700)
    result = {"applied": json.loads(state.read_text()) == desired, "program_provisioned": service_program.exists()}
elif op == "start_service":
    if pid_file.exists() and port_file.exists():
        try:
            if health()["state"] == "up":
                result = {"started": True, "port": int(port_file.read_text()), "already_running": True}
                print(json.dumps(result, sort_keys=True)); raise SystemExit(0)
        except Exception:
            pass
    port_file.unlink(missing_ok=True)
    process = subprocess.Popen([sys.executable, str(service_program)], stdin=subprocess.DEVNULL,
                               stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                               close_fds=True, start_new_session=True)
    pid_file.write_text(str(process.pid))
    for _ in range(40):
        if process.poll() is not None:
            raise SystemExit("service process exited during startup")
        if port_file.exists():
            try:
                if health()["state"] == "up":
                    result = {"started": True, "port": int(port_file.read_text()), "already_running": False}
                    break
            except Exception:
                pass
        time.sleep(0.1)
    else:
        process.terminate()
        raise SystemExit("service did not become healthy")
elif op == "verify":
    check = health()
    result = {"functional": check["state"] == "up" and check["http_status"] == 200,
              "http_status": check["http_status"], "service": "agenda-lab"}
elif op == "monitor":
    result = health()
elif op == "backup":
    if not state.exists():
        raise SystemExit("service state missing")
    shutil.copyfile(state, backup)
    result = {"backup_created": backup.exists()}
elif op == "corrupt":
    state.write_text("{}\\n")
    result = {"state_changed": json.loads(state.read_text()) != desired}
elif op == "restore":
    if not backup.exists():
        raise SystemExit("backup missing")
    shutil.copyfile(backup, state)
    check = health()
    result = {"restored": json.loads(state.read_text()) == desired,
              "http_recovered": check["state"] == "up" and check["http_status"] == 200}
elif op == "stop_service":
    stopped = False
    if pid_file.exists():
        try:
            pid = int(pid_file.read_text())
            cmdline = Path('/proc/' + str(pid) + '/cmdline').read_bytes().replace(b'\\0', b' ').decode(errors='replace')
            if str(service_program) not in cmdline:
                raise ProcessLookupError()
            os.kill(pid, signal.SIGTERM)
            for _ in range(30):
                try:
                    stat = Path('/proc/' + str(pid) + '/stat').read_text().split()
                    if len(stat) > 2 and stat[2] == 'Z':
                        stopped = True
                        break
                    os.kill(pid, 0)
                except ProcessLookupError:
                    stopped = True
                    break
                time.sleep(0.1)
            else:
                stopped = False
        except (ProcessLookupError, ValueError):
            stopped = True
        if stopped:
            pid_file.unlink(missing_ok=True)
    result = {"stopped": stopped}
else:
    raise SystemExit("unsupported operation")
print(json.dumps(result, sort_keys=True))
'''
    path.write_text(code, encoding="utf-8")
    path.chmod(0o700)


def main() -> int:
    if os.geteuid() == 0:
        print("Recusado: execute como usuário comum, nunca como root.", file=sys.stderr)
        return 2
    if not hasattr(os, "geteuid") or pwd.getpwuid(os.geteuid()).pw_uid == 0:
        print("Recusado: laboratório requer uma conta local sem privilégios.", file=sys.stderr)
        return 2

    try:
        ssh = required_tool("ssh")
        sshd = required_tool("sshd")
        ssh_keygen = required_tool("ssh-keygen")
    except RuntimeError as exc:
        print(str(exc), file=sys.stderr)
        return 2

    print("Plano do laboratório SSH (somente loopback e diretório temporário):")
    print("1. Criar chaves descartáveis e confiar apenas na chave de host gerada para este laboratório.")
    print("2. Iniciar sshd em 127.0.0.1 numa porta alta; autenticar por chave temporária como o usuário local sem privilégios.")
    print("3. Expor somente operações fixas: provisionar serviço HTTP local, verificar, monitorar, backup e restaurar.")
    print("4. Repetir provisionamento para comparar o conteúdo resultante; remover processo, sandbox e sshd ao terminar.")
    print("Sem host externo, senha, sudo, produção, contêiner ou comando remoto arbitrário.")
    answer = input("Digite APLICAR NO LAB SSH LOCAL para prosseguir: ")
    if answer != "APLICAR NO LAB SSH LOCAL":
        print("Cancelado antes de criar arquivos ou iniciar sshd.")
        return 2

    with tempfile.TemporaryDirectory(prefix="linux-ssh-lab-") as temp:
        root = Path(temp)
        root.chmod(0o700)
        host_key = root / "host_key"
        client_key = root / "client_key"
        authorized = root / "authorized_keys"
        known_hosts = root / "known_hosts"
        config = root / "sshd_config"
        log = root / "sshd.log"
        helper = root / "remote_helper.py"
        state = root / "state"
        state.mkdir(mode=0o700)
        write_remote_helper(helper, state)

        for key in (host_key, client_key):
            result = run([ssh_keygen, "-q", "-t", "ed25519", "-N", "", "-f", str(key)], temp_root=root)
            if result.returncode:
                print(result.stderr.strip(), file=sys.stderr)
                return 1
            key.chmod(0o600)

        pubkey = client_key.with_suffix(".pub").read_text(encoding="utf-8").strip()
        forced_command = " ".join(shlex.quote(value) for value in (sys.executable, str(helper), str(state)))
        authorized_option = forced_command.replace("\\", "\\\\").replace('"', '\\"')
        authorized.write_text(f'command="{authorized_option}",restrict {pubkey}\n', encoding="utf-8")
        authorized.chmod(0o600)
        host_pub = run([ssh_keygen, "-y", "-f", str(host_key)], temp_root=root)
        if host_pub.returncode:
            print(host_pub.stderr.strip(), file=sys.stderr)
            return 1
        host_fields = host_pub.stdout.strip().split()
        port = choose_port()
        known_hosts.write_text(f"[127.0.0.1]:{port} {host_fields[0]} {host_fields[1]}\n", encoding="utf-8")
        known_hosts.chmod(0o600)
        fingerprint = run([ssh_keygen, "-lf", str(host_key)], temp_root=root)
        print("Identidade de host fixada para esta execução:", fingerprint.stdout.strip())

        config.write_text("\n".join([
            f"Port {port}", "ListenAddress 127.0.0.1", f"HostKey {sshd_quote(str(host_key))}", f"PidFile {sshd_quote(str(root / 'sshd.pid'))}",
            f"AuthorizedKeysFile {sshd_quote(str(authorized))}", "StrictModes no", "PasswordAuthentication no",
            "KbdInteractiveAuthentication no", "UsePAM no", "PermitRootLogin no", "AllowUsers " + pwd.getpwuid(os.geteuid()).pw_name,
            "PubkeyAuthentication yes", "AuthenticationMethods publickey", "AllowTcpForwarding no", "X11Forwarding no",
            "PermitTTY no", "PermitUserEnvironment no", "LogLevel VERBOSE", "Subsystem sftp internal-sftp",
        ]) + "\n", encoding="utf-8")
        config.chmod(0o600)

        check = run([sshd, "-t", "-f", str(config)], temp_root=root)
        if check.returncode:
            print("sshd não aceitou configuração local:", check.stderr.strip(), file=sys.stderr)
            return 2
        with log.open("w", encoding="utf-8") as log_file:
            daemon = subprocess.Popen([sshd, "-D", "-e", "-f", str(config)], stdout=log_file,
                                      stderr=log_file, text=True, env=clean_environment(root),
                                      close_fds=True, start_new_session=True)
            try:
                for _ in range(30):
                    if daemon.poll() is not None:
                        print("sshd encerrou durante inicialização:", log.read_text(encoding="utf-8"), file=sys.stderr)
                        return 2
                    try:
                        with socket.create_connection(("127.0.0.1", port), timeout=0.2):
                            break
                    except OSError:
                        time.sleep(0.1)
                else:
                    print("sshd não abriu a porta local dentro do prazo.", file=sys.stderr)
                    return 2

                common = [ssh, "-F", "/dev/null", "-p", str(port), "-i", str(client_key), "-o", "IdentitiesOnly=yes", "-o", "BatchMode=yes",
                          "-o", "StrictHostKeyChecking=yes", "-o", ssh_option("UserKnownHostsFile", str(known_hosts)),
                          "-o", "GlobalKnownHostsFile=/dev/null", "-o", "LogLevel=ERROR",
                          f"{pwd.getpwuid(os.geteuid()).pw_name}@127.0.0.1"]

                def operation(op: str) -> dict[str, object]:
                    response = run(common, input_text=json.dumps({"op": op}), timeout=8, temp_root=root)
                    if response.returncode:
                        detail = response.stderr.strip()
                        daemon_log = log.read_text(encoding="utf-8", errors="replace")[-2000:]
                        raise RuntimeError(f"Operação {op} falhou: {detail}; sshd: {daemon_log}")
                    return json.loads(response.stdout)

                service_started = False
                stopped: dict[str, object] = {"stopped": True}
                try:
                    applied = operation("apply")
                    first_state = (state / "service.json").read_bytes()
                    first_program = (state / "service.py").read_bytes()
                    applied_again = operation("apply")
                    same_content_after_second_apply = (first_state == (state / "service.json").read_bytes()
                                                        and first_program == (state / "service.py").read_bytes())
                    started = operation("start_service")
                    service_started = bool(started.get("started"))
                    verified = operation("verify")
                    monitored = operation("monitor")
                    backed_up = operation("backup")
                    corrupted = operation("corrupt")
                    degraded = operation("monitor")
                    restored = operation("restore")
                    recovered = operation("verify")
                finally:
                    if service_started:
                        try:
                            stopped = operation("stop_service")
                        except (RuntimeError, json.JSONDecodeError, subprocess.TimeoutExpired) as exc:
                            stopped = {"stopped": False, "cleanup_error": str(exc)}
                    local_stopped = stop_local_service(state / "service.pid", state / "service.py")
                    port_closed = True
                    if service_started:
                        try:
                            with socket.create_connection(("127.0.0.1", int(started["port"])), timeout=0.2):
                                port_closed = False
                        except OSError:
                            pass
                    stopped = {"stopped": local_stopped and port_closed,
                               "local_cleanup": local_stopped, "port_closed": port_closed}
                print(json.dumps({"host_key_pinned": True, "user_uid": os.geteuid(), "apply": applied,
                                  "second_apply": applied_again, "same_content_after_second_apply": same_content_after_second_apply, "verify": verified,
                                  "service": started, "monitor": monitored, "backup": backed_up,
                                  "synthetic_failure": {"change": corrupted, "monitor": degraded},
                                  "restore": restored, "post_restore_verify": recovered, "process_cleanup": stopped}, indent=2, sort_keys=True))
                if not (applied.get("applied") and applied.get("program_provisioned") and applied_again.get("applied") and same_content_after_second_apply
                        and started.get("started") and verified.get("functional") and monitored.get("state") == "up"
                        and backed_up.get("backup_created") and corrupted.get("state_changed") and degraded.get("state") == "down"
                        and restored.get("restored") and restored.get("http_recovered") and recovered.get("functional")
                        and stopped.get("stopped")):
                    return 1
                return 0
            except (RuntimeError, json.JSONDecodeError, subprocess.TimeoutExpired) as exc:
                print(f"Falha no laboratório: {exc}", file=sys.stderr)
                return 1
            finally:
                daemon.terminate()
                try:
                    daemon.wait(timeout=3)
                except subprocess.TimeoutExpired:
                    daemon.kill()
                    daemon.wait(timeout=3)


if __name__ == "__main__":
    raise SystemExit(main())
