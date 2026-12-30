FROM python:3.13-slim
WORKDIR /studio
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 FORGE_CONTAINER=1
COPY requirements.txt .
RUN pip install --disable-pip-version-check --no-cache-dir -r requirements.txt
COPY *.py *.html *.js *.svg *.css ./
USER 10001:10001
RUN python -m unittest
CMD ["python", "app.py"]
