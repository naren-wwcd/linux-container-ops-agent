from unittest.mock import patch
import pytest
from app.tools.containers import get_container_logs, list_containers
from app.tools.system import inspect_systemd_unit


@pytest.mark.parametrize(
    "malicious_name",
    [
        "nginx; rm -rf /",
        "$(whoami)",
        "`id`",
        "web && cat /etc/shadow",
        "../etc/passwd",
        "container name with spaces",
        "",
    ],
)
@patch("app.tools.containers.subprocess.run")
def test_get_container_logs_rejects_injection(mock_run, malicious_name):
    result = get_container_logs(malicious_name)
    assert "Validation Error" in result
    mock_run.assert_not_called()


@pytest.mark.parametrize("bad_status", ["running; id", "unknown", "$(ls)"])
@patch("app.tools.containers.subprocess.run")
def test_list_containers_rejects_invalid_status(mock_run, bad_status):
    result = list_containers(bad_status)
    assert "Validation Error" in result
    mock_run.assert_not_called()


@pytest.mark.parametrize(
    "unauthorized_unit",
    [
        "firewalld.service",
        "sshd.service; reboot",
        "systemd-journald.service",
        "../evil.service",
    ],
)
@patch("app.tools.containers.subprocess.run")
def test_inspect_systemd_unit_enforces_allowlist(mock_run, unauthorized_unit):
    result = inspect_systemd_unit(unauthorized_unit)
    assert "Validation Error" in result
    mock_run.assert_not_called()
