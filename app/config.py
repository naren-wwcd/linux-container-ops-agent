import shutil
from typing import Literal
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")
    OPENAI_API_KEY: str
    OPENAI_MODEL: str = "gemini-2.5-flash"
    MAX_AGENT_STEPS: int = 5
    CONTAINER_RUNTIME: Literal["auto", "podman", "docker"] = "auto"
    ALLOWED_SYSTEMD_UNITS: list[str] = [
        "podman.service",
        "docker.service",
        "sshd.service",
        "NetworkManager.service",
    ]

    def resolve_runtime(self) -> str | None:

        if self.CONTAINER_RUNTIME == "auto":
            if shutil.which("podman"):
                return "podman"
            if shutil.which("docker"):
                return "docker"
            else:
                return None

        return self.CONTAINER_RUNTIME if shutil.which(self.CONTAINER_RUNTIME) else None


settings = Settings()
