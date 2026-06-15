"""
agents/question_agent.py — Agent 3: Question Generator

Responsibility : Generate 15+ categorized Q&A pairs from ProductModel + ContentBlocks
Input          : AgentMessage { product, blocks }
Output         : AgentMessage { product, blocks, questions }

No LLM needed — pure rule-based generation from structured data fields.
"""

from models import ProductModel, ContentBlock, QuestionModel, AgentMessage
from typing import List, Dict


class QuestionAgent:
    NAME = "QuestionAgent"

    def _get_block(self, blocks: List[ContentBlock], block_type: str) -> dict:
        for b in blocks:
            if b.block_type == block_type:
                return b.data
        return {}

    def generate_questions(
        self, product: ProductModel, blocks: List[ContentBlock]
    ) -> List[QuestionModel]:

        benefits_data = self._get_block(blocks, "benefits")
        usage_data    = self._get_block(blocks, "usage")
        safety_data   = self._get_block(blocks, "safety")
        pricing_data  = self._get_block(blocks, "pricing")
        skin_data     = self._get_block(blocks, "skin_type")
        ing_data      = self._get_block(blocks, "ingredients")

        benefit_list  = ", ".join(b["benefit"] for b in benefits_data.get("items", []))
        skin_types    = ", ".join(skin_data.get("recommended_for", []))
        ingredient_names = ", ".join(i["ingredient"] for i in ing_data.get("items", []))
        warnings      = " ".join(safety_data.get("warnings", []))

        questions: List[QuestionModel] = [

            # ── Informational ──────────────────────────────────────────────
            QuestionModel(
                id="Q01", category="Informational",
                question=f"What is {product.name}?",
                answer=(
                    f"{product.name} is a {product.category} with {product.concentration} "
                    f"designed for {skin_types} skin. It delivers key benefits including "
                    f"{benefit_list} using active ingredients like {ingredient_names}."
                ),
            ),
            QuestionModel(
                id="Q02", category="Informational",
                question=f"What does {product.concentration} mean?",
                answer=(
                    f"It means {product.concentration} of the formula is pure Vitamin C. "
                    f"This is considered an effective mid-range concentration — strong enough "
                    f"to deliver visible brightening results while remaining tolerable for most skin types."
                ),
            ),
            QuestionModel(
                id="Q03", category="Informational",
                question=f"What are the key ingredients in {product.name}?",
                answer=(
                    f"{product.name} contains {ingredient_names}. "
                    + " ".join(
                        f"{i['ingredient']} acts as a {i['role']}."
                        for i in ing_data.get("items", [])
                    )
                ),
            ),
            QuestionModel(
                id="Q04", category="Informational",
                question=f"What skin concerns does {product.name} address?",
                answer=(
                    f"{product.name} targets: {benefit_list}. "
                    f"It is particularly effective against hyperpigmentation and uneven skin tone "
                    f"when used consistently over 4–6 weeks."
                ),
            ),

            # ── Usage ──────────────────────────────────────────────────────
            QuestionModel(
                id="Q05", category="Usage",
                question=f"How do I apply {product.name}?",
                answer=(
                    f"Apply {product.how_to_use}. "
                    f"Use 2–3 drops on cleansed skin and gently pat (do not rub) until absorbed."
                ),
            ),
            QuestionModel(
                id="Q06", category="Usage",
                question=f"Can I use {product.name} at night?",
                answer=(
                    f"{product.name} is formulated for morning use to maximise its antioxidant "
                    f"protective effect. Vitamin C oxidises with prolonged light exposure, so pairing "
                    f"it with SPF in the morning gives the best results. Nighttime use is possible "
                    f"but less optimal."
                ),
            ),
            QuestionModel(
                id="Q07", category="Usage",
                question=f"Can I layer {product.name} with other serums?",
                answer=(
                    f"Yes. Apply {product.name} first (thinnest consistency), then follow with "
                    f"moisturiser and SPF. Avoid layering directly with AHAs/BHAs or niacinamide "
                    f"in the same step, as these can reduce Vitamin C efficacy. Use them at different times."
                ),
            ),
            QuestionModel(
                id="Q08", category="Usage",
                question=f"How many drops of {product.name} should I use per application?",
                answer=(
                    f"The recommended amount is 2–3 drops per application. Using more does not "
                    f"increase efficacy and can lead to product wastage. A 30ml bottle typically "
                    f"lasts 2–3 months with daily morning use."
                ),
            ),

            # ── Safety ─────────────────────────────────────────────────────
            QuestionModel(
                id="Q09", category="Safety",
                question=f"Is {product.name} safe for sensitive skin?",
                answer=(
                    f"{product.name} is formulated for {skin_types} skin types. "
                    f"If you have sensitive skin: {warnings} "
                    f"If irritation persists beyond 3 days, discontinue use."
                ),
            ),
            QuestionModel(
                id="Q10", category="Safety",
                question=f"Why do I feel a tingling sensation after using {product.name}?",
                answer=(
                    f"Mild tingling is a normal response to Vitamin C's low pH formulation, "
                    f"which is necessary for it to be active on the skin. This usually fades within "
                    f"1–2 minutes. If you experience burning or redness that persists, wash off and "
                    f"consult a dermatologist."
                ),
            ),
            QuestionModel(
                id="Q11", category="Safety",
                question=f"Do I need to wear sunscreen after using {product.name}?",
                answer=(
                    f"Yes — this is mandatory. Vitamin C can make your skin temporarily more "
                    f"photosensitive. Always apply SPF 30 or higher as the last step after "
                    f"{product.name} in your morning routine."
                ),
            ),
            QuestionModel(
                id="Q12", category="Safety",
                question=f"Can pregnant or breastfeeding women use {product.name}?",
                answer=(
                    f"Topical Vitamin C and Hyaluronic Acid are generally considered safe during "
                    f"pregnancy and breastfeeding. However, always consult your OB-GYN or "
                    f"dermatologist before introducing new skincare products during pregnancy."
                ),
            ),

            # ── Purchase ───────────────────────────────────────────────────
            QuestionModel(
                id="Q13", category="Purchase",
                question=f"How much does {product.name} cost?",
                answer=(
                    f"{product.name} is priced at {pricing_data.get('display', '₹699')}. "
                    f"That works out to approximately {pricing_data.get('per_drop_cost', '₹7.77')} "
                    f"per drop — making it a {pricing_data.get('value_signal', 'budget-friendly')} "
                    f"option in the Vitamin C serum category."
                ),
            ),
            QuestionModel(
                id="Q14", category="Purchase",
                question=f"How long will one bottle of {product.name} last?",
                answer=(
                    f"With daily morning use of 2–3 drops, a standard 30ml bottle of "
                    f"{product.name} will last approximately 2–3 months, making the monthly "
                    f"cost well under ₹350."
                ),
            ),

            # ── Comparison ─────────────────────────────────────────────────
            QuestionModel(
                id="Q15", category="Comparison",
                question=f"How is {product.name} different from other Vitamin C serums?",
                answer=(
                    f"{product.name} combines Vitamin C with Hyaluronic Acid — a pairing that "
                    f"addresses both pigmentation and hydration simultaneously. Many budget serums "
                    f"contain only Vitamin C derivatives (like ascorbyl glucoside) rather than "
                    f"pure L-Ascorbic Acid, which is less potent. At ₹699, it offers "
                    f"dermatologist-grade actives at an accessible price point."
                ),
            ),
            QuestionModel(
                id="Q16", category="Comparison",
                question=f"Is {product.name} suitable for all skin types?",
                answer=(
                    f"{product.name} is specifically optimised for {skin_types} skin. "
                    f"Those with very dry or eczema-prone skin should look for a Vitamin C serum "
                    f"with a higher concentration of emollients. "
                    f"Normal skin types can use this product without issue."
                ),
            ),
            QuestionModel(
                id="Q17", category="Informational",
                question=f"When will I see results from using {product.name}?",
                answer=(
                    f"Most users notice an initial glow within the first 1–2 weeks. "
                    f"Significant fading of dark spots and overall brightening typically requires "
                    f"consistent daily use for 4–8 weeks. Results vary by skin type and baseline "
                    f"skin condition."
                ),
            ),
        ]

        return questions

    def run(self, message: AgentMessage) -> AgentMessage:
        product: ProductModel = message.payload["product"]
        blocks = message.payload["blocks"]
        questions = self.generate_questions(product, blocks)

        return AgentMessage(
            sender=self.NAME,
            receiver="TemplateAgent",
            payload={"product": product, "blocks": blocks, "questions": questions},
        )
