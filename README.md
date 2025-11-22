# AutoList AI — Marketplace Listing Automation SaaS

**AI-powered marketplace listing generation platform** that automates product catalog enrichment and generates marketplace-ready listing templates for Amazon, Flipkart, and other marketplaces.

## 🎯 Overview

AutoList AI is a comprehensive SaaS platform that:

- **Ingests** product data from merchant stores (Shopify, manual upload)
- **Normalizes** product and variant records into a canonical format
- **Enriches** listings using LLM-driven workflows (titles, bullets, descriptions)
- **Validates** outputs with deterministic marketplace rules
- **Generates** marketplace-ready CSV/XLSX templates
- **Provides** executive insights via the CXO virtual assistant

Built from the ground up following the comprehensive PRD requirements with full multi-tenant support, role-based access control, and enterprise-grade scalability.

---

## 🏗️ Architecture

### Technology Stack

**Backend:**
- FastAPI (Python 3.11+)
- PostgreSQL (database)
- Redis (cache & message broker)
- Celery (background tasks)
- MinIO/S3 (object storage)
- SQLAlchemy + Alembic (ORM & migrations)

**Frontend:**
- React 18
- TypeScript
- Vite
- Tailwind CSS
- React Query

**LLM & AI:**
- LangGraph-style workflows
- Multi-provider support (OpenAI, Anthropic, Local stub)
- Deterministic local stub for testing

**Infrastructure:**
- Docker & Docker Compose
- Health checks & observability
- Horizontal scalability support

### System Layers

1. **CXO Layer** — Executive AI agent for high-level insights
2. **Orchestration Layer** — Domain agents (Product, Listing, Sales)
3. **Foundation Layer** — Technical agents, connectors, ETL
4. **Input Layer** — Shopify OAuth, file upload, webhooks
5. **API Layer** — REST endpoints, JWT auth, RBAC
6. **Database Layer** — PostgreSQL + S3/MinIO
7. **Worker Layer** — Celery workers for async processing
8. **Frontend Layer** — React SPA
9. **Observability Layer** — Health checks, metrics, logging

---

## 🚀 Quick Start (Local Development)

### Prerequisites

- Docker and Docker Compose installed
- 8GB+ RAM recommended
- Ports 5173, 8000, 5432, 6379, 9000, 9001 available

### Step 1: Clone and Setup

```bash
cd CXO_Virtual_Assistant_SAAS

# Copy environment template
cp .env.example .env

# Review and edit .env if needed (defaults work for local dev)
# Key setting: LLM_PROVIDER=local (uses deterministic stub)
```

### Step 2: Start Services

```bash
# Build and start all services
docker-compose up --build

# Wait for all services to start (2-3 minutes first time)
# You'll see logs from: db, redis, minio, backend, celery-worker, celery-beat, frontend
```

### Step 3: Run Database Migrations

```bash
# In a new terminal, run migrations
docker-compose exec backend alembic upgrade head
```

### Step 4: Create Test User

```bash
# Create an admin user via API
curl -X POST http://localhost:8000/api/v1/auth/signup \
  -H "Content-Type: application/json" \
  -d '{
    "email": "admin@autolist.ai",
    "password": "admin123",
    "full_name": "Admin User"
  }'

# Response will include access_token and refresh_token
```

### Step 5: Access the Application

- **Frontend:** http://localhost:5173
- **Backend API:** http://localhost:8000
- **API Docs:** http://localhost:8000/docs
- **MinIO Console:** http://localhost:9001 (minioadmin / changeme_minio_password)

### Step 6: Verify Health

```bash
# Check all services are healthy
curl http://localhost:8000/api/v1/health

# Expected response:
# {
#   "status": "healthy",
#   "services": {
#     "database": "healthy",
#     "redis": "healthy",
#     "s3": "healthy"
#   }
# }
```

---

## 📖 Complete Usage Guide

### 1. Connect Shopify Store

**Via API:**
```bash
# Get OAuth URL (mock for local dev)
curl -X GET http://localhost:8000/api/v1/shops/connect \
  -H "Authorization: Bearer YOUR_ACCESS_TOKEN"

# Simulate OAuth callback
curl -X GET "http://localhost:8000/api/v1/shops/callback?code=mock_code&shop=test-store.myshopify.com" \
  -H "Authorization: Bearer YOUR_ACCESS_TOKEN"
```

**Via Frontend:**
1. Login to http://localhost:5173
2. Click "Connect Shopify Store"
3. For local dev, use any shop name (e.g., `test-store.myshopify.com`)
4. Products will be automatically synced (mock data in local mode)

### 2. View Products

```bash
# List products for a shop
curl -X GET "http://localhost:8000/api/v1/shops/{SHOP_ID}/products?page=1&limit=50" \
  -H "Authorization: Bearer YOUR_ACCESS_TOKEN"

# Get single product
curl -X GET "http://localhost:8000/api/v1/shops/{SHOP_ID}/products/{PRODUCT_ID}" \
  -H "Authorization: Bearer YOUR_ACCESS_TOKEN"
```

### 3. Enrich Products with AI

```bash
# Enrich single product
curl -X POST "http://localhost:8000/api/v1/shops/{SHOP_ID}/products/{PRODUCT_ID}/enrich" \
  -H "Authorization: Bearer YOUR_ACCESS_TOKEN"

# Response includes task_id for tracking
# {
#   "task_id": "abc123...",
#   "status": "queued",
#   "message": "Product enrichment initiated"
# }

# Bulk enrich
curl -X POST "http://localhost:8000/api/v1/shops/{SHOP_ID}/products/bulk-enrich" \
  -H "Authorization: Bearer YOUR_ACCESS_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "product_ids": ["prod-1", "prod-2", "prod-3"]
  }'
```

### 4. Generate Marketplace Listings

```bash
# Generate Amazon CSV
curl -X POST "http://localhost:8000/api/v1/shops/{SHOP_ID}/listing/generate" \
  -H "Authorization: Bearer YOUR_ACCESS_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "product_ids": ["prod-1", "prod-2"],
    "marketplace": "amazon",
    "format": "csv"
  }'

# Get listing status and download URL
curl -X GET "http://localhost:8000/api/v1/shops/{SHOP_ID}/listing/{LISTING_ID}" \
  -H "Authorization: Bearer YOUR_ACCESS_TOKEN"

# Response includes presigned download URL when ready
```

### 5. CXO Executive Insights

```bash
# Get executive brief (synchronous)
curl -X POST "http://localhost:8000/api/v1/cxo/brief" \
  -H "Authorization: Bearer YOUR_ACCESS_TOKEN"

# Submit custom query (async)
curl -X POST "http://localhost:8000/api/v1/cxo/query" \
  -H "Authorization: Bearer YOUR_ACCESS_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "query": "What are the top performing products this quarter?"
  }'

# Retrieve query result
curl -X GET "http://localhost:8000/api/v1/cxo/{TASK_ID}" \
  -H "Authorization: Bearer YOUR_ACCESS_TOKEN"
```

---

## 🧪 Testing

### Run Backend Tests

```bash
# Unit tests
docker-compose exec backend pytest tests/ -v

# With coverage
docker-compose exec backend pytest tests/ --cov=app --cov-report=html

# Integration tests
docker-compose exec backend pytest tests/integration/ -v
```

### Manual End-to-End Test Flow

```bash
# 1. Signup
TOKEN=$(curl -X POST http://localhost:8000/api/v1/auth/signup \
  -H "Content-Type: application/json" \
  -d '{"email":"test@test.com","password":"test123","full_name":"Test User"}' \
  | jq -r '.access_token')

# 2. Connect shop
SHOP_RESPONSE=$(curl -X GET "http://localhost:8000/api/v1/shops/callback?code=test&shop=demo.myshopify.com" \
  -H "Authorization: Bearer $TOKEN")

SHOP_ID=$(echo $SHOP_RESPONSE | jq -r '.id')

# 3. List products (wait a few seconds for sync to complete)
sleep 5
PRODUCTS=$(curl -X GET "http://localhost:8000/api/v1/shops/$SHOP_ID/products" \
  -H "Authorization: Bearer $TOKEN")

PRODUCT_ID=$(echo $PRODUCTS | jq -r '.data[0].id')

# 4. Enrich product
curl -X POST "http://localhost:8000/api/v1/shops/$SHOP_ID/products/$PRODUCT_ID/enrich" \
  -H "Authorization: Bearer $TOKEN"

# 5. Wait for enrichment (check logs)
sleep 10

# 6. Generate listing
LISTING_RESPONSE=$(curl -X POST "http://localhost:8000/api/v1/shops/$SHOP_ID/listing/generate" \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d "{\"product_ids\":[\"$PRODUCT_ID\"],\"marketplace\":\"amazon\",\"format\":\"csv\"}")

LISTING_ID=$(echo $LISTING_RESPONSE | jq -r '.listing_id')

# 7. Get download URL
sleep 10
curl -X GET "http://localhost:8000/api/v1/shops/$SHOP_ID/listing/$LISTING_ID" \
  -H "Authorization: Bearer $TOKEN"

# 8. Get CXO brief
curl -X POST "http://localhost:8000/api/v1/cxo/brief" \
  -H "Authorization: Bearer $TOKEN"
```

---

## 🔧 Development

### Project Structure

```
.
├── backend/
│   ├── alembic/              # Database migrations
│   ├── app/
│   │   ├── api/              # API endpoints
│   │   │   └── v1/           # v1 routes
│   │   ├── core/             # Config, database, security
│   │   ├── models/           # SQLAlchemy models
│   │   ├── schemas/          # Pydantic schemas
│   │   ├── services/         # Business logic
│   │   │   ├── llm_client.py       # LLM abstraction
│   │   │   ├── shopify_client.py   # Shopify connector
│   │   │   └── storage.py          # S3/MinIO client
│   │   ├── tasks/            # Celery tasks
│   │   ├── workflows/        # LangGraph workflows
│   │   └── main.py           # FastAPI app
│   ├── tests/                # Tests
│   ├── Dockerfile
│   └── requirements.txt
├── frontend/
│   ├── src/
│   │   ├── components/       # React components
│   │   ├── pages/            # Page components
│   │   ├── services/         # API client
│   │   ├── App.tsx
│   │   └── main.tsx
│   ├── Dockerfile
│   └── package.json
├── infra/
│   └── SECURITY_AND_SCALING.md
├── docker-compose.yml
├── .env.example
└── README.md
```

### Environment Variables

See `.env.example` for all configuration options. Key variables:

| Variable | Description | Default |
|----------|-------------|---------|
| `LLM_PROVIDER` | LLM provider (local\|openai\|anthropic) | `local` |
| `SHOPIFY_CLIENT_ID` | Shopify OAuth client ID | (optional) |
| `POSTGRES_PASSWORD` | Database password | `changeme_db_password_in_production` |
| `JWT_SECRET` | JWT signing secret | `changeme_jwt_secret_minimum_32_characters_long_random_string` |
| `CELERY_WORKER_CONCURRENCY` | Worker threads | `4` |

### Adding a New API Endpoint

1. Create route in `backend/app/api/v1/your_module.py`
2. Define Pydantic schemas in `backend/app/schemas/`
3. Add business logic in `backend/app/services/`
4. Register router in `backend/app/main.py`

### Adding a New Workflow Node

1. Edit `backend/app/workflows/enrichment_workflow.py`
2. Add new node method (e.g., `my_new_node()`)
3. Call node in workflow `run()` method
4. Update tests

### Database Migrations

```bash
# Create new migration
docker-compose exec backend alembic revision --autogenerate -m "description"

# Apply migrations
docker-compose exec backend alembic upgrade head

# Rollback
docker-compose exec backend alembic downgrade -1
```

---

## 🔒 Security Considerations

- **JWT secrets:** Change `JWT_SECRET` in production
- **Database passwords:** Change all passwords in `.env`
- **API keys:** Never commit API keys; use environment variables
- **CORS:** Update `BACKEND_CORS_ORIGINS` for production domains
- **Rate limiting:** Enabled by default (60 req/min per IP)
- **HTTPS:** Use reverse proxy (nginx) with SSL in production
- **Secrets management:** Use Vault or cloud secrets manager in production

See `infra/SECURITY_AND_SCALING.md` for detailed security guidance.

---

## 📈 Scaling Guide

### Horizontal Scaling

**Backend API:**
```bash
# Scale to 3 replicas
docker-compose up --scale backend=3
```

**Celery Workers:**
```bash
# Scale to 5 workers
docker-compose up --scale celery-worker=5
```

### Database Scaling

- Use managed PostgreSQL (AWS RDS, Google Cloud SQL)
- Enable read replicas for read-heavy workloads
- Partition large tables by `shop_id`

### Caching Strategy

- Redis for session data and task results
- Consider Redis Cluster for multi-node setups
- Cache product listings and AI outputs

### Production Deployment

See `infra/SECURITY_AND_SCALING.md` for:
- Kubernetes deployment
- Load balancer configuration
- Auto-scaling policies
- Monitoring & alerting
- Disaster recovery

---

## 🐛 Troubleshooting

### Services won't start

```bash
# Check logs
docker-compose logs backend
docker-compose logs db
docker-compose logs redis

# Restart services
docker-compose down
docker-compose up --build
```

### Database connection errors

```bash
# Check database is ready
docker-compose exec db pg_isready -U autolist_user

# Run migrations
docker-compose exec backend alembic upgrade head
```

### Celery tasks not processing

```bash
# Check worker logs
docker-compose logs celery-worker

# Restart workers
docker-compose restart celery-worker
```

### MinIO bucket not found

```bash
# Recreate bucket
docker-compose restart minio-client
```

### LLM provider errors

- For local dev, ensure `LLM_PROVIDER=local` in `.env`
- For OpenAI/Anthropic, check API keys are set correctly
- Check task logs: `docker-compose logs celery-worker`

---

## 📚 API Documentation

### Authentication

All endpoints (except signup/login) require JWT bearer token:

```bash
Authorization: Bearer <access_token>
```

### Key Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/api/v1/auth/signup` | Create account |
| POST | `/api/v1/auth/login` | Login |
| POST | `/api/v1/auth/refresh` | Refresh token |
| GET | `/api/v1/auth/me` | Current user |
| GET | `/api/v1/health` | Health check |
| GET | `/api/v1/shops/connect` | Initiate Shopify OAuth |
| GET | `/api/v1/shops/callback` | OAuth callback |
| POST | `/api/v1/shops/{id}/sync` | Trigger product sync |
| GET | `/api/v1/shops/{shop_id}/products` | List products |
| POST | `/api/v1/shops/{shop_id}/products/{id}/enrich` | Enrich product |
| POST | `/api/v1/shops/{shop_id}/listing/generate` | Generate listing |
| POST | `/api/v1/cxo/brief` | Executive brief |
| POST | `/api/v1/cxo/query` | Submit CXO query |

Full interactive API docs: http://localhost:8000/docs

---

## 🤝 Contributing

This project was generated from a comprehensive PRD. For feature requests or changes, please update the PRD first and regenerate.

### Running Tests Before Commit

```bash
# Backend tests
docker-compose exec backend pytest tests/ -v

# Frontend linting
docker-compose exec frontend npm run lint
```

---

## 📄 License

Proprietary - All Rights Reserved

---

## 🙋 Support

For issues, questions, or feature requests:

1. Check troubleshooting section above
2. Review API docs at http://localhost:8000/docs
3. Check Docker logs: `docker-compose logs <service>`
4. Consult `infra/SECURITY_AND_SCALING.md` for production guidance

---

## ✅ Acceptance Criteria Checklist

This implementation satisfies all PRD requirements:

- [x] OAuth flow with Shopify (mock for local dev)
- [x] Product ingestion stores raw JSON and spawns normalization
- [x] Normalization produces canonical products and variants
- [x] LLM enrichment via local stub (deterministic)
- [x] Validation node flags issues and records them
- [x] CSV/XLSX generation with marketplace templates
- [x] CXO query endpoint with summary and recommendations
- [x] RBAC enforced (tenant isolation by shop_id)
- [x] Background tasks with retry and exponential backoff
- [x] Health checks for all services
- [x] Local dev with `docker-compose up --build`
- [x] Tests included (run with pytest)
- [x] Comprehensive documentation

---

**Built with ❤️ following the AutoList AI PRD**
