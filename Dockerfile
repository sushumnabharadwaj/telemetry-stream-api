# ==============================================================================
# STAGE 1: Builder
# ==============================================================================
FROM python:3.11-slim as builder

WORKDIR /build

# Install compiler dependencies for building certain python packages (if any)
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .

# Install dependencies to a local user path
RUN pip install --no-cache-dir --user -r requirements.txt

# ==============================================================================
# STAGE 2: Runner
# ==============================================================================
FROM python:3.11-slim as runner

WORKDIR /app

# Create a non-privileged user and group for running the container securely
RUN groupadd -g 10001 appgroup && \
    useradd -u 10001 -g appgroup -m -s /bin/bash appuser

# Copy installed python dependencies from builder
COPY --from=builder /root/.local /home/appuser/.local

# Copy application files
COPY --chown=appuser:appgroup . /app

# Update environmental paths to locate user-space pip installations
ENV PATH=/home/appuser/.local/bin:$PATH
ENV PYTHONUNBUFFERED=1
ENV ENVIRONMENT=production

# Switch to the non-root user
USER appuser

EXPOSE 8000

# Run uvicorn server
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
