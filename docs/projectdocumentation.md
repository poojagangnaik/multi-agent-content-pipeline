# Kasparro — Multi-Agent Content Generation System
**Project Documentation**

---

## Problem Statement

Given a single structured product dataset (a skincare serum), design and implement a modular agentic system that autonomously generates three machine-readable content pages: an FAQ page, a Product Description page, and a Comparison page — all as clean, validated JSON.

The system must demonstrate clear agent boundaries, an explicit orchestration graph, reusable content logic blocks, a template engine of its own design, and structured output — not a monolithic GPT wrapper.

---

## Solution Overview

The system implements a **5-agent linear DAG pipeline** orchestrated by a central `Orchestrator`. Each agent has a single responsibility, communicates via a standard `AgentMessage` envelope, and shares no global state with its siblings.

```
RAW_DATA → [ParserAgent] → [ContentBlockAgent] → [QuestionAgent] → [TemplateAgent] → [OutputAgent]
```

**Output:** Three validated JSON files written to `output/`:
- `faq.json` — 17 categorised Q&A pairs
- `product_page.json` — full structured product description
- `comparison_page.json` — side-by-side comparison with a fictional competitor

---

## Scope & Assumptions

**In scope:**
- Pure rule-based agent logic (no LLM calls required)
- All content derived exclusively from the provided product dataset
- Fictional Product B (`LuminaX Vitamin C Brightening Serum`) is hardcoded in the TemplateAgent as a structured competitor
- System is designed to accept any product of this schema, not just GlowBoost

**Assumptions:**
- One product = one pipeline run
- "Agents" are defined by responsibility boundary, not by separate processes or HTTP services
- The template engine is a Python-native definition (structured dicts), not a Jinja/Mustache wrapper
- Content blocks are pure functions: same input always produces the same output

**Out of scope:**
- UI or web rendering
- LLM-based generation
- External API calls or web research
- Multi-product batch runs (extensible but not implemented)

---

## System Design

### Architecture: Linear DAG Pipeline

```
┌─────────────────────────────────────────────────────────────────┐
│                        Orchestrator                             │
│   Drives the pipeline; passes AgentMessage between agents       │
└──────────────────────────┬──────────────────────────────────────┘
                           │ raw dict
                           ▼
              ┌────────────────────────┐
              │      ParserAgent       │
              │  raw dict → ProductModel│
              └────────────┬───────────┘
                           │ ProductModel
                           ▼
              ┌────────────────────────────┐
              │    ContentBlockAgent       │
              │  ProductModel → 6 Blocks   │
              │  (benefits, usage,         │
              │   ingredients, safety,     │
              │   pricing, skin_type)      │
              └────────────┬───────────────┘
                           │ ProductModel + Blocks
                           ▼
              ┌────────────────────────────┐
              │      QuestionAgent         │
              │  ProductModel + Blocks     │
              │  → 17 categorised Q&As     │
              └────────────┬───────────────┘
                           │ ProductModel + Blocks + Questions
                           ▼
              ┌────────────────────────────┐
              │      TemplateAgent         │
              │  Reads template defs →     │
              │  Pulls blocks →            │
              │  Assembles 3 pages         │
              └────────────┬───────────────┘
                           │ { faq, product, comparison }
                           ▼
              ┌────────────────────────────┐
              │      OutputAgent           │
              │  Validates + writes JSON   │
              └────────────────────────────┘
```

---

### Agent Definitions

#### 1. ParserAgent
| | |
|---|---|
| **Input** | Raw Python dict (from Orchestrator) |
| **Output** | `AgentMessage { product: ProductModel }` |
| **Responsibility** | Validate and normalise raw data into a typed `ProductModel`. Splits comma-separated strings into lists, strips currency symbols from price, applies defaults. |
| **Fails on** | Missing required fields (propagates `status: error`) |

#### 2. ContentBlockAgent
| | |
|---|---|
| **Input** | `AgentMessage { product: ProductModel }` |
| **Output** | `AgentMessage { product, blocks: List[ContentBlock] }` |
| **Responsibility** | Apply 6 logic rules to transform product data into reusable `ContentBlock` objects. No template awareness. |

**Logic Blocks:**
| Block | Rule Applied |
|---|---|
| `generate_benefits_block` | Enumerates benefits with role-specific elaborations from a lookup table |
| `extract_usage_block` | Splits usage string by commas/keywords → structured step list |
| `extract_ingredients_block` | Annotates each ingredient with its dermatological role and concentration |
| `generate_safety_block` | Derives warnings from side_effects field via keyword matching |
| `generate_pricing_block` | Computes per-drop cost, formats display price, assigns value signal |
| `generate_skin_type_block` | Builds suitability matrix including "not recommended for" list |
| `compare_ingredients_block` | Set-diff of ingredients between Product A and Product B (called lazily by TemplateAgent) |

#### 3. QuestionAgent
| | |
|---|---|
| **Input** | `AgentMessage { product, blocks }` |
| **Output** | `AgentMessage { product, blocks, questions: List[QuestionModel] }` |
| **Responsibility** | Generate 17 Q&A pairs across 5 categories using product fields and block data. All questions are derived from real product data — no hallucination. |

**Categories:** Informational (4), Usage (4), Safety (4), Purchase (2), Comparison (3)

#### 4. TemplateAgent
| | |
|---|---|
| **Input** | `AgentMessage { product, blocks, questions }` |
| **Output** | `AgentMessage { pages: { faq, product, comparison } }` |
| **Responsibility** | Read template definitions from `templates/template_definitions.py`, pull the required blocks for each template, and assemble the final page dicts. No content logic lives here. |

**Templates:**
| Template | ID | Key Rules |
|---|---|---|
| FAQ Page | `FAQ_PAGE_V1` | Group by category in defined order; min 5 Q&As |
| Product Page | `PRODUCT_PAGE_V1` | Tagline = `action verb + benefit + skin type`; hero max 12 words |
| Comparison Page | `COMPARISON_PAGE_V1` | 6 comparison axes with objective winner scoring; verdict ≤ 60 words |

#### 5. OutputAgent
| | |
|---|---|
| **Input** | `AgentMessage { pages }` |
| **Output** | `AgentMessage { files_written, validation_errors }` |
| **Responsibility** | Validate each page (correct `page_type`, presence of `generated_at`), write to `output/*.json`, report results. |

---

### Communication Contract

All inter-agent communication uses a single `AgentMessage` dataclass:

```python
@dataclass
class AgentMessage:
    sender: str
    receiver: str
    payload: dict
    status: str = "ok"    # "ok" | "error"
    error: Optional[str] = None
```

Agents never call each other directly — the Orchestrator drives the pipeline and short-circuits on any `status: error`.

---

### Template Engine Design

Templates are **declarative Python dicts** (not string templates) that specify:

```python
{
  "template_id": "FAQ_PAGE_V1",
  "required_blocks": [...],      # which ContentBlocks must exist
  "required_fields": [...],      # which ProductModel fields are needed
  "output_schema": {...},        # shape of the output JSON
  "rules": {...},                # transformation rules (grouping, limits, formats)
}
```

The `TemplateAgent` reads these at runtime and composes blocks accordingly. Templates contain **no Python logic** — they are pure data specifications.

---

### Data Flow Summary

```
raw dict
  └─▶ ProductModel
        └─▶ ContentBlock × 7
              ├─▶ QuestionModel × 17
              └─▶ Pages
                    ├─▶ faq.json
                    ├─▶ product_page.json
                    └─▶ comparison_page.json
```

---

## Repository Structure

```
kasparro-ai-agentic-content-generation-system/
│
├── orchestrator.py              # DAG pipeline runner + raw input data
├── models.py                    # Typed data models (ProductModel, AgentMessage, etc.)
│
├── agents/
│   ├── parser_agent.py          # Agent 1: raw dict → ProductModel
│   ├── content_block_agent.py   # Agent 2: ProductModel → ContentBlocks (logic blocks)
│   ├── question_agent.py        # Agent 3: → 17 Q&A pairs
│   ├── template_agent.py        # Agent 4: blocks + templates → 3 pages
│   └── output_agent.py          # Agent 5: validate + write JSON
│
├── templates/
│   └── template_definitions.py  # FAQ, Product, Comparison template definitions
│
├── output/
│   ├── faq.json
│   ├── product_page.json
│   └── comparison_page.json
│
└── docs/
    └── projectdocumentation.md
```

---

## Running the System

```bash
python orchestrator.py
```

Output appears in `output/`. The system is self-contained; no external dependencies or API keys required.

To adapt for a new product, replace the `RAW_PRODUCT_DATA` dict in `orchestrator.py` with any product following the same schema.
