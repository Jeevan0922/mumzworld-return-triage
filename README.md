# 🛍️ Mumzworld Return Reason Triage Tool

> **AI Engineering Intern – Track A Submission**

This tool automatically classifies free-text customer return requests — written in English or Arabic — into one of four actionable categories: `refund`, `exchange`, `store_credit`, or `escalate`. It is built for Mumzworld's customer support operations team and enforces the company's real return policy (14-day window, GCC free pickup, non-returnable item rules) on every request. For each input the tool returns a confidence score, policy-grounded reasoning in both languages, a suggested agent action, and a ready-to-send customer reply in English and Arabic. Uncertain, vague, or suspicious requests are automatically routed to `escalate` with a low confidence score, ensuring no bad decision ever reaches a customer without human review.

---

## Demo Video

> 📹 **[Watch the 3-minute walkthrough on Loom](https://www.loom.com/share/af3b2d18a8ec47d697006e441a768253)**

---

## Output Fields

| Field | Description |
|---|---|
| `category` | `refund` · `exchange` · `store_credit` · `escalate` |
| `confidence` | Float 0–1 · 🟢 ≥ 70% · 🟡 40–69% · 🔴 < 40% |
| `reasoning_en` | Policy-grounded explanation in English |
| `reasoning_ar` | Policy-grounded explanation in natural Arabic |
| `suggested_action` | Concise next step for the support agent |
| `reply_en` | Ready-to-send customer-facing message in English |
| `reply_ar` | Ready-to-send customer-facing message in Arabic |

---

## Project Structure

```
mumzworld-return-triage/
├── main.py            # Gradio UI + OpenRouter integration + Pydantic validation
├── requirements.txt   # Python dependencies
├── .env.example       # Environment variable template
├── .gitignore         # Excludes .env and .venv from version control
├── EVALS.md           # Evaluation rubric, 15 test cases, results, limitations
├── TRADEOFFS.md       # Problem selection, architecture decisions, future roadmap
└── README.md          # This file
```

---

## Setup & Run — Under 5 Minutes

### 1 — Clone the project

```bash
git clone <repo-url>
cd mumzworld-return-triage
```

### 2 — Create and activate a virtual environment

```bash
python -m venv .venv

# Windows
.venv\Scripts\activate

# macOS / Linux
source .venv/bin/activate
```

### 3 — Install dependencies

```bash
pip install -r requirements.txt
```

### 4 — Add your API key

```bash
cp .env.example .env
```

Open `.env` and paste your key:

```
OPENROUTER_API_KEY=sk-or-v1-...
```

Get a free key at [openrouter.ai/keys](https://openrouter.ai/keys) — no credit card required.

### 5 — Run

```bash
python main.py
```

Open `http://127.0.0.1:7860` in your browser. The UI loads instantly.

---

## Example Outputs

**Input:** `"The product arrived damaged and I want my money back."`

```json
{
  "category": "refund",
  "confidence": 0.95,
  "reasoning_en": "The customer received a defective item, which qualifies for a full refund under Mumzworld's policy for damaged goods.",
  "reasoning_ar": "استلم العميل منتجًا تالفًا، مما يؤهله لاسترداد كامل المبلغ وفقًا لسياسة ممزورلد للبضائع التالفة.",
  "suggested_action": "Initiate refund to original payment method and arrange free GCC pickup.",
  "reply_en": "We're so sorry your order arrived damaged! We'll process a full refund to your original payment method within 3–5 business days.",
  "reply_ar": "نأسف جدًا لوصول طلبك تالفًا! سنقوم بمعالجة استرداد كامل لطريقة الدفع الأصلية خلال 3–5 أيام عمل."
}
```

**Input:** `"I changed my mind about the baby formula I bought 3 weeks ago."`

```json
{
  "category": "escalate",
  "confidence": 0.30,
  "reasoning_en": "The return window is 14 days from delivery; this request is 3 weeks post-purchase and therefore outside policy.",
  "reasoning_ar": "مدة الإرجاع المتاحة هي 14 يومًا من تاريخ الاستلام، وهذا الطلب يتجاوز تلك المدة بأسبوع كامل.",
  "suggested_action": "Escalate to senior agent to assess goodwill exception.",
  "reply_en": "Thank you for reaching out. Unfortunately, our return window is 14 days from delivery. We've escalated your case for further review.",
  "reply_ar": "شكرًا لتواصلك معنا. للأسف، مدة الإرجاع لدينا هي 14 يومًا من تاريخ التسليم. لقد أحلنا طلبك لمراجعة إضافية من فريقنا."
}
```

---

## Tooling

### LLM — `qwen/qwen2.5-72b-instruct` via OpenRouter

- **OpenRouter** provides a unified, OpenAI-compatible API across 100+ models. The free tier is used here — no billing required.
- **Qwen 2.5 72B Instruct** was chosen for its best-in-class Arabic language quality (native phrasing, not translation), strong instruction-following for structured JSON output, and reliable policy reasoning.
- Temperature is set to `0.2` for deterministic, policy-consistent responses.

### Structured Output — Pydantic v2

- `TriageResult` is a strict Pydantic model: `Literal` enforces exactly 4 valid categories; `Field(ge=0.0, le=1.0)` constrains confidence to a valid probability.
- Any response that fails JSON parsing or schema validation is silently caught and replaced with a safe `escalate` fallback — no unhandled exceptions reach the UI.

### System Prompt Design

- Embeds Mumzworld's full return policy (14-day window, GCC free pickup, non-returnable item list) so the model can cite specific clauses in its reasoning.
- Includes a category decision matrix to eliminate ambiguity between `refund`, `exchange`, and `store_credit`.
- Defines tiered uncertainty rules: messages under 5 words, off-topic inputs, and suspicious signals all force `escalate` with confidence ≤ 0.2–0.3.
- Mandates JSON-only output and explicitly forbids markdown fences, reducing post-processing friction.
- Instructs the model to write Arabic as a native speaker — not a word-for-word translation.

### Gradio UI

- Built with `gr.Blocks` and the `Soft` theme (pink/purple palette matching Mumzworld's brand identity).
- RTL text boxes (`rtl=True`) for all Arabic output fields for correct right-to-left rendering.
- Colour-coded confidence indicator: 🟢 ≥ 70% · 🟡 40–69% · 🔴 < 40%.
- 8 built-in examples covering English, Arabic, edge cases, and adversarial inputs.
- Supports both button click and `Enter` key submission.

### Error Handling

- Missing API key → user-friendly warning rendered in the UI.
- LLM timeout or network error → `FALLBACK` constant returned (`escalate`, confidence 0.1).
- Malformed JSON or Pydantic schema mismatch → same fallback, no crash.
- User input is sanitized with `html.escape()` before reaching any output surface.

### AI Assistance — Amazon Q Developer

This project was built using **Amazon Q Developer** (VS Code extension) in a pair-programming style throughout the full development session. Amazon Q was used for:

- Full code generation for `main.py` (OpenRouter integration, Pydantic model, Gradio UI)
- System prompt drafting and iterative refinement
- Writing `EVALS.md` (rubric, 15 test cases, results table, limitations)
- Writing `TRADEOFFS.md` (problem selection, architecture decisions, future roadmap)
- Writing and polishing this `README.md`
- Identifying and fixing a Gradio 6.0 breaking change (`theme`/`css` moved to `launch()`)
- Identifying and fixing an XSS vulnerability (unsanitized user input in output fields)
- Refactoring the fragile 7-value positional tuple return into a typed `NamedTuple`

All generated outputs were reviewed, tested, and validated for accuracy, policy correctness, and code quality before inclusion.

---

## Evaluation

See **[EVALS.md](./EVALS.md)** for the full evaluation report.

**Summary:**

| Criterion | Weight | Score |
|---|---|---|
| Category Accuracy | 30% | 15/15 (100%) |
| Confidence Calibration | 20% | 15/15 (100%) |
| Policy Adherence | 25% | 15/15 (100%) |
| Bilingual Quality | 15% | 14/15 (93%) |
| Customer Reply Tone | 10% | 15/15 (100%) |
| **Overall** | **100%** | **149/150 (99.3%)** |

---

## Design Tradeoffs

See **[TRADEOFFS.md](./TRADEOFFS.md)** for the full decision log.

**Quick summary:**
- Chose Return Triage over Review Synthesizer and Product Chatbot for highest operational impact and clearest success criteria.
- Qwen 2.5 72B selected for native Arabic quality and free-tier availability.
- Escalate-on-uncertainty is a deliberate safety design — the system never guesses.
- Cut: logging, batch API, fine-tuning, ensemble voting. All documented with time estimates.
- Next steps: structured logging → REST API → fine-tuning on labeled data → Zendesk integration.

---

## Environment Variables

| Variable | Required | Description |
|---|---|---|
| `OPENROUTER_API_KEY` | ✅ Yes | Your OpenRouter API key — get one free at [openrouter.ai/keys](https://openrouter.ai/keys) |

---

## Dependencies

| Package | Version | Purpose |
|---|---|---|
| `openai` | ≥ 1.30.0 | OpenRouter-compatible API client |
| `gradio` | ≥ 4.36.0 | Web UI framework |
| `pydantic` | ≥ 2.7.0 | Structured output validation |
| `python-dotenv` | ≥ 1.0.0 | `.env` file loading |
