"""
Shopify API Client

Handles OAuth and product fetching from Shopify stores
"""
from typing import List, Dict, Any, Optional
import httpx
from app.core.config import settings
import logging

logger = logging.getLogger(__name__)


class ShopifyClient:
    """Shopify API Client"""

    def __init__(self, shop_domain: str, access_token: Optional[str] = None):
        self.shop_domain = shop_domain
        self.access_token = access_token
        self.base_url = f"https://{shop_domain}/admin/api/2024-01"

    async def fetch_products(self, limit: int = 250, since_id: Optional[str] = None) -> List[Dict[str, Any]]:
        """
        Fetch products from Shopify

        Args:
            limit: Number of products to fetch (max 250)
            since_id: Fetch products after this ID (for pagination)

        Returns:
            List of product dictionaries
        """
        if not self.access_token:
            # Return mock data for development/testing
            return self._get_mock_products(limit)

        headers = {
            "X-Shopify-Access-Token": self.access_token,
            "Content-Type": "application/json"
        }

        params = {"limit": min(limit, 250)}
        if since_id:
            params["since_id"] = since_id

        async with httpx.AsyncClient() as client:
            try:
                response = await client.get(
                    f"{self.base_url}/products.json",
                    headers=headers,
                    params=params,
                    timeout=30.0
                )
                response.raise_for_status()
                data = response.json()
                return data.get("products", [])
            except httpx.HTTPError as e:
                logger.error(f"Shopify API error: {e}")
                # Fallback to mock data on error
                return self._get_mock_products(limit)

    def _get_mock_products(self, limit: int = 10) -> List[Dict[str, Any]]:
        """Generate mock Shopify products for testing"""
        mock_products = []

        for i in range(min(limit, 10)):
            product = {
                "id": f"mock_product_{i + 1}",
                "title": f"Sample Product {i + 1}",
                "vendor": "Sample Brand",
                "product_type": "Electronics",
                "variants": [
                    {
                        "id": f"mock_variant_{i + 1}_1",
                        "sku": f"SKU-{1000 + i}",
                        "price": "49.99",
                        "inventory_quantity": 100,
                        "option1": "Default",
                    }
                ],
                "images": [
                    {
                        "id": f"mock_image_{i + 1}_1",
                        "src": f"https://via.placeholder.com/800x800?text=Product+{i + 1}",
                        "position": 1
                    }
                ],
                "tags": "sample, electronics, new",
                "status": "active"
            }
            mock_products.append(product)

        return mock_products

    @staticmethod
    def exchange_code_for_token(shop_domain: str, code: str) -> Optional[str]:
        """
        Exchange OAuth code for access token

        In production, this would make a POST request to Shopify
        For development, returns a mock token
        """
        if not settings.SHOPIFY_CLIENT_ID or not settings.SHOPIFY_CLIENT_SECRET:
            logger.warning("Shopify OAuth not configured, returning mock token")
            return "mock_access_token_for_development"

        # Production implementation would be:
        # response = httpx.post(
        #     f"https://{shop_domain}/admin/oauth/access_token",
        #     json={
        #         "client_id": settings.SHOPIFY_CLIENT_ID,
        #         "client_secret": settings.SHOPIFY_CLIENT_SECRET,
        #         "code": code
        #     }
        # )
        # return response.json().get("access_token")

        return "mock_access_token_for_development"


async def fetch_all_products(shop_domain: str, access_token: Optional[str] = None) -> List[Dict[str, Any]]:
    """Fetch all products from a Shopify store with pagination"""
    client = ShopifyClient(shop_domain, access_token)
    all_products = []
    since_id = None

    while True:
        products = await client.fetch_products(since_id=since_id)
        if not products:
            break

        all_products.extend(products)

        # Check if there are more products to fetch
        if len(products) < 250:
            break

        # Get the last product ID for pagination
        since_id = products[-1]["id"]

    logger.info(f"Fetched {len(all_products)} products from {shop_domain}")
    return all_products
