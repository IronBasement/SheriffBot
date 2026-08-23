FROM python:3.12-slim

WORKDIR /app

COPY requirements.txt  .
RUN pip install --no-cache-dir -r requirements.txt
COPY config.py spotify_utils.py twitch_utils.py discord_utils.py config.json sheriff.py .

CMD ["python","-u","sheriff.py"]
