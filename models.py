"""
models.py — Internal data models for the content generation system.
All agents communicate using these typed structures.
"""

from dataclasses import dataclass, field
from typing import List, Optional


@dataclass
class ProductModel:
    """Parsed internal representation of a product."""
    name: str
    concentration: Optional[str]
    skin_type: List[str]
    key_ingredients: List[str]
    benefits: List[str]
    how_to_use: str
    side_effects: str
    price_inr: float
    currency: str = "INR"
    category: str = "Skincare Serum"


@dataclass
class QuestionModel:
    id: str
    category: str          # Informational | Safety | Usage | Purchase | Comparison
    question: str
    answer: str


@dataclass
class ContentBlock:
    """A reusable, composable unit of generated content."""
    block_type: str        # e.g. "benefits", "usage", "ingredients", "safety"
    data: dict             # structured key-value payload


@dataclass
class AgentMessage:
    """Standard envelope passed between agents."""
    sender: str
    receiver: str
    payload: dict
    status: str = "ok"     # ok | error
    error: Optional[str] = None
