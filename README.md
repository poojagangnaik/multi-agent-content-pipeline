# Kasparro — Multi-Agent Content Generation System

> A modular, rule-based agentic pipeline that takes a single product dataset and autonomously generates three structured, machine-readable content pages — with zero LLM calls, zero shared state, and one responsibility per agent.

---

## What it does

Feed Kasparro a product dict. It outputs three validated JSON files:

| Output file | Contents |
|---|---|
| `output/faq.json` | 17 Q&A pairs across 5 categories |
| `output/product_page.json` | Full structured product description |
| `output/comparison_page.json` | Side-by-side comparison with a competitor product |

All content is derived deterministically from the input data — no hallucination, no API keys, no network calls.

---

## Architecture

The system is a **linear DAG pipeline** driven by a central `Orchestrator`. Each agent receives an `AgentMessage`, performs exactly one transformation, and passes a new `AgentMessage` to the next node. The Orchestrator short-circuits the pipeline on any `status: error`.

```mermaid
flowchart TD
    RAW["RAW_PRODUCT_DATA\n─────────────\nraw Python dict"]

    subgraph PIPELINE["  Orchestrator — Linear DAG  "]
        A1["ParserAgent\n─────────────\nraw dict → ProductModel\nValidates fields, splits\ncomma strings, strips currency"]
        A2["ContentBlockAgent\n─────────────\nProductModel → 6 ContentBlocks\nbenefits · usage · ingredients\nsafety · pricing · skin_type"]
        A3["QuestionAgent\n─────────────\nProductModel + Blocks → 17 Q&As\n5 categories: Informational,\nUsage, Safety, Purchase,\nComparison"]
        A4["TemplateAgent\n─────────────\nBlocks + Questions → 3 pages\nReads declarative template defs\nNo content logic lives here"]
        A5["OutputAgent\n─────────────\nValidates page_type +\ngenerated_at, writes\nJSON to output/"]
    end

    OUT1["output/faq.json"]
    OUT2["output/product_page.json"]
    OUT3["output/comparison_page.json"]

    RAW --> A1
    A1 -->|"AgentMessage { product }"| A2
    A2 -->|"AgentMessage { product, blocks }"| A3
    A3 -->|"AgentMessage { product, blocks, questions }"| A4
    A4 -->|"AgentMessage { pages }"| A5
    A5 --> OUT1
    A5 --> OUT2
    A5 --> OUT3
```

---

## Data flow

```
raw dict
  └─▶ ProductModel
        └─▶ ContentBlock × 6
              ├─▶ QuestionModel × 17
              └─▶ Pages × 3
                    ├─▶ faq.json
                    ├─▶ product_page.json
                    └─▶ comparison_page.json
```

---

## Agent reference

### 1. `ParserAgent`

| | |
|---|---|
| **Input** | Raw Python dict |
| **Output** | `AgentMessage { product: ProductModel }` |
| **Responsibility** | Validate required fields; split comma-separated strings into lists; strip currency symbols from price; apply defaults (`category`, `currency`). |
| **Fails on** | Any missing required field — propagates `status: error` and halts the pipeline. |

---

### 2. `ContentBlockAgent`

| | |
|---|---|
| **Input** | `AgentMessage { product }` |
| **Output** | `AgentMessage { product, blocks: List[ContentBlock] }` |
| **Responsibility** | Apply 6 pure rule-based functions to produce self-contained, reusable content units. No template awareness. Same input always produces the same output. |

**Logic blocks:**

| Block | Rule |
|---|---|
| `generate_benefits_block` | Maps each benefit to a description via a lookup table |
| `extract_usage_block` | Splits usage string into structured steps by comma/keyword |
| `extract_ingredients_block` | Annotates each ingredient with its dermatological role and concentration |
| `generate_safety_block` | Derives warnings from `side_effects` field via keyword matching |
| `generate_pricing_block` | Formats display price, computes per-drop cost (~90 drops/30ml), assigns value signal |
| `generate_skin_type_block` | Builds suitability matrix including a "not recommended for" list |
| `compare_ingredients_block` | Set-diff of ingredients between Product A and B (called lazily by `TemplateAgent`) |

---

### 3. `QuestionAgent`

| | |
|---|---|
| **Input** | `AgentMessage { product, blocks }` |
| **Output** | `AgentMessage { product, blocks, questions: List[QuestionModel] }` |
| **Responsibility** | Generate 17 Q&A pairs across 5 categories using product fields and block data. All answers are derived from real product data only. |

**Categories:**

| Category | Count |
|---|---|
| Informational | 4 + 1 (results timeline) |
| Usage | 4 |
| Safety | 4 |
| Purchase | 2 |
| Comparison | 3 |

---

### 4. `TemplateAgent`

| | |
|---|---|
| **Input** | `AgentMessage { product, blocks, questions }` |
| **Output** | `AgentMessage { pages: { faq, product, comparison } }` |
| **Responsibility** | Read declarative template definitions from `templates/template_definitions.py`, pull the required blocks for each template, and assemble the final page dicts. Zero content logic lives here. |

**Templates:**

| Template ID | Output | Key rules |
|---|---|---|
| `FAQ_PAGE_V1` | `faq.json` | Group by category in defined order; min 5 Q&As |
| `PRODUCT_PAGE_V1` | `product_page.json` | Tagline = `action verb + benefit + skin type`; hero max 12 words |
| `COMPARISON_PAGE_V1` | `comparison_page.json` | 6 comparison axes with objective winner scoring; verdict ≤ 60 words |

---

### 5. `OutputAgent`

| | |
|---|---|
| **Input** | `AgentMessage { pages }` |
| **Output** | `AgentMessage { files_written, validation_errors }` |
| **Responsibility** | Validate each page (correct `page_type`, presence of `generated_at`), write to `output/*.json`, report results. Returns `status: partial` if any page fails validation. |

---

## Communication contract

All inter-agent communication uses a single `AgentMessage` dataclass. Agents never call each other directly.

```python
@dataclass
class AgentMessage:
    sender: str
    receiver: str
    payload: dict
    status: str = "ok"    # "ok" | "error"
    error: Optional[str] = None
```

---

## Template engine design

Templates are **declarative Python dicts** — pure data specifications with no business logic.

```python
{
    "template_id": "FAQ_PAGE_V1",
    "required_blocks": [...],   # which ContentBlocks must be present
    "required_fields": [...],   # which ProductModel fields are needed
    "output_schema": {...},     # the exact shape of the output JSON
    "rules": {...},             # transformation rules (grouping, limits, formats)
}
```

The `TemplateAgent` reads these at runtime and composes blocks accordingly. Adding a new page type means adding a new template definition — no changes to any agent.

---

## Repository structure

```
kasparro-system/
│
├── orchestrator.py              # DAG pipeline runner + raw input data
├── models.py                    # Typed data models (ProductModel, AgentMessage, etc.)
│
├── agents/
│   ├── parser_agent.py          # Agent 1: raw dict → ProductModel
│   ├── content_block_agent.py   # Agent 2: ProductModel → ContentBlocks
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

## Running

```bash
python orchestrator.py
```

No dependencies beyond the Python standard library. No API keys. No external services.

**Expected output:**

```
═══════════════════════════════════════════════════════
  Kasparro — Multi-Agent Content Generation System
═══════════════════════════════════════════════════════

[Step 1/5] Running ParserAgent...
  ✔  ParserAgent completed.
[Step 2/5] Running ContentBlockAgent...
  ✔  ContentBlockAgent completed.
[Step 3/5] Running QuestionAgent...
  ✔  QuestionAgent completed.
[Step 4/5] Running TemplateAgent...
  ✔  TemplateAgent completed.
[Step 5/5] Running OutputAgent...
  ✔  OutputAgent completed.

═══════════════════════════════════════════════════════
  Pipeline complete. 3 file(s) written to output/
    → faq.json
    → product_page.json
    → comparison_page.json
═══════════════════════════════════════════════════════
```

---

## Using a different product

Replace `RAW_PRODUCT_DATA` in `orchestrator.py` with any product following this schema:

```python
RAW_PRODUCT_DATA = {
    "product_name": "Your Product Name",       # required
    "concentration": "5% Niacinamide",         # optional
    "skin_type": "Dry, Normal",                # required — comma-separated
    "key_ingredients": "Niacinamide, Aloe",    # required — comma-separated
    "benefits": "Hydration, Pore minimising",  # required — comma-separated
    "how_to_use": "Apply morning and evening", # required
    "side_effects": "None reported",           # required
    "price": "₹899",                           # required — currency symbol stripped automatically
}
```

The pipeline adapts all content blocks, Q&A pairs, and templates to the new product automatically.

---

## Design decisions

**Why rule-based, not LLM-based?**
All content is deterministic. Same input always produces the same output — suitable for pipelines where reproducibility, auditability, and zero API cost matter. The tradeoff is that content quality is bounded by the hardcoded elaborations and lookup tables in `ContentBlockAgent`.

**Why a linear DAG, not a graph with branching?**
The three output pages all depend on the same upstream data. A linear chain is the simplest topology that satisfies this — no fan-out, no concurrency complexity, easy to reason about and debug.

**Why declarative templates?**
Separating content logic (agents) from page structure (templates) means adding a new output type requires only a new template definition — no agent code changes. Templates are also inspectable data, not executable code.

**Why `AgentMessage` as the shared envelope?**
It gives every hand-off a uniform shape: sender, receiver, payload, status, error. The Orchestrator only needs to check `status` to decide whether to continue or abort — it never needs to know what's inside the payload.

---

## Known limitations

- **Usage step splitter is naive.** `ContentBlockAgent.extract_usage_block` splits on the word `"before"`, which can produce unexpected steps (e.g. `"Sunscreen"` as a standalone item from `"Apply before sunscreen"`). A smarter regex or NLP-based splitter would improve this.
- **Single product per run.** The pipeline is designed for one product at a time. Batch support would require parallelising the DAG or running multiple orchestrator instances.
- **Competitor is hardcoded.** `PRODUCT_B` (LuminaX) is a static fixture in `TemplateAgent`. A real system would accept a second product as input and diff it dynamically.
- **Lookup tables are limited.** Benefits, ingredient roles, and safety keywords are hardcoded. Products with novel ingredients or benefits fall back to generic descriptions.
