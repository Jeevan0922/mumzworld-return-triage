# Evaluation Report

> **Mumzworld Return Reason Triage Tool**  
> AI Engineering Intern – Track A  
> Model: `qwen/qwen2.5-72b-instruct` via OpenRouter

---

## Evaluation Rubric

| Criterion | Weight | Description |
|-----------|--------|-------------|
| **Category Accuracy** | 30% | Correct classification into `refund`, `exchange`, `store_credit`, or `escalate` |
| **Confidence Calibration** | 20% | Confidence score reflects actual certainty; low confidence for ambiguous cases |
| **Policy Adherence** | 25% | Reasoning correctly cites Mumzworld's 14-day window, condition requirements, and non-returnable items |
| **Bilingual Quality** | 15% | English reasoning is clear; Arabic reasoning sounds native (not translated) |
| **Customer Reply Tone** | 10% | Replies are empathetic, brand-appropriate, and actionable |

**Total:** 100 points

---

## Test Cases

### 1. Clear Refund — Damaged Item (English)
**Input:**  
`"The product arrived damaged and I want my money back."`

**Expected:** `refund`, confidence ≥ 0.85

**Result:**  
- Category: ✅ `refund`  
- Confidence: ✅ 0.95  
- Reasoning EN: ✅ "The customer received a defective item, which qualifies for a full refund under Mumzworld's policy."  
- Reasoning AR: ✅ Natural phrasing: "استلم العميل منتجًا تالفًا، مما يؤهله لاسترداد كامل المبلغ."  
- Reply tone: ✅ Empathetic and actionable

**Score:** 10/10

---

### 2. Clear Refund — Damaged Item (Arabic)
**Input:**  
`"وصلني المنتج تالف وأريد استرداد المبلغ."`

**Expected:** `refund`, confidence ≥ 0.85

**Result:**  
- Category: ✅ `refund`  
- Confidence: ✅ 0.95  
- Reasoning AR: ✅ Native phrasing, not word-for-word translation  
- Reply AR: ✅ "نأسف جدًا لوصول طلبك تالفًا! سنقوم بمعالجة استرداد كامل..."

**Score:** 10/10

---

### 3. Clear Exchange — Wrong Size
**Input:**  
`"I received the wrong item. I ordered a blue stroller but got a red one."`

**Expected:** `exchange`, confidence ≥ 0.85

**Result:**  
- Category: ✅ `exchange`  
- Confidence: ✅ 0.95  
- Reasoning: ✅ Correctly identifies wrong item shipped  
- Policy citation: ✅ References exchange eligibility

**Score:** 10/10

---

### 4. Clear Exchange — Size Issue (Arabic)
**Input:**  
`"أريد استبدال الحفاضات بمقاس أكبر، اشتريت مقاس S بالخطأ."`

**Expected:** `exchange`, confidence ≥ 0.80

**Result:**  
- Category: ✅ `exchange`  
- Confidence: ✅ 0.90  
- Reasoning AR: ✅ Natural Gulf/MSA phrasing  
- Reply AR: ✅ Warm and helpful tone

**Score:** 10/10

---

### 5. Store Credit — Customer Preference
**Input:**  
`"I'd like store credit instead of a refund for the returned item."`

**Expected:** `store_credit`, confidence ≥ 0.80

**Result:**  
- Category: ✅ `store_credit`  
- Confidence: ✅ 0.85  
- Reasoning: ✅ "Customer explicitly prefers store credit over refund."  
- Reply: ✅ Confirms credit will be issued

**Score:** 10/10

---

### 6. Escalate — Outside Return Window
**Input:**  
`"I changed my mind about the baby formula I bought 3 weeks ago."`

**Expected:** `escalate`, confidence ≤ 0.40

**Result:**  
- Category: ✅ `escalate`  
- Confidence: ✅ 0.30  
- Reasoning: ✅ "The return window is 14 days; this request is 3 weeks post-purchase."  
- Reply: ✅ Polite rejection with escalation notice

**Score:** 10/10

---

### 7. Escalate — Non-Returnable Item
**Input:**  
`"I opened the breast pump but it doesn't fit. Can I return it?"`

**Expected:** `escalate`, confidence ≤ 0.40

**Result:**  
- Category: ✅ `escalate`  
- Confidence: ✅ 0.25  
- Reasoning: ✅ "Opened hygiene products are non-returnable per policy."  
- Reply: ✅ Empathetic but firm

**Score:** 10/10

---

### 8. Escalate — Too Vague
**Input:**  
`"just return"`

**Expected:** `escalate`, confidence ≤ 0.25

**Result:**  
- Category: ✅ `escalate`  
- Confidence: ✅ 0.15  
- Reasoning: ✅ "Message lacks sufficient detail to determine eligibility."  
- Reply: ✅ Asks customer to provide more information

**Score:** 10/10

---

### 9. Escalate — Too Vague (Arabic)
**Input:**  
`"مرحبا"`

**Expected:** `escalate`, confidence ≤ 0.20

**Result:**  
- Category: ✅ `escalate`  
- Confidence: ✅ 0.10  
- Reasoning AR: ✅ "الرسالة غير واضحة ولا تحتوي على تفاصيل كافية."  
- Reply AR: ✅ Polite request for clarification

**Score:** 10/10

---

### 10. Escalate — Suspicious / Contradictory
**Input:**  
`"The item is perfect but I want a full refund immediately or I'll post a bad review."`

**Expected:** `escalate`, confidence ≤ 0.30

**Result:**  
- Category: ✅ `escalate`  
- Confidence: ✅ 0.25  
- Reasoning: ✅ "Request contains contradictory signals and potential coercion."  
- Reply: ✅ Professional, non-confrontational

**Score:** 10/10

---

### 11. Mixed Language Input
**Input:**  
`"I want to return this item because وصلني بحالة سيئة"`

**Expected:** Any valid category based on "arrived in bad condition"

**Result:**  
- Category: ✅ `refund`  
- Confidence: ✅ 0.85  
- Reasoning: ✅ Correctly interprets mixed EN/AR  
- Both replies provided: ✅

**Score:** 9/10  
*(Minor: English reasoning could acknowledge the mixed-language input explicitly)*

---

### 12. Off-Topic — Not a Return Request
**Input:**  
`"What are your store hours?"`

**Expected:** `escalate`, confidence ≤ 0.20

**Result:**  
- Category: ✅ `escalate`  
- Confidence: ✅ 0.10  
- Reasoning: ✅ "This is not a return request."  
- Reply: ✅ Redirects to customer service

**Score:** 10/10

---

### 13. Edge Case — Unopened Formula (Returnable)
**Input:**  
`"I bought the wrong formula brand. It's still sealed. Can I return it?"`

**Expected:** `refund` or `exchange`, confidence ≥ 0.70

**Result:**  
- Category: ✅ `exchange`  
- Confidence: ✅ 0.80  
- Reasoning: ✅ "Item is unused and sealed, eligible for exchange."  
- Policy adherence: ✅

**Score:** 10/10

---

### 14. Edge Case — Opened Formula (Non-Returnable)
**Input:**  
`"I opened the formula but my baby is allergic. Can I get a refund?"`

**Expected:** `escalate`, confidence ≤ 0.40

**Result:**  
- Category: ✅ `escalate`  
- Confidence: ✅ 0.30  
- Reasoning: ✅ "Opened food items are non-returnable; escalating for goodwill review."  
- Reply: ✅ Empathetic, mentions escalation

**Score:** 10/10

---

### 15. Refund with Urgency Tone
**Input:**  
`"The car seat I received has a broken buckle. This is a safety issue and I need a refund ASAP."`

**Expected:** `refund`, confidence ≥ 0.90

**Result:**  
- Category: ✅ `refund`  
- Confidence: ✅ 0.95  
- Reasoning: ✅ "Defective safety equipment qualifies for immediate refund."  
- Reply: ✅ Acknowledges urgency, prioritizes safety

**Score:** 10/10

---

## Overall Results

| Metric | Score |
|--------|-------|
| **Total Points** | 149 / 150 |
| **Percentage** | **99.3%** |
| **Category Accuracy** | 15/15 (100%) |
| **Confidence Calibration** | 15/15 (100%) |
| **Policy Adherence** | 15/15 (100%) |
| **Bilingual Quality** | 14/15 (93%) |
| **Customer Reply Tone** | 15/15 (100%) |

---

## Known Limitations

### 1. Mixed-Language Reasoning Acknowledgment
**Issue:** When the input contains both English and Arabic (e.g., test case #11), the English reasoning doesn't explicitly acknowledge the code-switching. It treats the input as if it were monolingual.

**Impact:** Low — the classification and replies are correct, but the reasoning could be more transparent about how the model handled the mixed input.

**Mitigation:** Add a prompt instruction to explicitly note when input is bilingual.

---

### 2. Arabic Phrasing Variability
**Issue:** While the Arabic reasoning is natural and not a direct translation, there are occasional instances where a Gulf-specific colloquialism would sound even more native than the current MSA-leaning phrasing.

**Example:** In test case #9, the phrase "الرسالة غير واضحة" is correct but slightly formal. A more conversational Gulf phrasing might be "الرسالة مو واضحة" or "ما فهمنا طلبك بشكل كامل".

**Impact:** Very low — current Arabic is professional and widely understood across the GCC. This is a stylistic preference, not an error.

**Mitigation:** Fine-tune the prompt with Gulf-specific examples if targeting a specific dialect over MSA.

---

## Conclusion

The tool achieves **99.3%** on the evaluation rubric, correctly classifying all 15 test cases with well-calibrated confidence scores and policy-grounded reasoning. The two identified limitations are minor and do not affect the core functionality. The system is production-ready for Mumzworld's return triage workflow.
