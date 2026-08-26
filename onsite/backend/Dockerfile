FROM python:3.12-slim

WORKDIR /app

# psycopg[binary] trae sus propias librerías, así que no hace falta gcc/libpq-dev.
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

EXPOSE 8010

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8010"]
