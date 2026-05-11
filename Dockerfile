FROM postgres:15-bookworm

WORKDIR /app

ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1
ENV DEBUG=True
ENV SECRET_KEY=django-insecure-contract-system-dev-key-12345
ENV ALLOWED_HOSTS=*
ENV DB_NAME=contract_system
ENV DB_USER=postgres
ENV DB_PASSWORD=postgres
ENV DB_HOST=127.0.0.1
ENV DB_PORT=5432
ENV PGDATA=/var/lib/postgresql/data
ENV PATH="/opt/venv/bin:$PATH"

RUN apt-get update && apt-get install -y --no-install-recommends \
    python3 \
    python3-pip \
    python3-venv \
    git \
    ca-certificates \
    && rm -rf /var/lib/apt/lists/*

RUN python3 -m venv /opt/venv

COPY requirements.txt /app/
RUN pip install --no-cache-dir -r requirements.txt

COPY . /app/

RUN chmod +x /app/start.sh
RUN mkdir -p /app/static

RUN chown -R postgres:postgres /var/lib/postgresql /var/run/postgresql

RUN git init && \
    git config user.email "docker@example.com" && \
    git config user.name "Docker Baseline" && \
    git add . && \
    git commit -m "Initial project state"

EXPOSE 8000

CMD ["/app/start.sh"]
