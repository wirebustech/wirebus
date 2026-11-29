# WireBus Energy Systems Engineering Container Appliance
FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    WIREBUS_HOME=/opt/wirebus

# Install core engineering computation & simulation binaries
RUN apt-get update && apt-get install -y --no-install-recommends \
    git \
    ngspice \
    octave \
    ca-certificates \
    && rm -rf /var/lib/apt/lists/*

# Create unprivileged runtime user (Principle of Least Privilege)
RUN useradd --create-home --shell /bin/bash wirebus

WORKDIR /opt/wirebus
COPY VERSION pyproject.toml README.md LICENSE ./
COPY assets ./assets
COPY config ./config
COPY gui ./gui
COPY modules ./modules
COPY examples ./examples
COPY releases ./releases
COPY scripts ./scripts
COPY vendor-drivers ./vendor-drivers
COPY docs ./docs
COPY website ./website

RUN pip install --no-cache-dir --upgrade pip && \
    pip install --no-cache-dir numpy scipy && \
    pip install --no-cache-dir --no-deps . && \
    chown -R wirebus:wirebus /opt/wirebus

USER wirebus

ENTRYPOINT ["python3", "scripts/wirebus_cli.py"]
CMD ["doctor"]
