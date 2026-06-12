FROM python:3.11-slim

WORKDIR /app

# Install dependencies
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy source
COPY . .

# Create output directories
RUN mkdir -p data/fixed data/broken data/raw

# Default command
CMD ["python", "main.py", "data/broken/sales_v2_type.csv"]
