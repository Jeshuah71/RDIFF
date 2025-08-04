FROM python:3.10-slim

# Install rdiff-backup and clean up
RUN apt-get update \
 && apt-get install -y rdiff-backup openssh-client \
 && rm -rf /var/lib/apt/lists/*

WORKDIR /app

# Python deps
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy app
COPY ./app /app

EXPOSE 5000
CMD ["python", "main.py"]
