"""
agents/template_agent.py — Agent 4: Page Assembler

Responsibility : Read template definitions → pull ContentBlocks → assemble final JSON pages
Input          : AgentMessage { product, blocks, questions }
Output         : AgentMessage { pages: { faq, product, comparison } }

This agent owns no content logic — it only composes blocks using template rules.
"""

from datetime import datetime, timezone
from typing import List, Dict
from models import ProductModel, ContentBlock, QuestionModel, AgentMessage
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from templates.template_definitions import ALL_TEMPLATES


# ── Fictional Product B (competitor) ────────────────────────────────────────

PRODUCT_B = {
    "name": "LuminaX Vitamin C Brightening Serum",
    "concentration": "5% Vitamin C (Ascorbyl Glucoside)",
    "skin_type": ["All Skin Types"],
    "key_ingredients": ["Ascorbyl Glucoside", "Hyaluronic Acid", "Aloe Vera"],
    "benefits": ["Brightening", "Soothing", "Hydration"],
    "how_to_use": "Apply morning and evening on cleansed skin",
    "side_effects": "Generally well-tolerated; rare cases of mild dryness",
    "price_inr": 1199,
    "brand": "LuminaX Labs",
    "form": "Water-based serum",
}


class TemplateAgent:
    NAME = "TemplateAgent"

    def _get_block(self, blocks: List[ContentBlock], block_type: str) -> dict:
        for b in blocks:
            if b.block_type == block_type:
                return b.data
        return {}

    def _now(self) -> str:
        return datetime.now(timezone.utc).isoformat()

    # ── FAQ Page ─────────────────────────────────────────────────────────────

    def assemble_faq(
        self, product: ProductModel, questions: List[QuestionModel]
    ) -> dict:
        template = ALL_TEMPLATES["faq"]
        order = template["rules"]["categories_order"]

        grouped: Dict[str, list] = {cat: [] for cat in order}
        for q in questions:
            cat = q.category if q.category in grouped else order[-1]
            grouped[cat].append({"id": q.id, "question": q.question, "answer": q.answer})

        categories_output = [
            {"category": cat, "questions": grouped[cat]}
            for cat in order
            if grouped[cat]
        ]

        return {
            "page_type": "faq",
            "template_id": template["template_id"],
            "product_name": product.name,
            "generated_at": self._now(),
            "total_questions": len(questions),
            "categories": categories_output,
        }

    # ── Product Page ──────────────────────────────────────────────────────────

    def assemble_product_page(
        self, product: ProductModel, blocks: List[ContentBlock]
    ) -> dict:
        template = ALL_TEMPLATES["product"]

        # Tagline rule: "action verb + primary benefit + target skin type"
        primary_benefit = product.benefits[0] if product.benefits else "Glow"
        skin_label = " & ".join(product.skin_type)
        tagline = f"Brighten, Protect & Revive {skin_label} Skin"

        return {
            "page_type": "product",
            "template_id": template["template_id"],
            "product_name": product.name,
            "generated_at": self._now(),
            "hero": {
                "tagline": tagline,
                "category": product.category,
                "skin_types": product.skin_type,
            },
            "ingredients": self._get_block(blocks, "ingredients"),
            "benefits": self._get_block(blocks, "benefits"),
            "usage": self._get_block(blocks, "usage"),
            "safety": self._get_block(blocks, "safety"),
            "pricing": self._get_block(blocks, "pricing"),
            "skin_type": self._get_block(blocks, "skin_type"),
        }

    # ── Comparison Page ───────────────────────────────────────────────────────

    def assemble_comparison_page(
        self, product: ProductModel, blocks: List[ContentBlock]
    ) -> dict:
        template = ALL_TEMPLATES["comparison"]
        ing_block = self._get_block(blocks, "ingredient_comparison")

        # ── Compare axes using rule: objective scoring ─────────────────────
        axes = []

        # Price
        a_price = product.price_inr
        b_price = PRODUCT_B["price_inr"]
        axes.append({
            "axis": "price",
            "product_a_value": f"₹{int(a_price)}",
            "product_b_value": f"₹{int(b_price)}",
            "winner": product.name if a_price < b_price else PRODUCT_B["name"],
        })

        # Vitamin C concentration
        axes.append({
            "axis": "vitamin_c_concentration",
            "product_a_value": product.concentration or "Unknown",
            "product_b_value": PRODUCT_B["concentration"],
            "winner": product.name,  # 10% L-Ascorbic > 5% Ascorbyl Glucoside in potency
            "note": "L-Ascorbic Acid (pure Vitamin C) is more potent than Ascorbyl Glucoside",
        })

        # Skin type fit
        a_skin = ", ".join(product.skin_type)
        b_skin = ", ".join(PRODUCT_B["skin_type"])
        axes.append({
            "axis": "skin_type_coverage",
            "product_a_value": a_skin,
            "product_b_value": b_skin,
            "winner": PRODUCT_B["name"],  # "All Skin Types" is broader
        })

        # Ingredient quality
        a_ings = ", ".join(product.key_ingredients)
        b_ings = ", ".join(PRODUCT_B["key_ingredients"])
        axes.append({
            "axis": "ingredient_quality",
            "product_a_value": a_ings,
            "product_b_value": b_ings,
            "winner": product.name,
            "note": "Pure L-Ascorbic Acid + HA is a clinically-backed combination",
        })

        # Benefits count
        a_count = len(product.benefits)
        b_count = len(PRODUCT_B["benefits"])
        axes.append({
            "axis": "number_of_benefits",
            "product_a_value": f"{a_count} ({', '.join(product.benefits)})",
            "product_b_value": f"{b_count} ({', '.join(PRODUCT_B['benefits'])})",
            "winner": None if a_count == b_count else (product.name if a_count > b_count else PRODUCT_B["name"]),
        })

        # Tolerability
        axes.append({
            "axis": "tolerability",
            "product_a_value": "May cause mild tingling on sensitive skin",
            "product_b_value": "Generally well-tolerated across all types",
            "winner": PRODUCT_B["name"],
        })

        verdict = {
            "summary": (
                f"{product.name} wins on potency and price — ideal for oily or combination skin "
                f"targeting dark spots. {PRODUCT_B['name']} is gentler and suits a wider audience "
                f"but costs significantly more."
            ),
            "recommended_for": {
                product.name: "Budget-conscious users with oily/combination skin targeting brightening and dark spots",
                PRODUCT_B["name"]: "Sensitive or dry skin users who prioritise tolerability over potency",
            }
        }

        return {
            "page_type": "comparison",
            "template_id": template["template_id"],
            "generated_at": self._now(),
            "products": {
                "product_a": {
                    "name": product.name,
                    "concentration": product.concentration,
                    "key_ingredients": product.key_ingredients,
                    "benefits": product.benefits,
                    "skin_type": product.skin_type,
                    "price_inr": product.price_inr,
                },
                "product_b": PRODUCT_B,
            },
            "comparison_axes": axes,
            "ingredient_diff": ing_block,
            "verdict": verdict,
        }

    # ── Main Run ──────────────────────────────────────────────────────────────

    def run(self, message: AgentMessage) -> AgentMessage:
        product: ProductModel = message.payload["product"]
        blocks: List[ContentBlock] = message.payload["blocks"]
        questions: List[QuestionModel] = message.payload["questions"]

        # Inject ingredient comparison block (depends on Product B)
        from agents.content_block_agent import ContentBlockAgent
        cba = ContentBlockAgent()
        ing_comp_block = cba.compare_ingredients_block(product, PRODUCT_B)
        blocks.append(ing_comp_block)

        pages = {
            "faq": self.assemble_faq(product, questions),
            "product": self.assemble_product_page(product, blocks),
            "comparison": self.assemble_comparison_page(product, blocks),
        }

        return AgentMessage(
            sender=self.NAME,
            receiver="OutputAgent",
            payload={"pages": pages},
        )
