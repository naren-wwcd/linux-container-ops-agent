import asyncio
from typing import Any, Callable
from google.genai import types
from app.tools.containers import get_container_logs, list_containers
from app.tools.system import check_host_resources, inspect_systemd_unit

TOOL_FUNCTIONS: dict[str, Callable[..., str]] = {
    "list_containers": list_containers,
    "get_container_logs": get_container_logs,
    "check_host_resources": check_host_resources,
    "inspect_systemd_unit": inspect_systemd_unit,
}

TOOLS = [
    types.Tool(
        function_declarations=[
            types.FunctionDeclaration(
                name="list_containers",
                description="List containers on the host using Podman or Docker, optionally filtered by status.",
                parameters=types.Schema(
                    type=types.Type.OBJECT,
                    properties={
                        "status": types.Schema(
                            type=types.Type.STRING,
                            description="Filter by status: 'all', 'running', 'exited', 'created', or 'paused'. Defaults to 'all'.",
                        ),
                    },
                ),
            ),
            types.FunctionDeclaration(
                name="get_container_logs",
                description="Fetch recent stdout/stderr logs from a specific container.",
                parameters=types.Schema(
                    type=types.Type.OBJECT,
                    properties={
                        "container_name": types.Schema(
                            type=types.Type.STRING,
                            description="Exact name or ID of the container (alphanumeric, dots, underscores, hyphens only).",
                        ),
                        "tail": types.Schema(
                            type=types.Type.INTEGER,
                            description="Number of trailing log lines to retrieve (1 to 500). Defaults to 50.",
                        ),
                    },
                    required=["container_name"],
                ),
            ),
            types.FunctionDeclaration(
                name="check_host_resources",
                description="Check host CPU load average, uptime, memory/swap usage, and root disk space.",
                parameters=types.Schema(
                    type=types.Type.OBJECT,
                    properties={},
                ),
            ),
            types.FunctionDeclaration(
                name="inspect_systemd_unit",
                description="Inspect the systemd service status for an allowlisted critical host daemon.",
                parameters=types.Schema(
                    type=types.Type.OBJECT,
                    properties={
                        "unit_name": types.Schema(
                            type=types.Type.STRING,
                            description="Systemd unit name (e.g., 'podman.service', 'docker.service', 'sshd.service', 'NetworkManager.service').",
                        ),
                    },
                    required=["unit_name"],
                ),
            ),
        ]
    )
]


async def execute_tool(name: str, args: dict[str, Any]) -> str:
    func = TOOL_FUNCTIONS.get(name)
    if not func:
        return f"Error: Unknown tool '{name}'."

    try:
        return await asyncio.to_thread(func, **args)
    except TypeError as exc:
        return f"Validation Error: Invalid arguments for '{name}': {exc}"
    except Exception as exc:
        return f"Error executing '{name}': {exc}"
