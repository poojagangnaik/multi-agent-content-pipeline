"""
orchestrator.py — Pipeline Orchestrator

Implements a linear DAG pipeline:

  RAW_DATA
     │
     ▼
  [ParserAgent]          Parse & validate product data
     │
     ▼
  [ContentBlockAgent]    Generate reusable content blocks
     │
     ▼
  [QuestionAgent]        Generate 17 categorised Q&A pairs
     │
     ▼
  [TemplateAgent]        Assemble 3 pages using templates
     │
     ▼
  [OutputAgent]          Validate & write JSON files

Each agent:
  - receives an AgentMessage
  - performs exactly one responsibility
  - returns an AgentMessage to the next node
  - never shares global state with siblings
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from agents.parser_agent import ParserAgent
from agents.content_block_agent import ContentBlockAgent
from agents.question_agent import QuestionAgent
from agents.template_agent import TemplateAgent
from agents.output_agent import OutputAgent
from models import AgentMessage


# ── Raw Product Input ────────────────────────────────────────────────────────

RAW_PRODUCT_DATA = {
    "product_name": "GlowBoost Vitamin C Serum",
    "concentration": "10% Vitamin C",
    "skin_type": "Oily, Combination",
    "key_ingredients": "Vitamin C, Hyaluronic Acid",
    "benefits": "Brightening, Fades dark spots",
    "how_to_use": "Apply 2–3 drops in the morning before sunscreen",
    "side_effects": "Mild tingling for sensitive skin",
    "price": "₹699",
}


# ── DAG Pipeline ─────────────────────────────────────────────────────────────

PIPELINE = [
    ("ParserAgent",       ParserAgent()),
    ("ContentBlockAgent", ContentBlockAgent()),
    ("QuestionAgent",     QuestionAgent()),
    ("TemplateAgent",     TemplateAgent()),
    ("OutputAgent",       OutputAgent()),
]


def run_pipeline(raw_data: dict) -> AgentMessage:
    print("\n" + "═" * 55)
    print("  Kasparro — Multi-Agent Content Generation System")
    print("═" * 55)

    # Seed message for the first agent
    current_message = AgentMessage(
        sender="Orchestrator",
        receiver="ParserAgent",
        payload={"raw": raw_data},
    )

    for step_index, (name, agent) in enumerate(PIPELINE, 1):
        print(f"\n[Step {step_index}/5] Running {name}...")

        # Each agent has a different run() signature based on its position
        if name == "ParserAgent":
            current_message = agent.run(raw_data)
        else:
            current_message = agent.run(current_message)

        if current_message.status == "error":
            print(f"  ❌ {name} failed: {current_message.error}")
            return current_message

        print(f"  ✔  {name} completed.")

    print("\n" + "═" * 55)
    files = current_message.payload.get("files_written", [])
    print(f"  Pipeline complete. {len(files)} file(s) written to output/")
    for f in files:
        print(f"    → {os.path.basename(f)}")
    print("═" * 55 + "\n")

    return current_message


if __name__ == "__main__":
    result = run_pipeline(RAW_PRODUCT_DATA)
    sys.exit(0 if result.status in ("ok", "partial") else 1)
