FROM python:3.12-slim

ENV PYTHONUNBUFFERED=1 \
    BOOKING_DB=/data/booking.db \
    PORT=8000

WORKDIR /srv/app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .
RUN mkdir -p /data
VOLUME /data
EXPOSE 8000

# при первом запуске заполняет БД демо-данными, затем стартует сервер
CMD ["sh", "-c", "python seed.py && python run.py"]
