import re
import subprocess
from app.config import settings

CONTAINER_NAME_PATTERN = re.compile(r"^[a-zA-Z0-9_.-]+$")
ALLOWED_STATUSES = {"all", "running", "exited", "created", "paused"}


def _run_command(cmd: list[str]) -> str:
    try:
        result = subprocess.run(
            cmd,
            shell=False,
            capture_output=True,
            text=True,
            timeout=10,
        )
    except FileNotFoundError:
        return f"Error: Executable '{cmd[0]}' was not found on the host."
    except PermissionError:
        return f"Error: Permission denied when executing '{cmd[0]}'."
    except subprocess.TimeoutExpired:
        return f"Error: Command '{' '.join(cmd)}' timed out after 10 seconds."

    if result.returncode != 0:
        error_msg = result.stderr.strip() or result.stdout.strip()
        return f"Command failed (exit {result.returncode}): {error_msg}"

    return result.stdout.strip() or "Command succeeded with no output."


def list_containers(status: str = "all") -> str:
    clean_status = status.strip().lower()
    if clean_status not in ALLOWED_STATUSES:
        return (
            f"Validation Error: Invalid status '{status}'. "
            f"Allowed values: {sorted(ALLOWED_STATUSES)}"
        )

    runtime = settings.resolve_runtime()
    if not runtime:
        return "Error: No container runtime (podman or docker) is available on this host."

    cmd = [runtime, "ps", "--all"]
    if clean_status != "all":
        cmd.extend(["--filter", f"status={clean_status}"])

    return _run_command(cmd)


def get_container_logs(container_name: str, tail: int = 50) -> str:
    if not container_name or not CONTAINER_NAME_PATTERN.fullmatch(container_name):
        return (
            "Validation Error: Invalid container name. "
            "Only alphanumeric characters, underscores, dots, and hyphens are allowed."
        )

    safe_tail = max(1, min(int(tail), 500))

    runtime = settings.resolve_runtime()
    if not runtime:
        return "Error: No container runtime (podman or docker) is available on this host."

    cmd = [runtime, "logs", "--tail", str(safe_tail), container_name]
    return _run_command(cmd)
