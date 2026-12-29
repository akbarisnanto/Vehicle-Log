FROM python:3.12-alpine
WORKDIR /app
COPY app.py /app/
# Optional: place montserrat.woff2 next to app.py for the bundled font.
COPY montserrat.woff2* /app/
ENV DB_PATH=/data/vehiclelog.db PORT=8090
EXPOSE 8090
CMD ["python3", "/app/app.py"]
