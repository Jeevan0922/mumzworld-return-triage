"""
Mumzworld Return Reason Triage Tool
AI Engineering Intern – Track A
"""

import os
import json
import re
import html
from typing import Literal, NamedTuple

import gradio as gr
from dotenv import load_dotenv
from openai import OpenAI
from pydantic import BaseModel, Field, ValidationError

load_dotenv()

# ── OpenRouter client ──────────────────────────────────────────────────────────
client = OpenAI(
    api_key=os.getenv("OPENROUTER_API_KEY", ""),
    base_url="https://openrouter.ai/api/v1",
)
MODEL = "qwen/qwen2.5-72b-instruct"

# ── Pydantic schema ────────────────────────────────────────────────────────────
# Strict model: Literal enforces exactly 4 valid categories;
# Field constraints ensure confidence is always a valid 0–1 float.
Category = Literal["refund", "exchange", "store_credit", "escalate"]


class TriageResult(BaseModel):
    category: Category
    confidence: float = Field(..., ge=0.0, le=1.0)
    reasoning_en: str = Field(..., description="Policy-grounded reasoning in English")
    reasoning_ar: str = Field(..., description="Policy-grounded reasoning in natural Arabic")
    suggested_action: str = Field(..., description="Concise next step for the support agent")
    reply_en: str = Field(..., description="Ready-to-send customer reply in English")
    reply_ar: str = Field(..., description="Ready-to-send customer reply in natural Arabic")


# ── System prompt ──────────────────────────────────────────────────────────────
# The prompt embeds the full policy so the model can cite specific clauses,
# provides a decision matrix to reduce category ambiguity, and mandates
# JSON-only output to eliminate post-processing friction.
SYSTEM_PROMPT = """You are a senior return-triage specialist for Mumzworld — the leading mother, baby & child e-commerce platform in the GCC.

## Mumzworld Return Policy (enforce strictly)
- Return window: 14 days from confirmed delivery date.
- Condition: Items must be unused, unwashed, and in original packaging with all tags attached.
- Free pickup: Mumzworld arranges free collection from the customer's address across all GCC countries.
- Non-returnable items (no exceptions):
    • Opened or used hygiene/intimate products (breast pumps, nursing pads, etc.)
    • Used or installed safety equipment (car seats, bed rails, etc.)
    • Personalised or custom-made items
    • Perishables, formula, and food items once opened
    • Gift cards and digital downloads

## Category Decision Matrix
| Category     | Use when |
|--------------|----------|
| refund       | Item is defective, damaged on arrival, or significantly not as described — customer entitled to money back |
| exchange     | Wrong size, wrong colour, or wrong item shipped — customer wants a replacement |
| store_credit | Return is valid but customer prefers credit, or a goodwill gesture is appropriate |
| escalate     | Request is outside the 14-day window · involves a non-returnable item · is vague/suspicious · lacks enough detail · or you are uncertain |

## Uncertainty Rules (critical)
- If the message is fewer than 5 meaningful words → escalate, confidence ≤ 0.2
- If the message is not clearly a return request → escalate, confidence ≤ 0.2
- If the message contains contradictory or suspicious signals → escalate, confidence ≤ 0.3
- If ANY genuine doubt exists about the correct category → escalate, confidence ≤ 0.3
- Never guess. When in doubt, escalate.

## Language Rules
- reasoning_en: 1–3 sentences in clear English, citing the specific policy clause.
- reasoning_ar: 1–3 sentences written as a native Arabic speaker would naturally say them — NOT a word-for-word translation. Use natural Gulf/MSA phrasing.
- reply_en / reply_ar: Warm, empathetic, brand-appropriate messages. Arabic reply must feel native, not translated.

## Output Rules
- Respond ONLY with a single valid JSON object — no markdown fences, no extra keys, no commentary.
- All 7 fields are required.

## Required JSON schema
{
  "category": "<refund|exchange|store_credit|escalate>",
  "confidence": <0.0-1.0>,
  "reasoning_en": "<string>",
  "reasoning_ar": "<string>",
  "suggested_action": "<string>",
  "reply_en": "<string>",
  "reply_ar": "<string>"
}"""

# ── Safe fallback ──────────────────────────────────────────────────────────────
# Returned on any API error, parse failure, or schema validation error —
# guarantees the UI always receives a valid TriageResult.
FALLBACK = TriageResult(
    category="escalate",
    confidence=0.1,
    reasoning_en="An error occurred while processing this request. Escalating for manual review.",
    reasoning_ar="تعذّر معالجة هذا الطلب بشكل صحيح، وقد تمّت إحالته للمراجعة اليدوية.",
    suggested_action="Assign to a human agent for manual review.",
    reply_en="We're sorry for the inconvenience. A member of our team will review your request shortly.",
    reply_ar="نعتذر عن الإزعاج. سيتواصل معك أحد أعضاء فريق خدمة العملاء في أقرب وقت.",
)


# ── Core triage logic ──────────────────────────────────────────────────────────
def triage(customer_message: str) -> TriageResult:
    """Call the LLM, strip any accidental markdown fences, parse JSON,
    validate against TriageResult schema. Any failure returns FALLBACK."""
    if not customer_message.strip():
        return FALLBACK

    try:
        response = client.chat.completions.create(
            model=MODEL,
            messages=[
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": customer_message.strip()},
            ],
            temperature=0.2,   # low temperature = deterministic, policy-consistent output
            max_tokens=700,
        )
        raw = response.choices[0].message.content or ""

        # Strip markdown fences the model occasionally adds despite instructions
        raw = re.sub(r"^```(?:json)?\s*|\s*```$", "", raw.strip(), flags=re.DOTALL)

        # Parse JSON then validate with Pydantic — raises on bad schema
        return TriageResult(**json.loads(raw))

    except (ValidationError, json.JSONDecodeError, Exception):
        return FALLBACK


# ── Gradio output container ────────────────────────────────────────────────────
# NamedTuple avoids the fragile positional tuple the Gradio callback returned;
# each field maps explicitly to its output component.
class TriageDisplay(NamedTuple):
    category: str
    confidence: str
    reasoning_en: str
    reasoning_ar: str
    suggested_action: str
    reply_en: str
    reply_ar: str


CATEGORY_LABEL = {
    "refund":       "💰 Refund",
    "exchange":     "🔄 Exchange",
    "store_credit": "🎁 Store Credit",
    "escalate":     "🚨 Escalate",
}


def confidence_label(score: float) -> str:
    icon = "🟢" if score >= 0.7 else ("🟡" if score >= 0.4 else "🔴")
    return f"{icon} {score:.0%}"


def run_triage(message: str) -> TriageDisplay:
    """Gradio callback — sanitizes input, calls triage(), formats display values."""
    if not os.getenv("OPENROUTER_API_KEY"):
        return TriageDisplay(
            "⚠️ API key missing — add OPENROUTER_API_KEY to .env",
            "", "", "", "", "", "",
        )

    # Sanitize user input before it reaches any output surface (XSS prevention)
    safe_message = html.escape(message.strip())

    result = triage(safe_message)

    return TriageDisplay(
        category=CATEGORY_LABEL.get(result.category, result.category),
        confidence=confidence_label(result.confidence),
        reasoning_en=result.reasoning_en,
        reasoning_ar=result.reasoning_ar,
        suggested_action=result.suggested_action,
        reply_en=result.reply_en,
        reply_ar=result.reply_ar,
    )


# ── Gradio UI ──────────────────────────────────────────────────────────────────
EXAMPLES = [
    ["The product arrived damaged and I want my money back."],
    ["I received the wrong item. I ordered a blue stroller but got a red one."],
    ["I changed my mind about the baby formula I bought 3 weeks ago."],
    ["وصلني المنتج تالف وأريد استرداد المبلغ."],
    ["أريد استبدال الحفاضات بمقاس أكبر، اشتريت مقاس S بالخطأ."],
    ["I'd like store credit instead of a refund for the returned item."],
    ["just return"],           # triggers uncertainty / escalate
    ["مرحبا"],                 # too vague — escalate
]

CSS = """
.category-box textarea { font-size: 1.35rem !important; font-weight: 700 !important; text-align: center !important; }
.confidence-box textarea { font-size: 1.2rem !important; text-align: center !important; }
footer { display: none !important; }
"""

with gr.Blocks(title="Mumzworld Return Triage") as demo:

    gr.Markdown(
        """
        # 🛍️ Mumzworld — Return Reason Triage Tool
        **AI-powered return classification · English & Arabic · Powered by Qwen 2.5 72B**
        ---
        """
    )

    with gr.Row():
        # ── Left: input ────────────────────────────────────────────────────────
        with gr.Column(scale=1):
            gr.Markdown("### 📝 Customer Message")
            message_input = gr.Textbox(
                label="",
                placeholder="Describe the return reason in English or Arabic…",
                lines=5,
                max_lines=10,
            )
            submit_btn = gr.Button("🔍 Analyse Return Request", variant="primary", size="lg")
            gr.Examples(examples=EXAMPLES, inputs=message_input, label="Quick examples")

        # ── Right: outputs ─────────────────────────────────────────────────────
        with gr.Column(scale=1):
            gr.Markdown("### 📊 Triage Result")

            with gr.Row():
                category_out    = gr.Textbox(label="Category",   elem_classes="category-box",   interactive=False)
                confidence_out  = gr.Textbox(label="Confidence", elem_classes="confidence-box", interactive=False)

            action_out = gr.Textbox(label="🎯 Suggested Action", interactive=False)

            with gr.Accordion("🧠 Reasoning", open=True):
                reasoning_en_out = gr.Textbox(label="English",           interactive=False, lines=3)
                reasoning_ar_out = gr.Textbox(label="Arabic (العربية)",  interactive=False, lines=3, rtl=True)

            with gr.Accordion("💬 Suggested Customer Replies", open=True):
                reply_en_out = gr.Textbox(label="English Reply",          interactive=False, lines=3)
                reply_ar_out = gr.Textbox(label="Arabic Reply (رد عربي)", interactive=False, lines=3, rtl=True)

    gr.Markdown(
        """
        ---
        > ⚙️ Model: `qwen/qwen2.5-72b-instruct` via OpenRouter ·
        > Categories: `refund` · `exchange` · `store_credit` · `escalate`
        """
    )

    # Shared output list for both triggers
    _outputs = [category_out, confidence_out, reasoning_en_out,
                reasoning_ar_out, action_out, reply_en_out, reply_ar_out]

    submit_btn.click(fn=run_triage, inputs=message_input, outputs=_outputs)
    message_input.submit(fn=run_triage, inputs=message_input, outputs=_outputs)


if __name__ == "__main__":
    demo.launch(
        share=False,
        theme=gr.themes.Soft(primary_hue="pink", secondary_hue="purple"),
        css=CSS,
    )
