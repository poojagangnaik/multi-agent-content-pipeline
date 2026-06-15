"""
agents/output_agent.py — Agent 5: Output Writer

Responsibility : Validate assembled pages → write clean JSON to output/
Input          : AgentMessage { pages: { faq, product, comparison } }
Output         : AgentMessage { files_written: List[str] }
"""

import json
import os
from models import AgentMessage


OUTPUT_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "output")

FILE_MAP = {
    "faq": "faq.json",
    "product": "product_page.json",
    "comparison": "comparison_page.json",
}


class OutputAgent:
    NAME = "OutputAgent"

    def _validate(self, page: dict, page_type: str) -> list:
        """Returns list of validation errors (empty = valid)."""
        errors = []
        if page.get("page_type") != page_type:
            errors.append(f"page_type mismatch: expected {page_type}, got {page.get('page_type')}")
        if not page.get("generated_at"):
            errors.append("Missing generated_at timestamp")
        return errors

    def run(self, message: AgentMessage) -> AgentMessage:
        os.makedirs(OUTPUT_DIR, exist_ok=True)
        pages: dict = message.payload["pages"]
        files_written = []
        errors = []

        for page_key, filename in FILE_MAP.items():
            page = pages.get(page_key, {})
            validation_errors = self._validate(page, page_key)

            if validation_errors:
                errors.append({page_key: validation_errors})
                continue

            filepath = os.path.join(OUTPUT_DIR, filename)
            with open(filepath, "w", encoding="utf-8") as f:
                json.dump(page, f, indent=2, ensure_ascii=False)

            files_written.append(filepath)
            print(f"[OutputAgent] ✅  Written: {filename}")

        status = "ok" if not errors else "partial"
        return AgentMessage(
            sender=self.NAME,
            receiver="Orchestrator",
            payload={"files_written": files_written, "validation_errors": errors},
            status=status,
        )
