"""
agents/parser_agent.py — Agent 1: Product Parser

Responsibility : Convert raw product dict → validated ProductModel
Input          : Raw dict (from main pipeline)
Output         : AgentMessage { product: ProductModel }
"""

from models import ProductModel, AgentMessage


class ParserAgent:
    NAME = "ParserAgent"

    def run(self, raw_data: dict) -> AgentMessage:
        try:
            product = ProductModel(
                name=raw_data["product_name"],
                concentration=raw_data.get("concentration"),
                skin_type=[s.strip() for s in raw_data["skin_type"].split(",")],
                key_ingredients=[i.strip() for i in raw_data["key_ingredients"].split(",")],
                benefits=[b.strip() for b in raw_data["benefits"].split(",")],
                how_to_use=raw_data["how_to_use"],
                side_effects=raw_data["side_effects"],
                price_inr=float(str(raw_data["price"]).replace("₹", "").replace(",", "").strip()),
            )
            return AgentMessage(
                sender=self.NAME,
                receiver="ContentBlockAgent",
                payload={"product": product},
            )
        except KeyError as e:
            return AgentMessage(
                sender=self.NAME,
                receiver="ContentBlockAgent",
                payload={},
                status="error",
                error=f"Missing field: {e}",
            )
