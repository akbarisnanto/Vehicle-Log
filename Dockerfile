FROM python:3.12-alpine
WORKDIR /app
COPY app.py /app/
# Optional: place montserrat.woff2 next to app.py for the bundled font.
# Without it the app falls back to system fonts.
COPY montserrat.woff2* /app/
ENV DB_PATH=/data/vehiclelog.db PORT=8090 PYTHONUNBUFFERED=1
EXPOSE 8090
HEALTHCHECK --interval=30s --timeout=5s --start-period=10s --retries=3 \
  CMD python3 -c "import os,urllib.request; urllib.request.urlopen('http://127.0.0.1:%s/login' % os.environ.get('PORT','8090'), timeout=4)" || exit 1
CMD ["python3", "/app/app.py"]
