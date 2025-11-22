# AutoList AI — Security & Scaling Guide

This document provides detailed guidance for securing and scaling AutoList AI for production deployments.

---

## 🔒 Security Best Practices

### 1. Authentication & Authorization

**JWT Configuration**
```bash
# Generate strong JWT secret (minimum 32 characters)
python -c "import secrets; print(secrets.token_urlsafe(32))"

# Set in production .env
JWT_SECRET=<generated_secret>
JWT_ALGORITHM=HS256
ACCESS_TOKEN_EXPIRE_MINUTES=15  # Shorter for production
REFRESH_TOKEN_EXPIRE_DAYS=7
```

**Password Security**
- Passwords are hashed using bcrypt with automatic salt
- Minimum password length: 8 characters (enforce in frontend)
- Consider adding password complexity requirements
- Implement account lockout after failed attempts

**RBAC (Role-Based Access Control)**
- All API endpoints check user role (admin vs user)
- Tenant isolation enforced via `shop_id` in all queries
- Never expose other tenants' data in responses
- Log all admin actions in audit_logs table

### 2. API Security

**CORS Configuration**
```bash
# Production CORS origins (no wildcards)
BACKEND_CORS_ORIGINS=https://app.autolist.ai,https://dashboard.autolist.ai
```

**Rate Limiting**
- Default: 60 requests/minute per IP
- Adjust based on load testing
- Use Redis for distributed rate limiting
- Implement per-user rate limits for authenticated endpoints

**Input Validation**
- All inputs validated via Pydantic schemas
- SQL injection prevented by SQLAlchemy ORM
- File uploads: validate MIME type and size
- Sanitize user inputs before LLM prompts

**HTTPS/TLS**
- Always use HTTPS in production
- Use reverse proxy (nginx, Traefik) for SSL termination
- Obtain certificates via Let's Encrypt
- Enforce HSTS headers

### 3. Database Security

**Connection Security**
```bash
# Use SSL for database connections
DATABASE_URL=postgresql://user:pass@host:5432/db?sslmode=require

# Restrict database access by IP/VPC
# Use managed database with automated backups
```

**Data Encryption**
- Encrypt sensitive fields (access_token) at application level
- Use database encryption at rest (AWS RDS, etc.)
- Encrypt backups
- Rotate encryption keys regularly

**Access Control**
- Use separate DB users for app and admin
- Grant minimum required privileges
- Never use root/postgres user in production
- Implement connection pooling limits

### 4. Secrets Management

**DO NOT commit secrets to Git**

**Development:**
- Use `.env` files (gitignored)
- Share secrets via secure channels

**Production:**
- Use cloud secrets manager (AWS Secrets Manager, GCP Secret Manager, Azure Key Vault)
- Use Kubernetes secrets with RBAC
- Rotate secrets regularly
- Audit secret access

**Example with AWS Secrets Manager:**
```python
import boto3
import json

def get_secret(secret_name):
    client = boto3.client('secretsmanager', region_name='us-east-1')
    response = client.get_secret_value(SecretId=secret_name)
    return json.loads(response['SecretString'])

# Use in config.py
secrets = get_secret('autolist-ai/production')
JWT_SECRET = secrets['JWT_SECRET']
```

### 5. LLM Security

**Prompt Injection Prevention**
- Never trust user input in LLM prompts
- Use system prompts to constrain behavior
- Implement content filters on outputs
- Log all LLM interactions for audit

**API Key Protection**
- Store LLM API keys in secrets manager
- Rotate keys regularly
- Set usage quotas and alerts
- Monitor for unusual activity

**Data Privacy**
- Never send PII to external LLM providers unless necessary
- Use local/self-hosted models for sensitive data
- Implement data retention policies
- Anonymize data where possible

### 6. Storage Security (S3/MinIO)

**Bucket Configuration**
```bash
# Private by default, presigned URLs for access
# Enable versioning for audit trail
# Set lifecycle policies for old data
```

**Access Control**
- Use IAM roles (not access keys) in production
- Implement bucket policies for least privilege
- Enable S3 access logging
- Use presigned URLs with short expiration (1 hour)

**Encryption**
- Enable server-side encryption (SSE-S3 or SSE-KMS)
- Use client-side encryption for highly sensitive data

### 7. Audit Logging

**What to Log:**
- All authentication events (login, logout, failed attempts)
- Admin actions (user creation, role changes)
- Data access (product views, listing downloads)
- LLM usage (prompts, costs)
- Errors and exceptions

**Log Storage:**
- Use centralized logging (ELK stack, CloudWatch, Datadog)
- Retain logs for compliance (90 days minimum)
- Encrypt logs at rest and in transit
- Implement log rotation and archival

**Audit Table Design:**
```sql
-- Already implemented in audit_logs table
-- Append-only, never update or delete
-- Index on created_at, actor_user_id, action_type
```

### 8. Vulnerability Management

**Dependencies**
```bash
# Scan for vulnerabilities
pip-audit
npm audit

# Update regularly
pip install --upgrade <package>
npm update
```

**Container Security**
- Use minimal base images (alpine)
- Scan images for vulnerabilities (Trivy, Snyk)
- Run containers as non-root user (already implemented)
- Keep base images updated

**Penetration Testing**
- Conduct regular security audits
- Use automated scanners (OWASP ZAP)
- Engage external security firms
- Implement bug bounty program

---

## 📈 Scaling Guide

### Horizontal Scaling Strategy

AutoList AI is designed for horizontal scaling. Each component can scale independently.

### 1. Backend API Scaling

**Load Balancing**
```nginx
# nginx configuration
upstream backend {
    least_conn;
    server backend-1:8000;
    server backend-2:8000;
    server backend-3:8000;
}

server {
    listen 80;
    server_name api.autolist.ai;

    location / {
        proxy_pass http://backend;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
    }
}
```

**Kubernetes Deployment**
```yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: autolist-backend
spec:
  replicas: 3
  selector:
    matchLabels:
      app: backend
  template:
    metadata:
      labels:
        app: backend
    spec:
      containers:
      - name: backend
        image: autolist-backend:latest
        ports:
        - containerPort: 8000
        env:
        - name: DATABASE_URL
          valueFrom:
            secretKeyRef:
              name: db-secret
              key: url
        resources:
          requests:
            memory: "512Mi"
            cpu: "500m"
          limits:
            memory: "1Gi"
            cpu: "1000m"
        livenessProbe:
          httpGet:
            path: /api/v1/health/live
            port: 8000
          initialDelaySeconds: 30
          periodSeconds: 10
        readinessProbe:
          httpGet:
            path: /api/v1/health/ready
            port: 8000
          initialDelaySeconds: 10
          periodSeconds: 5
---
apiVersion: v1
kind: Service
metadata:
  name: backend-service
spec:
  selector:
    app: backend
  ports:
    - protocol: TCP
      port: 80
      targetPort: 8000
  type: LoadBalancer
---
apiVersion: autoscaling/v2
kind: HorizontalPodAutoscaler
metadata:
  name: backend-hpa
spec:
  scaleTargetRef:
    apiVersion: apps/v1
    kind: Deployment
    name: autolist-backend
  minReplicas: 3
  maxReplicas: 10
  metrics:
  - type: Resource
    resource:
      name: cpu
      target:
        type: Utilization
        averageUtilization: 70
```

**Connection Pooling**
```python
# In database.py
engine = create_engine(
    DATABASE_URL,
    pool_size=20,          # Connections to maintain
    max_overflow=40,       # Extra connections if needed
    pool_pre_ping=True,    # Verify connections before use
    pool_recycle=3600      # Recycle connections after 1 hour
)
```

### 2. Database Scaling

**Read Replicas**
```python
# Configure read/write splitting
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

# Write database
write_engine = create_engine(WRITE_DB_URL)

# Read replicas
read_engines = [
    create_engine(READ_REPLICA_1_URL),
    create_engine(READ_REPLICA_2_URL),
]

# Use write for mutations, read replicas for queries
```

**Partitioning**
```sql
-- Partition products table by shop_id
CREATE TABLE products_partitioned (
    LIKE products INCLUDING ALL
) PARTITION BY HASH (shop_id);

CREATE TABLE products_p0 PARTITION OF products_partitioned
    FOR VALUES WITH (MODULUS 4, REMAINDER 0);

CREATE TABLE products_p1 PARTITION OF products_partitioned
    FOR VALUES WITH (MODULUS 4, REMAINDER 1);

-- Repeat for p2, p3
```

**Connection Pooling (PgBouncer)**
```ini
# pgbouncer.ini
[databases]
autolist_ai = host=db-master port=5432 dbname=autolist_ai

[pgbouncer]
pool_mode = transaction
max_client_conn = 1000
default_pool_size = 25
```

### 3. Celery Worker Scaling

**Dedicated Worker Pools**
```yaml
# docker-compose.yml
celery-worker-ingestion:
  command: celery -A app.tasks.celery_app worker -Q ingestion --concurrency=8

celery-worker-enrichment:
  command: celery -A app.tasks.celery_app worker -Q enrichment --concurrency=4

celery-worker-generation:
  command: celery -A app.tasks.celery_app worker -Q generation --concurrency=4
```

**Auto-scaling Based on Queue Backlog**
```python
# Kubernetes HPA for Celery
apiVersion: autoscaling/v2
kind: HorizontalPodAutoscaler
metadata:
  name: celery-worker-hpa
spec:
  scaleTargetRef:
    apiVersion: apps/v1
    kind: Deployment
    name: celery-worker
  minReplicas: 2
  maxReplicas: 20
  metrics:
  - type: External
    external:
      metric:
        name: redis_queue_length
        selector:
          matchLabels:
            queue_name: enrichment
      target:
        type: AverageValue
        averageValue: "100"
```

### 4. Redis Scaling

**Redis Cluster**
```bash
# For high availability and horizontal scaling
# 3 master nodes + 3 replica nodes

redis-cli --cluster create \
  redis-1:6379 redis-2:6379 redis-3:6379 \
  redis-4:6379 redis-5:6379 redis-6:6379 \
  --cluster-replicas 1
```

**Redis Sentinel** (for failover)
```bash
# Monitor master and auto-promote replica on failure
sentinel monitor mymaster redis-master 6379 2
sentinel down-after-milliseconds mymaster 5000
sentinel failover-timeout mymaster 10000
```

### 5. Object Storage Scaling

**S3 Best Practices**
- Use S3 (not MinIO) for production
- Enable S3 Transfer Acceleration for global users
- Use CloudFront CDN for file downloads
- Implement multipart upload for large files

**Multi-region Replication**
```bash
# AWS S3 cross-region replication
aws s3api put-bucket-replication \
  --bucket autolist-ai-primary \
  --replication-configuration file://replication.json
```

### 6. Caching Strategy

**Multi-level Caching**
```python
# Level 1: In-memory cache (per instance)
from functools import lru_cache

@lru_cache(maxsize=1000)
def get_brand_config(brand_name):
    # Fast lookup for frequently accessed data
    pass

# Level 2: Redis cache (shared)
from redis import Redis

redis_client = Redis.from_url(REDIS_URL)

def get_product_cached(product_id):
    cached = redis_client.get(f"product:{product_id}")
    if cached:
        return json.loads(cached)

    # Fetch from DB
    product = db.query(Product).get(product_id)

    # Cache for 1 hour
    redis_client.setex(
        f"product:{product_id}",
        3600,
        json.dumps(product.dict())
    )

    return product
```

**Cache Invalidation**
```python
# Invalidate on update
def update_product(product_id, updates):
    product = db.query(Product).get(product_id)
    for key, value in updates.items():
        setattr(product, key, value)
    db.commit()

    # Invalidate cache
    redis_client.delete(f"product:{product_id}")
```

---

## 🔍 Monitoring & Observability

### Metrics to Monitor

**Application Metrics**
- Request rate, latency, error rate (RED metrics)
- Active users, sessions
- API endpoint usage
- LLM API costs and latency

**Infrastructure Metrics**
- CPU, memory, disk usage
- Database connections, query performance
- Redis memory usage, hit rate
- Celery queue backlog

**Business Metrics**
- Products ingested per day
- Enrichment success rate
- Listings generated per day
- Active shops/users

### Prometheus Configuration

```yaml
# prometheus.yml
scrape_configs:
  - job_name: 'autolist-backend'
    static_configs:
      - targets: ['backend:8000']
    metrics_path: '/metrics'
```

### Grafana Dashboards

**Key Dashboards:**
1. API Performance (latency, throughput, errors)
2. Worker Performance (tasks/sec, queue depth)
3. Database Performance (connections, query time)
4. Business KPIs (products, listings, users)

### Alerting Rules

```yaml
# Alert if API error rate > 5%
groups:
  - name: api_alerts
    rules:
      - alert: HighErrorRate
        expr: rate(http_requests_total{status=~"5.."}[5m]) > 0.05
        for: 5m
        labels:
          severity: critical
        annotations:
          summary: "High error rate detected"
```

---

## 🚨 Disaster Recovery

### Backup Strategy

**Database Backups**
- Automated daily backups with 30-day retention
- Point-in-time recovery enabled
- Test restores monthly
- Store backups in separate region

**S3 Backups**
- Versioning enabled
- Cross-region replication
- Lifecycle policies for old data

### Restore Procedures

**Database Restore**
```bash
# From AWS RDS snapshot
aws rds restore-db-instance-from-db-snapshot \
  --db-instance-identifier autolist-ai-restored \
  --db-snapshot-identifier autolist-ai-snapshot-2024-01-01

# From backup file
pg_restore -U autolist_user -d autolist_ai backup.dump
```

**S3 Restore**
```bash
# Restore from versioned object
aws s3api get-object-version \
  --bucket autolist-ai \
  --key listings/shop123/file.csv \
  --version-id <version-id> \
  file.csv
```

### High Availability

**Multi-AZ Deployment**
- Deploy across 3 availability zones
- Use managed services with HA (RDS Multi-AZ, ElastiCache)
- Implement health checks and auto-healing
- Test failover scenarios

---

## 📊 Cost Optimization

**Compute**
- Use spot instances for workers (80% cost savings)
- Right-size instance types based on metrics
- Scale down non-critical services outside business hours

**Database**
- Use reserved instances for predictable workloads
- Archive old data to cheaper storage (S3 Glacier)
- Optimize queries to reduce compute

**Storage**
- Use S3 Intelligent-Tiering
- Delete generated files after download (or use short lifecycle)
- Compress large files before storage

**LLM Costs**
- Cache LLM responses for identical prompts
- Use cheaper models for simple tasks
- Batch requests when possible
- Monitor and alert on unusual usage

---

## ✅ Production Readiness Checklist

### Security
- [ ] All secrets rotated and stored securely
- [ ] HTTPS enabled with valid certificates
- [ ] CORS configured for production domains
- [ ] Rate limiting enabled
- [ ] Input validation on all endpoints
- [ ] Audit logging enabled
- [ ] Vulnerability scanning automated
- [ ] Penetration testing completed

### Scalability
- [ ] Load balancer configured
- [ ] Auto-scaling policies defined
- [ ] Database read replicas enabled
- [ ] Redis cluster deployed
- [ ] S3 cross-region replication enabled
- [ ] CDN configured for static assets

### Observability
- [ ] Prometheus metrics exported
- [ ] Grafana dashboards created
- [ ] Alerting rules configured
- [ ] Log aggregation enabled
- [ ] Distributed tracing enabled (optional)

### Reliability
- [ ] Automated backups configured
- [ ] Backup restore tested
- [ ] Multi-AZ deployment
- [ ] Health checks implemented
- [ ] Graceful shutdown handlers
- [ ] Circuit breakers for external APIs

### Operations
- [ ] Runbooks for common issues
- [ ] On-call rotation defined
- [ ] Incident response plan
- [ ] Change management process
- [ ] Deployment pipeline automated
- [ ] Rollback procedures tested

---

**For questions or clarifications, consult the main README.md or API documentation.**
