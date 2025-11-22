"""
LLM Client Abstraction Layer

Supports multiple providers: local (deterministic stub), openai, anthropic
"""
import hashlib
import json
from typing import Dict, Any, List, Optional, Generator
from app.core.config import settings
import logging

logger = logging.getLogger(__name__)


class LLMClient:
    """LLM Client with provider abstraction"""

    def __init__(self, provider: Optional[str] = None):
        self.provider = provider or settings.LLM_PROVIDER
        self._init_provider()

    def _init_provider(self):
        """Initialize the selected provider"""
        if self.provider == "openai":
            try:
                import openai
                self.client = openai.OpenAI(api_key=settings.OPENAI_API_KEY)
            except ImportError:
                raise ImportError("openai package not installed")
        elif self.provider == "anthropic":
            try:
                import anthropic
                self.client = anthropic.Anthropic(api_key=settings.ANTHROPIC_API_KEY)
            except ImportError:
                raise ImportError("anthropic package not installed")
        elif self.provider == "local":
            self.client = LocalStubLLM()
        else:
            raise ValueError(f"Unsupported LLM provider: {self.provider}")

    def generate(
        self,
        prompt: str,
        system_prompt: Optional[str] = None,
        temperature: float = None,
        max_tokens: int = None,
        **kwargs
    ) -> str:
        """
        Generate text completion

        Args:
            prompt: User prompt
            system_prompt: System prompt (optional)
            temperature: Sampling temperature
            max_tokens: Maximum tokens to generate
            **kwargs: Additional provider-specific arguments

        Returns:
            Generated text
        """
        temperature = temperature or settings.LLM_TEMPERATURE
        max_tokens = max_tokens or settings.LLM_MAX_TOKENS

        if self.provider == "openai":
            return self._generate_openai(prompt, system_prompt, temperature, max_tokens, **kwargs)
        elif self.provider == "anthropic":
            return self._generate_anthropic(prompt, system_prompt, temperature, max_tokens, **kwargs)
        elif self.provider == "local":
            return self._generate_local(prompt, system_prompt, temperature, max_tokens, **kwargs)

    def _generate_openai(
        self,
        prompt: str,
        system_prompt: Optional[str],
        temperature: float,
        max_tokens: int,
        **kwargs
    ) -> str:
        """Generate using OpenAI"""
        messages = []
        if system_prompt:
            messages.append({"role": "system", "content": system_prompt})
        messages.append({"role": "user", "content": prompt})

        response = self.client.chat.completions.create(
            model=kwargs.get("model", settings.LLM_MODEL),
            messages=messages,
            temperature=temperature,
            max_tokens=max_tokens,
        )
        return response.choices[0].message.content

    def _generate_anthropic(
        self,
        prompt: str,
        system_prompt: Optional[str],
        temperature: float,
        max_tokens: int,
        **kwargs
    ) -> str:
        """Generate using Anthropic"""
        response = self.client.messages.create(
            model=kwargs.get("model", "claude-3-sonnet-20240229"),
            system=system_prompt or "",
            messages=[{"role": "user", "content": prompt}],
            temperature=temperature,
            max_tokens=max_tokens,
        )
        return response.content[0].text

    def _generate_local(
        self,
        prompt: str,
        system_prompt: Optional[str],
        temperature: float,
        max_tokens: int,
        **kwargs
    ) -> str:
        """Generate using local stub"""
        return self.client.generate(prompt, system_prompt, **kwargs)

    def batch_generate(self, prompts: List[str], **kwargs) -> List[str]:
        """Generate completions for multiple prompts"""
        return [self.generate(prompt, **kwargs) for prompt in prompts]


class LocalStubLLM:
    """
    Deterministic local LLM stub for testing and development

    Returns canned outputs based on hashing the input to ensure reproducibility
    """

    def generate(
        self,
        prompt: str,
        system_prompt: Optional[str] = None,
        **kwargs
    ) -> str:
        """Generate deterministic output based on prompt hash"""

        # Determine the task type from prompt keywords
        prompt_lower = prompt.lower()

        # Product title generation
        if "title" in prompt_lower and "product" in prompt_lower:
            product_id = kwargs.get("product_id", "default")
            seed = self._hash_seed(f"title_{product_id}")
            return self._generate_title(seed, kwargs)

        # Product bullets generation
        elif "bullet" in prompt_lower:
            product_id = kwargs.get("product_id", "default")
            seed = self._hash_seed(f"bullets_{product_id}")
            return self._generate_bullets(seed, kwargs)

        # Product description generation
        elif "description" in prompt_lower:
            product_id = kwargs.get("product_id", "default")
            seed = self._hash_seed(f"description_{product_id}")
            return self._generate_description(seed, kwargs)

        # Attribute classification
        elif "attribute" in prompt_lower or "classify" in prompt_lower:
            product_id = kwargs.get("product_id", "default")
            seed = self._hash_seed(f"attributes_{product_id}")
            return self._generate_attributes(seed, kwargs)

        # CXO executive summary
        elif "executive" in prompt_lower or "summary" in prompt_lower or "cxo" in prompt_lower:
            return self._generate_executive_summary(kwargs)

        # Default response
        else:
            return "This is a local stub response. Configure a real LLM provider for production use."

    def _hash_seed(self, input_str: str) -> int:
        """Generate deterministic seed from string"""
        return int(hashlib.md5(input_str.encode()).hexdigest()[:8], 16)

    def _generate_title(self, seed: int, context: Dict[str, Any]) -> str:
        """Generate product title"""
        brand = context.get("brand", "Premium")
        product_type = context.get("product_type", "Product")
        material = context.get("material", "Quality Material")

        # Deterministic variations based on seed
        variations = [
            f"{brand} {product_type} - {material} - Professional Grade",
            f"Premium {product_type} by {brand} - Made with {material}",
            f"{brand} Professional {product_type} - {material} Construction",
            f"High-Quality {product_type} - {brand} - {material}",
        ]

        return variations[seed % len(variations)]

    def _generate_bullets(self, seed: int, context: Dict[str, Any]) -> str:
        """Generate product bullet points as JSON"""
        brand = context.get("brand", "Premium Brand")
        product_type = context.get("product_type", "Product")

        bullets = [
            f"Premium {product_type} designed for professional use",
            f"Manufactured by {brand} with strict quality control",
            "Durable construction ensures long-lasting performance",
            "Easy to use with intuitive design features",
            "Backed by manufacturer warranty and customer support"
        ]

        # Vary the bullets based on seed
        selected_bullets = bullets[:3 + (seed % 3)]

        return json.dumps({"bullets": selected_bullets})

    def _generate_description(self, seed: int, context: Dict[str, Any]) -> str:
        """Generate product description"""
        brand = context.get("brand", "Premium Brand")
        product_type = context.get("product_type", "Product")

        descriptions = [
            f"Experience excellence with this {product_type} from {brand}. "
            f"Engineered for performance and built to last, this product combines "
            f"innovative design with superior craftsmanship. Ideal for both "
            f"professional and personal use.",

            f"Discover the quality of {brand} with this exceptional {product_type}. "
            f"Featuring advanced construction and premium materials, this item "
            f"delivers outstanding results. Perfect for demanding applications.",

            f"This {product_type} from {brand} represents the pinnacle of quality "
            f"and performance. Meticulously crafted with attention to detail, "
            f"it offers reliability and excellence in every use.",
        ]

        return descriptions[seed % len(descriptions)]

    def _generate_attributes(self, seed: int, context: Dict[str, Any]) -> str:
        """Generate product attributes as JSON"""
        attributes = {
            "color": ["Black", "White", "Gray", "Blue", "Red"][seed % 5],
            "material": ["Plastic", "Metal", "Wood", "Composite", "Fabric"][seed % 5],
            "size": ["Small", "Medium", "Large", "X-Large"][seed % 4],
            "weight_category": ["Lightweight", "Standard", "Heavy-duty"][seed % 3],
        }

        return json.dumps(attributes)

    def _generate_executive_summary(self, context: Dict[str, Any]) -> str:
        """Generate CXO executive summary as JSON"""
        summary = {
            "summary": "Overall business performance is strong with positive trends across key metrics. "
                      "Product listings show 85% approval rate on Amazon, with top-performing categories "
                      "in Electronics and Home & Garden. Inventory turnover has improved by 12% this quarter.",
            "recommendations": [
                "Focus on expanding high-performing Electronics category with 5-10 new SKUs",
                "Address the 15% listing rejection rate by improving product attribute completeness",
                "Increase investment in marketplace advertising for underperforming categories",
                "Implement automated repricing for competitive products"
            ],
            "evidence_links": [
                {"title": "Top Products Report", "url": "/reports/top-products"},
                {"title": "Listing Performance Dashboard", "url": "/dashboards/listings"},
                {"title": "Inventory Analysis", "url": "/reports/inventory"}
            ],
            "confidence_score": 0.87
        }

        return json.dumps(summary)


# Singleton instance
_llm_client = None


def get_llm_client() -> LLMClient:
    """Get or create LLM client singleton"""
    global _llm_client
    if _llm_client is None:
        _llm_client = LLMClient()
    return _llm_client
