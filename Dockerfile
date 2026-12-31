FROM node:24-bookworm-slim AS frontend
WORKDIR /client
RUN npm install -g pnpm@11.25.0
COPY web/ .
RUN pnpm install --frozen-lockfile && pnpm run build

FROM python:3.12-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt 'psycopg[binary]>=3.2,<4' && useradd --create-home lab
COPY --from=frontend /client/public web/public
COPY nordaxis nordaxis
COPY labs labs
USER lab
EXPOSE 8765
CMD ["uvicorn", "nordaxis.api:create_app", "--factory", "--host", "0.0.0.0", "--port", "8765", "--no-access-log"]
