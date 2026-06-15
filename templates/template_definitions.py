"""
templates/template_definitions.py — Template Engine

Each template is a structured definition specifying:
  - required_blocks : which ContentBlocks it depends on
  - required_fields : what fields must exist in the product model
  - schema          : the output JSON shape (keys + rules)
  - rules           : transformation/formatting rules applied during assembly

Templates are pure data — they contain zero business logic themselves.
The TemplateAgent reads them and calls ContentBlocks to fill them.
"""

FAQ_TEMPLATE = {
    "template_id": "FAQ_PAGE_V1",
    "name": "FAQ Page",
    "description": "Categorised question-answer page for a product.",
    "required_blocks": ["benefits", "usage", "safety", "pricing", "skin_type"],
    "required_fields": ["name", "price_inr", "skin_type"],
    "output_schema": {
        "page_type": "faq",
        "product_name": "<string>",
        "generated_at": "<iso_datetime>",
        "total_questions": "<int>",
        "categories": [
            {
                "category": "<string>",
                "questions": [
                    {"id": "<string>", "question": "<string>", "answer": "<string>"}
                ]
            }
        ]
    },
    "rules": {
        "group_by": "category",
        "min_questions": 5,
        "answer_min_length": 30,
        "categories_order": ["Informational", "Usage", "Safety", "Purchase", "Comparison"],
    }
}

PRODUCT_PAGE_TEMPLATE = {
    "template_id": "PRODUCT_PAGE_V1",
    "name": "Product Description Page",
    "description": "Full structured product page for display or indexing.",
    "required_blocks": ["benefits", "usage", "ingredients", "safety", "pricing", "skin_type"],
    "required_fields": ["name", "concentration", "skin_type", "key_ingredients", "benefits",
                        "how_to_use", "side_effects", "price_inr"],
    "output_schema": {
        "page_type": "product",
        "product_name": "<string>",
        "generated_at": "<iso_datetime>",
        "hero": {
            "tagline": "<string>",
            "category": "<string>",
            "skin_types": "<list[string]>",
        },
        "ingredients": "<ContentBlock:ingredients>",
        "benefits": "<ContentBlock:benefits>",
        "usage": "<ContentBlock:usage>",
        "safety": "<ContentBlock:safety>",
        "pricing": "<ContentBlock:pricing>",
    },
    "rules": {
        "tagline_format": "action verb + primary benefit + target skin type",
        "hero_max_words": 12,
    }
}

COMPARISON_PAGE_TEMPLATE = {
    "template_id": "COMPARISON_PAGE_V1",
    "name": "Product Comparison Page",
    "description": "Side-by-side comparison between GlowBoost and a fictional competitor.",
    "required_blocks": ["benefits", "ingredients", "pricing", "skin_type"],
    "required_fields": ["name", "price_inr", "key_ingredients", "benefits", "skin_type"],
    "output_schema": {
        "page_type": "comparison",
        "generated_at": "<iso_datetime>",
        "products": {
            "product_a": "<ProductModel fields>",
            "product_b": "<fictional product dict>",
        },
        "comparison_axes": [
            {
                "axis": "<string>",
                "product_a_value": "<string>",
                "product_b_value": "<string>",
                "winner": "<string | null>",
            }
        ],
        "ingredient_diff": "<ContentBlock:ingredient_comparison>",
        "verdict": {
            "summary": "<string>",
            "recommended_for": {
                "product_a": "<string>",
                "product_b": "<string>",
            }
        }
    },
    "rules": {
        "axes": ["price", "concentration", "skin_type_fit", "ingredient_quality",
                 "hydration", "key_benefits"],
        "winner_rule": "objective score on each axis; null if tied",
        "verdict_max_words": 60,
    }
}

ALL_TEMPLATES = {
    "faq": FAQ_TEMPLATE,
    "product": PRODUCT_PAGE_TEMPLATE,
    "comparison": COMPARISON_PAGE_TEMPLATE,
}
