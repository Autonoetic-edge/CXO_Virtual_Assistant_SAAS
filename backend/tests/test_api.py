"""
API Integration Tests

Run with: pytest tests/test_api.py -v
"""
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from app.main import app
from app.core.database import Base, get_db
from app.models.user import User
from app.core.security import get_password_hash

# Test database
SQLALCHEMY_DATABASE_URL = "sqlite:///./test.db"
engine = create_engine(SQLALCHEMY_DATABASE_URL, connect_args={"check_same_thread": False})
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


def override_get_db():
    """Override database dependency for testing"""
    try:
        db = TestingSessionLocal()
        yield db
    finally:
        db.close()


app.dependency_overrides[get_db] = override_get_db

client = TestClient(app)


@pytest.fixture(scope="module")
def test_db():
    """Create test database"""
    Base.metadata.create_all(bind=engine)
    yield
    Base.metadata.drop_all(bind=engine)


def test_health_check():
    """Test health check endpoint"""
    response = client.get("/api/v1/health/live")
    assert response.status_code == 200
    assert response.json() == {"status": "alive"}


def test_signup(test_db):
    """Test user signup"""
    response = client.post(
        "/api/v1/auth/signup",
        json={
            "email": "test@example.com",
            "password": "testpass123",
            "full_name": "Test User"
        }
    )
    assert response.status_code == 200
    data = response.json()
    assert "access_token" in data
    assert "refresh_token" in data
    assert data["token_type"] == "bearer"


def test_login(test_db):
    """Test user login"""
    # First create a user
    client.post(
        "/api/v1/auth/signup",
        json={
            "email": "login@example.com",
            "password": "testpass123",
            "full_name": "Login Test"
        }
    )

    # Then login
    response = client.post(
        "/api/v1/auth/login",
        json={
            "email": "login@example.com",
            "password": "testpass123"
        }
    )
    assert response.status_code == 200
    data = response.json()
    assert "access_token" in data


def test_get_current_user(test_db):
    """Test getting current user info"""
    # Signup to get token
    signup_response = client.post(
        "/api/v1/auth/signup",
        json={
            "email": "current@example.com",
            "password": "testpass123",
            "full_name": "Current User"
        }
    )
    token = signup_response.json()["access_token"]

    # Get current user
    response = client.get(
        "/api/v1/auth/me",
        headers={"Authorization": f"Bearer {token}"}
    )
    assert response.status_code == 200
    data = response.json()
    assert data["email"] == "current@example.com"
    assert data["full_name"] == "Current User"


def test_unauthorized_access():
    """Test that endpoints require authentication"""
    response = client.get("/api/v1/auth/me")
    assert response.status_code == 403  # No token provided


def test_invalid_token():
    """Test with invalid token"""
    response = client.get(
        "/api/v1/auth/me",
        headers={"Authorization": "Bearer invalid_token"}
    )
    assert response.status_code == 401


def test_shopify_connect_requires_auth(test_db):
    """Test Shopify connect requires authentication"""
    response = client.get("/api/v1/shops/connect")
    assert response.status_code == 403  # No auth


def test_shopify_callback(test_db):
    """Test Shopify OAuth callback"""
    # Create user and get token
    signup_response = client.post(
        "/api/v1/auth/signup",
        json={
            "email": "shopify@example.com",
            "password": "testpass123",
            "full_name": "Shopify User"
        }
    )
    token = signup_response.json()["access_token"]

    # Simulate OAuth callback
    response = client.get(
        "/api/v1/shops/callback?code=test_code&shop=test-store.myshopify.com",
        headers={"Authorization": f"Bearer {token}"}
    )
    assert response.status_code == 200
    data = response.json()
    assert "shopify_domain" in data
    assert data["shopify_domain"] == "test-store.myshopify.com"


def test_llm_local_stub():
    """Test local LLM stub generates deterministic output"""
    from app.services.llm_client import LocalStubLLM

    llm = LocalStubLLM()

    # Test title generation
    response = llm.generate(
        "Generate a product title for this product",
        product_id="test-123",
        brand="TestBrand",
        product_type="Widget"
    )
    assert isinstance(response, str)
    assert len(response) > 0

    # Test deterministic behavior (same input = same output)
    response2 = llm.generate(
        "Generate a product title for this product",
        product_id="test-123",
        brand="TestBrand",
        product_type="Widget"
    )
    assert response == response2


def test_password_hashing():
    """Test password hashing and verification"""
    from app.core.security import get_password_hash, verify_password

    password = "test_password_123"
    hashed = get_password_hash(password)

    assert hashed != password  # Should be hashed
    assert verify_password(password, hashed)  # Should verify
    assert not verify_password("wrong_password", hashed)  # Should not verify


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
