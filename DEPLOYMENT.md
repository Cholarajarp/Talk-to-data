# 🚀 Deployment Guide - Talk to Data

This guide covers various deployment options for production environments.

---

## Table of Contents

1. [Local Development](#local-development)
2. [Docker Deployment](#docker-deployment)
3. [Cloud Deployment](#cloud-deployment)
4. [Kubernetes](#kubernetes)
5. [Security Best Practices](#security-best-practices)
6. [Performance Tuning](#performance-tuning)

---

## 1. Local Development

### Quick Setup

```powershell
# Install dependencies
pip install -r requirements.txt

# Create .env from example
cp .env.example .env

# Edit .env and add your API key
# GEMINI_API_KEY=your-key-here

# Run the application
python run.py
```

Access at http://localhost:8000

---

## 2. Docker Deployment

### Single Container

```bash
# Build image
docker build -t talk-to-data:latest .

# Run with environment variables
docker run -d \
  --name talk-to-data \
  -p 8000:8000 \
  -e LLM_PROVIDER=gemini \
  -e GEMINI_API_KEY=your-key-here \
  -v talk-to-data-db:/app/database \
  -v talk-to-data-logs:/app/logs \
  --restart unless-stopped \
  talk-to-data:latest
```

### Docker Compose (Recommended)

```bash
# Start all services
docker-compose up -d

# View logs
docker-compose logs -f app

# Scale application
docker-compose up -d --scale app=3

# Stop services
docker-compose down
```

**docker-compose.yml with PostgreSQL:**

```yaml
version: '3.8'

services:
  postgres:
    image: postgres:15-alpine
    environment:
      POSTGRES_DB: analytics_db
      POSTGRES_USER: analytics_user
      POSTGRES_PASSWORD: ${DB_PASSWORD}
    volumes:
      - postgres_data:/var/lib/postgresql/data
    restart: unless-stopped

  app:
    build: .
    depends_on:
      - postgres
    environment:
      DATABASE_TYPE: postgresql
      DATABASE_URL: postgresql://analytics_user:${DB_PASSWORD}@postgres:5432/analytics_db
      GEMINI_API_KEY: ${GEMINI_API_KEY}
    ports:
      - "8000:8000"
    volumes:
      - ./logs:/app/logs
    restart: unless-stopped

volumes:
  postgres_data:
```

---

## 3. Cloud Deployment

### AWS Elastic Beanstalk

```bash
# Install EB CLI
pip install awsebcli

# Initialize application
eb init -p python-3.11 talk-to-data

# Create environment
eb create talk-to-data-prod

# Set environment variables
eb setenv GEMINI_API_KEY=your-key-here

# Deploy
eb deploy

# Open application
eb open
```

### Google Cloud Run

```bash
# Build and push to Container Registry
gcloud builds submit --tag gcr.io/PROJECT_ID/talk-to-data

# Deploy to Cloud Run
gcloud run deploy talk-to-data \
  --image gcr.io/PROJECT_ID/talk-to-data \
  --platform managed \
  --region us-central1 \
  --allow-unauthenticated \
  --set-env-vars GEMINI_API_KEY=your-key-here
```

### Azure Container Instances

```bash
# Create resource group
az group create --name talk-to-data-rg --location eastus

# Create container
az container create \
  --resource-group talk-to-data-rg \
  --name talk-to-data \
  --image your-registry/talk-to-data:latest \
  --dns-name-label talk-to-data \
  --ports 8000 \
  --environment-variables \
    GEMINI_API_KEY=your-key-here \
    API_HOST=0.0.0.0
```

### Heroku

```bash
# Login to Heroku
heroku login

# Create application
heroku create talk-to-data

# Set environment variables
heroku config:set GEMINI_API_KEY=your-key-here

# Deploy
git push heroku main

# Open application
heroku open
```

---

## 4. Kubernetes

### Deployment Configuration

**deployment.yaml:**

```yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: talk-to-data
spec:
  replicas: 3
  selector:
    matchLabels:
      app: talk-to-data
  template:
    metadata:
      labels:
        app: talk-to-data
    spec:
      containers:
      - name: talk-to-data
        image: your-registry/talk-to-data:latest
        ports:
        - containerPort: 8000
        env:
        - name: GEMINI_API_KEY
          valueFrom:
            secretKeyRef:
              name: talk-to-data-secrets
              key: gemini-api-key
        - name: DATABASE_URL
          valueFrom:
            secretKeyRef:
              name: talk-to-data-secrets
              key: database-url
        resources:
          requests:
            memory: "256Mi"
            cpu: "250m"
          limits:
            memory: "512Mi"
            cpu: "500m"
        livenessProbe:
          httpGet:
            path: /health
            port: 8000
          initialDelaySeconds: 30
          periodSeconds: 10
        readinessProbe:
          httpGet:
            path: /health
            port: 8000
          initialDelaySeconds: 5
          periodSeconds: 5
---
apiVersion: v1
kind: Service
metadata:
  name: talk-to-data
spec:
  selector:
    app: talk-to-data
  ports:
  - protocol: TCP
    port: 80
    targetPort: 8000
  type: LoadBalancer
```

**Deploy to Kubernetes:**

```bash
# Create secrets
kubectl create secret generic talk-to-data-secrets \
  --from-literal=gemini-api-key=your-key-here \
  --from-literal=database-url=your-db-url

# Apply deployment
kubectl apply -f deployment.yaml

# Check status
kubectl get pods
kubectl get services

# View logs
kubectl logs -f deployment/talk-to-data
```

---

## 5. Security Best Practices

### Environment Variables

```bash
# Never commit API keys to version control
# Use environment-specific .env files

# Production .env
LLM_PROVIDER=gemini
GEMINI_API_KEY=production-key-here
ENABLE_AUTH=true
API_KEY=secure-random-key-here
DATABASE_URL=encrypted-connection-string
```

### API Authentication

```python
# Enable authentication in production
ENABLE_AUTH=true
API_KEY=your-secure-key-here

# Generate secure key
python -c "import secrets; print(secrets.token_urlsafe(32))"
```

### HTTPS/TLS

```bash
# Use reverse proxy (Nginx) with SSL
server {
    listen 443 ssl http2;
    server_name talk-to-data.yourdomain.com;

    ssl_certificate /etc/ssl/certs/cert.pem;
    ssl_certificate_key /etc/ssl/private/key.pem;

    location / {
        proxy_pass http://localhost:8000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
    }
}
```

### Database Security

```bash
# Use encrypted connections
DATABASE_URL=postgresql://user:pass@host:5432/db?sslmode=require

# Restrict database user permissions
GRANT SELECT, INSERT, UPDATE ON ALL TABLES TO analytics_user;

# Regular backups
pg_dump -U postgres analytics_db > backup_$(date +%Y%m%d).sql
```

---

## 6. Performance Tuning

### Caching

```python
# Enable query caching
ENABLE_QUERY_CACHE=true
CACHE_TTL_SECONDS=3600

# Use Redis for distributed caching (optional)
REDIS_URL=redis://localhost:6379/0
```

### Database Optimization

```sql
-- Add indexes for common queries
CREATE INDEX idx_orders_date ON orders(order_date);
CREATE INDEX idx_customers_city ON customers(city);
CREATE INDEX idx_products_category ON products(category);

-- Analyze query performance
EXPLAIN ANALYZE SELECT ...;
```

### Load Balancing

```bash
# Nginx load balancer configuration
upstream talk_to_data_backend {
    least_conn;
    server app1:8000;
    server app2:8000;
    server app3:8000;
}

server {
    listen 80;
    location / {
        proxy_pass http://talk_to_data_backend;
    }
}
```

### Rate Limiting

```python
# Adjust based on traffic
RATE_LIMIT_PER_MINUTE=100

# Use Redis for distributed rate limiting
# Implement with redis-py and slowapi
```

---

## Health Checks & Monitoring

### Application Health

```bash
# Health check endpoint
curl http://localhost:8000/health

# Metrics endpoint
curl http://localhost:8000/api/metrics
```

### Logging

```python
# Configure log aggregation
LOG_LEVEL=INFO
ENABLE_FILE_LOGGING=true

# Logs location
logs/app_YYYY-MM-DD.log
logs/error_YYYY-MM-DD.log
logs/access_YYYY-MM-DD.log
```

### External Monitoring

```bash
# Sentry for error tracking
SENTRY_DSN=https://your-sentry-dsn

# Prometheus metrics (optional)
pip install prometheus-fastapi-instrumentator
```

---

## Backup & Recovery

### Database Backups

```bash
# SQLite backup
cp database/analytics.db backups/analytics_$(date +%Y%m%d).db

# PostgreSQL backup
pg_dump -U postgres analytics_db > backup.sql

# Restore
psql -U postgres analytics_db < backup.sql
```

### Automated Backups

```bash
# Cron job for daily backups
0 2 * * * /path/to/backup_script.sh
```

---

## Troubleshooting

### Check Application Logs

```bash
# Docker logs
docker logs talk-to-data

# Kubernetes logs
kubectl logs -f deployment/talk-to-data

# Local logs
tail -f logs/app_*.log
```

### Database Connection Issues

```bash
# Test PostgreSQL connection
psql -h localhost -U analytics_user -d analytics_db

# Check SQLite database
sqlite3 database/analytics.db ".tables"
```

### Performance Issues

```bash
# Check resource usage
docker stats talk-to-data

# Kubernetes resource usage
kubectl top pods

# Monitor API response times
curl -w "@curl-format.txt" -o /dev/null -s http://localhost:8000/health
```

---

## Scaling Strategies

### Vertical Scaling

```bash
# Increase container resources
docker run -m 2g --cpus 2 talk-to-data

# Kubernetes resource limits
resources:
  limits:
    memory: "2Gi"
    cpu: "2000m"
```

### Horizontal Scaling

```bash
# Docker Compose scale
docker-compose up -d --scale app=5

# Kubernetes replicas
kubectl scale deployment talk-to-data --replicas=5
```

---

## Support & Maintenance

### Regular Updates

```bash
# Update dependencies
pip install -r requirements.txt --upgrade

# Rebuild Docker image
docker build -t talk-to-data:latest .

# Rolling update in Kubernetes
kubectl set image deployment/talk-to-data talk-to-data=new-image:tag
```

### Security Patches

```bash
# Check for vulnerabilities
pip-audit

# Update base image
docker pull python:3.11-slim
```

---

**For more information, see the main [README.md](README.md)**
