FROM python:3.12-slim AS builder
ENV PYTHONDONTWRITEBYTECODE=1 OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1
WORKDIR /src
COPY hosted/requirements.txt hosted/
RUN pip install --no-cache-dir numpy pandas scipy scikit-learn -r hosted/requirements.txt
COPY retail.py check_catalog.py prepare_catalog.py ./
COPY demo/ demo/
COPY hosted/main.py hosted/vercel.json hosted/
RUN --mount=type=secret,id=transactions,required=true \
    python prepare_catalog.py /run/secrets/transactions && python check_catalog.py /run/secrets/transactions
FROM scratch AS artifact
COPY --from=builder /src/hosted/ /hosted/
FROM python:3.12-slim
WORKDIR /app
COPY hosted/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY --from=builder /src/hosted/ /app/
USER 10001:10001
ENV PYTHONDONTWRITEBYTECODE=1
EXPOSE 8000
HEALTHCHECK --interval=5s --timeout=5s CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/api/health')"
CMD ["uvicorn","main:app","--host","0.0.0.0","--port","8000"]
