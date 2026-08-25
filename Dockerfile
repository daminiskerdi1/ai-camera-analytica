FROM python:3.12-slim
WORKDIR /app
COPY . .
EXPOSE 8080
ENV ACA_HOST=0.0.0.0 ACA_PORT=8080
CMD ["python", "-m", "app.server"]

