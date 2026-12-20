FROM python:3.13-slim
WORKDIR /opt/your-warden
RUN useradd --create-home --uid 10001 warden
COPY requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt
COPY . ./
RUN chmod 0555 /opt/your-warden/docker/resource-entrypoint.sh \
 && chown -R warden:warden /opt/your-warden
USER 10001:10001
ENV PYTHONUNBUFFERED=1
