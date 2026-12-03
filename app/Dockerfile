# Production path: bake the driver into the image, so Pods never download anything at start.
FROM python:3.13.18-alpine
RUN pip install --no-cache-dir pg8000==1.31.6
COPY app.py /app/app.py
USER 10001:10001
EXPOSE 8080
CMD ["python", "/app/app.py"]
