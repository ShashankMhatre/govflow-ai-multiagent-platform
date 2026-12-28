FROM python:3.12-slim AS runtime
ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1 PIP_NO_CACHE_DIR=1
WORKDIR /app
COPY pyproject.toml .
COPY govflow ./govflow
RUN pip install '.[storage,observability]' && useradd --uid 10001 --create-home govflow && mkdir /data && chown 10001:10001 /data
ARG INSTALL_CLOUD=false
RUN if [ "$INSTALL_CLOUD" = "true" ]; then pip install '.[cloud]'; fi
USER 10001:10001
ENV GOVFLOW_DATABASE_URL=sqlite:////data/govflow.db
EXPOSE 8080
CMD ["uvicorn", "govflow.api:app", "--host", "0.0.0.0", "--port", "8080"]
