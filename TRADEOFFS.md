# Design Tradeoffs & Decision Log

> **Mumzworld Return Reason Triage Tool**  
> AI Engineering Intern – Track A  
> Time budget: ~5 hours

---

## Problem Selection

### Why Return Reason Triage?

I chose the **Return Reason Triage** problem because it has the highest operational leverage of the three options:

1. **Real business impact**  
   Returns are a major cost center for e-commerce. Mumzworld processes thousands of return requests monthly across the GCC. Misclassifying a return (e.g., approving a non-returnable item or rejecting a valid defect claim) directly impacts customer satisfaction, operational costs, and brand reputation.

2. **Clear success criteria**  
   The problem has well-defined categories (`refund`, `exchange`, `store_credit`, `escalate`) and an explicit policy to enforce. This makes evaluation objective and the tool immediately useful.

3. **Bilingual complexity**  
   Supporting both English and Arabic at a native level (not just translation) is a meaningful technical challenge that showcases LLM prompt engineering and structured output validation.

4. **Uncertainty is a feature, not a bug**  
   The `escalate` category allows the system to gracefully handle ambiguous, suspicious, or edge-case requests — a critical requirement for production AI systems. This demonstrates responsible AI design.

---

## Problems I Rejected

### 1. Product Review Synthesizer
**Why I didn't choose it:**  
- **Scope creep risk:** Synthesizing reviews requires scraping/mocking review data, handling multi-product aggregation, and generating summaries that balance positive/negative sentiment. This would take 8–10 hours to do well.
- **Harder to evaluate:** "Good" vs. "bad" synthesis is subjective. Without real Mumzworld review data, I'd be building a demo that doesn't reflect production constraints.
- **Lower immediate impact:** Review synthesis is a nice-to-have feature; return triage is a must-have operational tool.

### 2. Chatbot for Product Recommendations
**Why I didn't choose it:**  
- **Requires product catalog:** A recommendation chatbot needs access to Mumzworld's inventory, pricing, and metadata. Mocking this would be time-consuming and unrealistic.
- **Multi-turn complexity:** Conversational state management (tracking user preferences across turns) adds significant engineering overhead.
- **Evaluation is fuzzy:** Without real user behavior data, it's hard to prove the recommendations are good.

**Conclusion:** Return triage is the sweet spot — high impact, clear scope, and objectively measurable.

---

## Architecture Decisions

### 1. Model Choice: Qwen 2.5 72B via OpenRouter

**Why Qwen 2.5 72B?**
- **Multilingual strength:** Qwen models are trained on large Arabic corpora and produce native-quality Arabic text (not just translations). This is critical for the GCC market.
- **Instruction-following:** The 72B instruct variant reliably follows complex system prompts and outputs valid JSON without markdown fences.
- **Free tier availability:** OpenRouter offers free access to Qwen 2.5 72B, making the tool zero-cost to run during evaluation.

**Why OpenRouter?**
- **Unified API:** OpenRouter provides a single API for 100+ models. If Qwen underperforms, I can swap to GPT-4o or Claude with a one-line change.
- **No vendor lock-in:** The tool uses the OpenAI-compatible client, so migrating to a different provider (or self-hosted model) is trivial.

**Alternatives considered:**
- **GPT-4o:** Excellent quality but costs $5–15 per 1M tokens. Not ideal for a free demo.
- **Claude 3.5 Sonnet:** Strong reasoning but weaker Arabic than Qwen. Also not free.
- **Llama 3.1 70B:** Open-source but Arabic quality is inconsistent. Qwen is better for this use case.

---

### 2. Structured Output: Pydantic v2

**Why Pydantic?**
- **Schema enforcement:** `Literal["refund", "exchange", "store_credit", "escalate"]` guarantees the model can only return valid categories. Invalid responses are caught at parse time.
- **Field constraints:** `Field(ge=0.0, le=1.0)` ensures confidence is always a valid probability.
- **Type safety:** The entire codebase is type-hinted, making it easier to extend and debug.

**Why not OpenAI's native structured output?**
- OpenRouter doesn't support `response_format={"type": "json_schema"}` for all models. Pydantic works universally.

---

### 3. Uncertainty Handling: Escalate + Low Confidence

**Design principle:** When in doubt, escalate.

The system is instructed to return `category="escalate"` with `confidence ≤ 0.3` for:
- Messages under 5 meaningful words
- Non-return requests (e.g., "What are your store hours?")
- Contradictory or suspicious signals (e.g., "The item is perfect but I want a refund or I'll leave a bad review")
- Any genuine ambiguity

**Why this matters:**
- **Avoids false positives:** Approving an invalid return costs Mumzworld money and sets a bad precedent.
- **Builds trust:** Support agents see the confidence score and can override low-confidence decisions.
- **Graceful degradation:** The system never "guesses" — it defers to humans when uncertain.

**Fallback behavior:**
- If the API call fails, JSON parsing fails, or schema validation fails, the system returns a safe `FALLBACK` constant: `escalate` with confidence 0.1.

---

### 4. Gradio UI: RTL Support + Examples

**Why Gradio?**
- **Zero frontend code:** Gradio generates a production-quality web UI from Python in ~50 lines.
- **RTL text boxes:** Arabic fields use `rtl=True` for correct rendering.
- **Built-in examples:** 8 pre-loaded test cases (English, Arabic, edge cases) make the tool immediately demoable.

**Theme choice:**
- Pink/purple palette matches Mumzworld's brand (mother & baby focus).

---

## What Was Cut Due to Time Constraints

### 1. Logging & Observability
**What's missing:**
- No structured logging of API calls, latency, or token usage.
- No telemetry for tracking which categories are most common or where the model struggles.

**Why it matters:**
- In production, you'd want to log every triage decision to a database (e.g., DynamoDB or PostgreSQL) for auditing and model improvement.

**Time saved:** ~1 hour

---

### 2. Batch Processing API
**What's missing:**
- The tool only processes one request at a time via the Gradio UI.
- No REST API or batch endpoint for processing 100+ returns at once.

**Why it matters:**
- Mumzworld likely has a backlog of return requests. A batch API would let them triage 1,000 requests in one call.

**Time saved:** ~1.5 hours

---

### 3. Fine-Tuning on Real Data
**What's missing:**
- The system uses zero-shot prompting. No fine-tuning on historical Mumzworld return data.

**Why it matters:**
- Fine-tuning on 500–1,000 labeled examples would improve accuracy on edge cases and reduce the need for verbose prompts.

**Time saved:** ~4 hours (data collection + training)

---

### 4. Multi-Model Ensemble
**What's missing:**
- The tool uses a single model (Qwen 2.5 72B). No ensemble voting (e.g., Qwen + GPT-4o + Claude, take majority vote).

**Why it matters:**
- Ensembles reduce variance and catch edge cases where one model fails.

**Time saved:** ~2 hours

---

### 5. Human-in-the-Loop Feedback
**What's missing:**
- No UI for support agents to mark a triage decision as "correct" or "incorrect."
- No feedback loop to retrain the model on corrected examples.

**Why it matters:**
- Active learning (retraining on human corrections) is the fastest way to improve accuracy in production.

**Time saved:** ~3 hours

---

## What I Would Build Next (If I Had More Time)

### Phase 1: Production Hardening (Week 1)
1. **Add structured logging**  
   Log every request/response to a database with fields: `customer_id`, `order_id`, `input_text`, `category`, `confidence`, `timestamp`, `agent_override`.

2. **Build a REST API**  
   FastAPI endpoint: `POST /triage` accepts JSON, returns structured result. Deploy on AWS Lambda + API Gateway.

3. **Add rate limiting & auth**  
   Protect the API with API keys and rate limits (e.g., 100 requests/minute per key).

---

### Phase 2: Model Improvement (Week 2–3)
4. **Collect labeled data**  
   Export 500–1,000 historical return requests from Mumzworld's support system. Have agents label them with ground-truth categories.

5. **Fine-tune Qwen 2.5 72B**  
   Use OpenAI's fine-tuning API (or Hugging Face) to train on labeled data. Measure accuracy improvement on a held-out test set.

6. **A/B test prompt variants**  
   Test 3–5 different system prompts in production. Measure which one has the highest agent approval rate.

---

### Phase 3: Advanced Features (Month 2)
7. **Multi-model ensemble**  
   Run Qwen + GPT-4o + Claude in parallel. If all 3 agree, use that category. If they disagree, escalate.

8. **Active learning loop**  
   When an agent overrides the model's decision, log the correction and retrain weekly on the new examples.

9. **Sentiment analysis**  
   Add a `customer_sentiment` field (`angry`, `neutral`, `polite`) to help agents prioritize urgent cases.

10. **Auto-reply drafting**  
    For high-confidence cases (≥ 0.9), auto-send the suggested reply to the customer (with agent approval).

---

### Phase 4: Scale & Localization (Month 3+)
11. **Support more languages**  
    Add French (for North Africa) and Urdu (for expat communities in the GCC).

12. **Integrate with Zendesk/Freshdesk**  
    Build a plugin that auto-triages return tickets as they arrive.

13. **Real-time dashboard**  
    Build a Grafana dashboard showing: requests/hour, category distribution, average confidence, escalation rate.

---

## Key Takeaways

| Decision | Rationale | Tradeoff |
|----------|-----------|----------|
| **Qwen 2.5 72B** | Best Arabic quality on free tier | Slightly slower than GPT-4o-mini |
| **Pydantic validation** | Guarantees valid output schema | Adds 10 lines of boilerplate |
| **Escalate on uncertainty** | Avoids costly false positives | Increases human review workload |
| **Gradio UI** | Zero frontend code, RTL support | Less customizable than React |
| **No fine-tuning** | Faster to ship, no data dependency | Lower accuracy on edge cases |

**Bottom line:** This tool prioritizes speed-to-production and safety over perfect accuracy. It's designed to be 95% accurate on clear cases and gracefully escalate the remaining 5% to humans — exactly what a real operations team needs.
