from app.config import settings
from app.tools.containers import _run_command


def check_host_resources() -> str:
    uptime_out = _run_command(["uptime"])
    memory_out = _run_command(["free", "-m"])
    disk_out = _run_command(["df", "-h", "/"])

    return (
        f"=== HOST UPTIME & LOAD ===\n{uptime_out}\n\n"
        f"=== MEMORY USAGE (MB) ===\n{memory_out}\n\n"
        f"=== ROOT DISK USAGE ===\n{disk_out}"
    )


def inspect_systemd_unit(unit_name: str) -> str:
    clean_unit = unit_name.strip()
    if clean_unit not in settings.ALLOWED_SYSTEMD_UNITS:
        return (
            f"Validation Error: Systemd unit '{unit_name}' is not in the allowed list. "
            f"Permitted units: {settings.ALLOWED_SYSTEMD_UNITS}"
        )

    return _run_command(["systemctl", "status", clean_unit, "--no-pager"])
