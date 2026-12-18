from subprocess import CompletedProcess
from unittest.mock import patch
from app.tools.containers import get_container_logs, list_containers
from app.tools.system import check_host_resources, inspect_systemd_unit


@patch("app.config.Settings.resolve_runtime", return_value="podman")
@patch("app.tools.containers.subprocess.run")
def test_list_containers_detects_oom_exit(mock_run, _mock_runtime):
    mock_run.return_value = CompletedProcess(
        args=["podman", "ps", "--all", "--filter", "status=exited"],
        returncode=0,
        stdout="CONTAINER ID  IMAGE         STATUS                     NAMES\n9f8e7d6c5b4a  redis:7-alpine  Exited (137) 2 minutes ago  payment-cache\n",
        stderr="",
    )

    output = list_containers(status="exited")
    assert "Exited (137)" in output
    assert "payment-cache" in output
    mock_run.assert_called_once_with(
        ["podman", "ps", "--all", "--filter", "status=exited"],
        shell=False,
        capture_output=True,
        text=True,
        timeout=10,
    )


@patch("app.config.Settings.resolve_runtime", return_value="podman")
@patch("app.tools.containers.subprocess.run")
def test_get_container_logs_returns_crash_traceback(mock_run, _mock_runtime):
    mock_run.return_value = CompletedProcess(
        args=["podman", "logs", "--tail", "25", "payment-cache"],
        returncode=0,
        stdout="2026-12-18T04:15:00Z FATAL: Out of memory allocating 512MB buffer\n",
        stderr="",
    )

    output = get_container_logs("payment-cache", tail=25)
    assert "Out of memory" in output


@patch("app.tools.containers.subprocess.run")
def test_inspect_allowed_systemd_unit(mock_run):
    mock_run.return_value = CompletedProcess(
        args=["systemctl", "status", "podman.service", "--no-pager"],
        returncode=0,
        stdout="● podman.service - Podman API Service\n   Active: active (running)\n",
        stderr="",
    )

    output = inspect_systemd_unit("podman.service")
    assert "active (running)" in output


@patch("app.tools.containers.subprocess.run")
def test_check_host_resources_combines_outputs(mock_run):
    mock_run.side_effect = [
        CompletedProcess(args=["uptime"], returncode=0, stdout="up 14 days, load average: 0.42, 0.38, 0.31", stderr=""),
        CompletedProcess(args=["free", "-m"], returncode=0, stdout="Mem: 7950 total, 6120 used, 1830 free", stderr=""),
        CompletedProcess(args=["df", "-h", "/"], returncode=0, stdout="/dev/sda1 50G 38G 12G 76% /", stderr=""),
    ]

    output = check_host_resources()
    assert "HOST UPTIME & LOAD" in output
    assert "6120 used" in output
    assert "76%" in output
