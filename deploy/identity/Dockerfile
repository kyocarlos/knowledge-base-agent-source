# 獨立登入服務；只含 km_identity，不含 KM 的檢索、模型或文件。
FROM python:3.12-slim
WORKDIR /app
COPY deploy/identity/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY app/__init__.py app/identity_main.py ./app/
COPY km_identity/ ./km_identity/
RUN useradd --uid 10001 --no-create-home identity && mkdir /keys && chown identity /keys && chmod 700 /keys
USER identity
ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1
CMD ["uvicorn", "app.identity_main:app", "--host", "0.0.0.0", "--port", "8000"]
