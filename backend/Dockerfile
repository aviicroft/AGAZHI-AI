FROM python:3.12-slim
WORKDIR /srv
RUN apt-get update && apt-get install -y --no-install-recommends libatomic1 ca-certificates
COPY requirements.txt .
RUN pip install --no-cache-dir uv==0.14.0 && uv pip install --system --no-cache -r requirements.txt
ENV PLAYWRIGHT_BROWSERS_PATH=/opt/browser
RUN python -m playwright install-deps chromium
RUN python -m playwright install --only-shell chromium
COPY *.py alembic.ini ./
COPY migrations migrations
RUN useradd --create-home agazhi
USER agazhi
CMD ["sh","-ec","python -m alembic upgrade head && python main.py && exec python -m uvicorn main:app --host 0.0.0.0 --no-access-log"]
