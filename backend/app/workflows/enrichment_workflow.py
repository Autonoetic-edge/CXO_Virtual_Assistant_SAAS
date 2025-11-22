"""
Product Enrichment Workflow using LangGraph-style approach

This workflow processes products through multiple nodes:
1. Normalization - Clean and standardize product data
2. Attribute Classification - Extract/infer product attributes
3. AI Enrichment - Generate title, bullets, description
4. Validation - Check against marketplace rules
"""
from typing import Dict, Any, List
from sqlalchemy.orm import Session
from app.models.product import Product, ProductStatus
from app.models.ai_output import AIOutput, ValidationStatus
from app.services.llm_client import get_llm_client
import json
import hashlib
import uuid
from datetime import datetime
import logging

logger = logging.getLogger(__name__)


class EnrichmentWorkflow:
    """Product enrichment workflow orchestrator"""

    def __init__(self, db: Session):
        self.db = db
        self.llm_client = get_llm_client()

    def run(self, product_id: str) -> Dict[str, Any]:
        """
        Execute the full enrichment workflow for a product

        Returns:
            Workflow result with all outputs
        """
        workflow_run_id = str(uuid.uuid4())
        logger.info(f"Starting enrichment workflow {workflow_run_id} for product {product_id}")

        # Load product
        product = self.db.query(Product).filter(Product.id == product_id).first()
        if not product:
            raise ValueError(f"Product {product_id} not found")

        # Execute workflow nodes in sequence
        try:
            # Node 1: Normalization
            normalized_data = self.normalize_node(product)

            # Node 2: Attribute Classification
            attributes = self.attribute_classification_node(product, normalized_data)

            # Node 3: AI Enrichment
            enriched_content = self.ai_enrichment_node(product, normalized_data, attributes)

            # Node 4: Validation
            validation_result = self.validation_node(product, enriched_content)

            # Save AI outputs
            ai_output = AIOutput(
                product_id=product_id,
                workflow_run_id=workflow_run_id,
                node="enrichment",
                content=enriched_content,
                validation_status=validation_result["status"],
                validation_errors=validation_result.get("errors"),
                llm_provider=self.llm_client.provider,
                llm_model="local-stub" if self.llm_client.provider == "local" else "gpt-4",
                prompt_hash=self._hash_prompt(enriched_content)
            )
            self.db.add(ai_output)

            # Update product status
            if validation_result["status"] == ValidationStatus.PASS:
                product.status = ProductStatus.VALIDATED
                product.title = enriched_content.get("title")
            else:
                product.status = ProductStatus.ENRICHED

            self.db.commit()

            logger.info(f"Enrichment workflow {workflow_run_id} completed successfully")

            return {
                "workflow_run_id": workflow_run_id,
                "product_id": product_id,
                "status": "success",
                "normalized_data": normalized_data,
                "attributes": attributes,
                "enriched_content": enriched_content,
                "validation": validation_result
            }

        except Exception as e:
            logger.error(f"Enrichment workflow {workflow_run_id} failed: {e}", exc_info=True)
            self.db.rollback()
            raise

    def normalize_node(self, product: Product) -> Dict[str, Any]:
        """
        Node 1: Normalize product data

        Extracts and standardizes product information
        """
        logger.info(f"Normalization node for product {product.id}")

        normalized = {
            "sku": product.sku,
            "title": product.title or "Untitled Product",
            "brand": product.brand or "Generic",
            "variants": [],
            "meta": product.meta or {}
        }

        # Normalize variants
        for variant in product.variants:
            normalized["variants"].append({
                "sku": variant.sku,
                "price": variant.price,
                "inventory_qty": variant.inventory_qty,
                "attributes": variant.attributes or {}
            })

        return normalized

    def attribute_classification_node(
        self,
        product: Product,
        normalized_data: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        Node 2: Classify and extract product attributes

        Uses LLM to infer missing attributes
        """
        logger.info(f"Attribute classification node for product {product.id}")

        # Build prompt for attribute extraction
        prompt = f"""
        Classify and extract attributes for the following product:

        SKU: {normalized_data['sku']}
        Title: {normalized_data['title']}
        Brand: {normalized_data['brand']}

        Extract the following attributes:
        - color
        - material
        - size
        - weight_category

        Return as JSON.
        """

        # Call LLM
        response = self.llm_client.generate(
            prompt=prompt,
            system_prompt="You are a product attribute classifier. Return only valid JSON.",
            product_id=str(product.id)
        )

        # Parse response
        try:
            attributes = json.loads(response)
        except json.JSONDecodeError:
            # Fallback attributes
            attributes = {
                "color": "N/A",
                "material": "N/A",
                "size": "Standard",
                "weight_category": "Standard"
            }

        return attributes

    def ai_enrichment_node(
        self,
        product: Product,
        normalized_data: Dict[str, Any],
        attributes: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        Node 3: AI Enrichment - Generate marketing content

        Creates optimized title, bullets, and description
        """
        logger.info(f"AI enrichment node for product {product.id}")

        brand = normalized_data["brand"]
        title = normalized_data["title"]
        sku = normalized_data["sku"]

        # Generate title
        title_prompt = f"""
        Generate an optimized product title for Amazon marketplace:

        Brand: {brand}
        Product Type: {title}
        Material: {attributes.get('material', 'N/A')}
        Color: {attributes.get('color', 'N/A')}

        Requirements:
        - Maximum 200 characters
        - Include brand, product type, and key attributes
        - Optimize for search and conversion

        Return only the title, no explanation.
        """

        generated_title = self.llm_client.generate(
            prompt=title_prompt,
            product_id=str(product.id),
            brand=brand,
            product_type=title
        )

        # Generate bullets
        bullets_prompt = f"""
        Generate 5 compelling bullet points for this product:

        Title: {generated_title}
        Brand: {brand}
        Attributes: {json.dumps(attributes)}

        Requirements:
        - Each bullet max 255 characters
        - Focus on benefits, not just features
        - Use active voice

        Return as JSON array with key "bullets".
        """

        bullets_response = self.llm_client.generate(
            prompt=bullets_prompt,
            product_id=str(product.id),
            brand=brand
        )

        try:
            bullets_data = json.loads(bullets_response)
            bullets = bullets_data.get("bullets", [])
        except json.JSONDecodeError:
            bullets = [
                f"Premium {title} from {brand}",
                f"Made with {attributes.get('material', 'quality materials')}",
                "Durable and long-lasting construction",
                "Easy to use and maintain",
                "Backed by manufacturer warranty"
            ]

        # Generate description
        description_prompt = f"""
        Write a compelling product description:

        Title: {generated_title}
        Brand: {brand}
        Key Features: {', '.join(bullets[:3])}

        Requirements:
        - 2-3 paragraphs
        - Engaging and informative
        - Highlight benefits
        - Maximum 2000 characters

        Return only the description.
        """

        description = self.llm_client.generate(
            prompt=description_prompt,
            product_id=str(product.id),
            brand=brand,
            product_type=title
        )

        enriched_content = {
            "title": generated_title.strip()[:200],
            "bullets": bullets[:5],
            "description": description.strip()[:2000],
            "attributes": attributes
        }

        return enriched_content

    def validation_node(
        self,
        product: Product,
        enriched_content: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        Node 4: Validation - Check marketplace rules

        Validates generated content against deterministic rules
        """
        logger.info(f"Validation node for product {product.id}")

        errors = []
        warnings = []

        # Validate title
        title = enriched_content.get("title", "")
        if len(title) > 200:
            errors.append("Title exceeds 200 characters")
        if len(title) < 10:
            errors.append("Title too short (minimum 10 characters)")
        if not title:
            errors.append("Title is required")

        # Validate bullets
        bullets = enriched_content.get("bullets", [])
        if len(bullets) < 3:
            warnings.append("Fewer than 3 bullet points")
        if len(bullets) > 5:
            errors.append("More than 5 bullet points (Amazon limit)")

        for i, bullet in enumerate(bullets):
            if len(bullet) > 255:
                errors.append(f"Bullet {i+1} exceeds 255 characters")

        # Validate description
        description = enriched_content.get("description", "")
        if len(description) > 2000:
            errors.append("Description exceeds 2000 characters")
        if len(description) < 50:
            warnings.append("Description is very short")

        # Determine status
        if errors:
            status = ValidationStatus.FAIL
        elif warnings:
            status = ValidationStatus.WARN
        else:
            status = ValidationStatus.PASS

        return {
            "status": status,
            "errors": errors,
            "warnings": warnings
        }

    def _hash_prompt(self, content: Dict[str, Any]) -> str:
        """Generate hash of enriched content for provenance"""
        content_str = json.dumps(content, sort_keys=True)
        return hashlib.sha256(content_str.encode()).hexdigest()[:16]
