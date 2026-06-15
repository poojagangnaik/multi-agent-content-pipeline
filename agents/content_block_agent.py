"""
agents/content_block_agent.py — Agent 2: Content Block Builder

Responsibility : Apply rule-based logic to ProductModel → reusable ContentBlocks
Input          : AgentMessage { product: ProductModel }
Output         : AgentMessage { blocks: List[ContentBlock] }

Each block is a self-contained, composable unit of copy/data that templates consume.
"""

from models import ProductModel, ContentBlock, AgentMessage
from typing import List


class ContentBlockAgent:
    NAME = "ContentBlockAgent"

    # ── Logic Blocks ────────────────────────────────────────────────────────

    def generate_benefits_block(self, product: ProductModel) -> ContentBlock:
        """Rule: enumerate benefits with descriptive elaboration."""
        elaborations = {
            "Brightening": "Visibly evens skin tone and adds a natural radiance over time.",
            "Fades dark spots": "Targets hyperpigmentation and post-acne marks with consistent use.",
            "Anti-aging": "Stimulates collagen production to reduce fine lines.",
            "Hydration": "Locks in moisture for plumper, smoother skin.",
            "Antioxidant protection": "Shields against environmental damage and free radicals.",
        }
        items = []
        for b in product.benefits:
            items.append({
                "benefit": b,
                "description": elaborations.get(b, f"Delivers {b.lower()} effects with regular use.")
            })
        return ContentBlock(block_type="benefits", data={"items": items})

    def extract_usage_block(self, product: ProductModel) -> ContentBlock:
        """Rule: parse usage string → structured steps."""
        raw = product.how_to_use
        # Heuristic step splitter (comma / 'then' / 'before')
        import re
        parts = re.split(r",|then |before ", raw, flags=re.IGNORECASE)
        steps = [p.strip().capitalize() for p in parts if p.strip()]
        return ContentBlock(block_type="usage", data={
            "raw": raw,
            "steps": steps,
            "best_time": "Morning" if "morning" in raw.lower() else "Any time",
        })

    def extract_ingredients_block(self, product: ProductModel) -> ContentBlock:
        """Rule: annotate each ingredient with its known role."""
        roles = {
            "Vitamin C": "Antioxidant — brightens and protects",
            "Hyaluronic Acid": "Humectant — draws moisture into the skin",
            "Niacinamide": "Anti-inflammatory — reduces redness and pores",
            "Retinol": "Cell-turnover agent — targets fine lines",
            "Glycolic Acid": "Exfoliant — unclogs pores and resurfaces",
        }
        annotated = []
        for ing in product.key_ingredients:
            annotated.append({
                "ingredient": ing,
                "role": roles.get(ing, "Active compound"),
                "concentration": product.concentration if ing == product.key_ingredients[0] else None,
            })
        return ContentBlock(block_type="ingredients", data={"items": annotated})

    def generate_safety_block(self, product: ProductModel) -> ContentBlock:
        """Rule: derive safety guidance from side_effects + skin_type."""
        warnings = []
        if "sensitive" in product.side_effects.lower():
            warnings.append("Patch test on inner wrist before first use if you have sensitive skin.")
        if "tingling" in product.side_effects.lower():
            warnings.append("Mild tingling upon application is normal; discontinue if burning persists.")
        warnings.append("Always follow with SPF 30+ sunscreen when using Vitamin C in the morning.")
        return ContentBlock(block_type="safety", data={
            "side_effects": product.side_effects,
            "warnings": warnings,
            "suitable_for": product.skin_type,
        })

    def generate_pricing_block(self, product: ProductModel) -> ContentBlock:
        """Rule: format price and derive value signals."""
        per_drop_cost = round(product.price_inr / 90, 2)   # ~90 drops per 30ml bottle
        return ContentBlock(block_type="pricing", data={
            "price": product.price_inr,
            "currency": product.currency,
            "display": f"₹{int(product.price_inr)}",
            "per_drop_cost": f"₹{per_drop_cost}",
            "value_signal": "Budget-friendly" if product.price_inr < 1000 else "Premium",
        })

    def generate_skin_type_block(self, product: ProductModel) -> ContentBlock:
        """Rule: describe skin type suitability."""
        not_recommended = []
        if "Oily" in product.skin_type or "Combination" in product.skin_type:
            not_recommended.append("Very dry skin (may need extra moisturiser alongside)")
        return ContentBlock(block_type="skin_type", data={
            "recommended_for": product.skin_type,
            "not_recommended_for": not_recommended,
        })

    def compare_ingredients_block(
        self, product_a: ProductModel, product_b: dict
    ) -> ContentBlock:
        """Rule: diff ingredients between two products."""
        a_set = set(product_a.key_ingredients)
        b_set = set(product_b["key_ingredients"])
        return ContentBlock(block_type="ingredient_comparison", data={
            "shared": list(a_set & b_set),
            "only_in_a": list(a_set - b_set),
            "only_in_b": list(b_set - a_set),
        })

    # ── Main Run ─────────────────────────────────────────────────────────────

    def run(self, message: AgentMessage) -> AgentMessage:
        product: ProductModel = message.payload["product"]

        blocks: List[ContentBlock] = [
            self.generate_benefits_block(product),
            self.extract_usage_block(product),
            self.extract_ingredients_block(product),
            self.generate_safety_block(product),
            self.generate_pricing_block(product),
            self.generate_skin_type_block(product),
        ]

        return AgentMessage(
            sender=self.NAME,
            receiver="QuestionAgent",
            payload={"product": product, "blocks": blocks},
        )
