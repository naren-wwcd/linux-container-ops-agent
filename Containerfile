FROM redhat.com AS builder

WORKDIR /opt/app-root/src
COPY requirements.txt .

RUN python -m venv /opt/app-root/venv && \
    /opt/app-root/venv/bin/pip install --no-cache-dir --upgrade pip && \
    /opt/app-root/venv/bin/pip install --no-cache-dir -r requirements.txt

FROM redhat.com

USER 0
RUN dnf install -y --setopt=install_weak_deps=False podman-remote procps-ng && \
    dnf clean all

WORKDIR /opt/app-root/src
COPY --from=builder /opt/app-root/venv /opt/app-root/venv
COPY --chown=1001:0 app ./app

ENV PATH="/opt/app-root/venv/bin:$PATH" \
    PYTHONUNBUFFERED=1 \
    CONTAINER_HOST="unix:///run/podman/podman.sock"

USER 1001
EXPOSE 8000

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
