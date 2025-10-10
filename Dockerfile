FROM python:3.10-slim
WORKDIR /app
COPY . /app
RUN pip install --upgrade pip \
 && pip install -r requirements.txt \
 && pip install git+https://github.com/KurimuzonAkuma/pyrogram.git@v2.1.22#egg=pyrogram
EXPOSE 8080
CMD ["sh", "-c", "python server.py & python bot.py"]
