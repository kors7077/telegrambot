FROM python:3.11-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Добавляем драйвер PostgreSQL
RUN pip install psycopg2-binary

COPY . .

CMD ["python", "bot.py"]