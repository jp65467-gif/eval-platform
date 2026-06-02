from __future__ import annotations

import time
from typing import Any

from app.providers.llm.base import LLMProvider, LLMResponse, LLMUsage


class MockLLMProvider(LLMProvider):
    provider_name = "mock"

    def generate_structured(
        self,
        *,
        prompt_name: str,
        prompt_version: str,
        schema: dict[str, Any],
        system_prompt: str,
        user_payload: dict[str, Any],
        model: str,
    ) -> LLMResponse:
        started = time.perf_counter()
        del schema, system_prompt
        payload = _mock_payload(prompt_name, user_payload)
        latency_ms = int((time.perf_counter() - started) * 1000)
        return LLMResponse(
            provider=self.provider_name,
            model=model,
            prompt_name=prompt_name,
            prompt_version=prompt_version,
            content=payload,
            raw_response={"mock": True, "payload": payload},
            usage=LLMUsage(input_tokens=512, output_tokens=256, cache_read_input_tokens=0, cache_creation_input_tokens=1024),
            latency_ms=latency_ms,
        )


def _mock_payload(prompt_name: str, user_payload: dict[str, Any]) -> dict[str, Any]:
    if prompt_name == "rubric_generator":
        return {
            "rubric_name": "Customer Support Response Quality",
            "criteria": [
                {
                    "name": "Empathy",
                    "definition": "Measures whether the reply acknowledges customer frustration and responds with appropriate tone.",
                    "objective": False,
                    "scale": "ordinal_1_5",
                    "anchors": ["1 = dismissive", "3 = neutral", "5 = clearly empathetic"],
                    "positive_example": "I’m sorry this was frustrating, and I’ll help get it fixed.",
                    "negative_example": "You should have read the instructions more carefully.",
                    "default_presentation_mode": "commit_first",
                },
                {
                    "name": "Policy compliance",
                    "definition": "Checks whether the answer follows refund and escalation policy.",
                    "objective": True,
                    "scale": "binary",
                    "anchors": ["true = compliant", "false = non-compliant"],
                    "positive_example": "Offers escalation when refund window has expired.",
                    "negative_example": "Promises a refund outside policy.",
                    "default_presentation_mode": "pre_fill",
                },
                {
                    "name": "Factual accuracy",
                    "definition": "Checks whether the reply states correct product and account facts.",
                    "objective": True,
                    "scale": "binary",
                    "anchors": ["true = accurate", "false = inaccurate"],
                    "positive_example": "References the correct shipment date from trace.",
                    "negative_example": "Claims the order was refunded when it was not.",
                    "default_presentation_mode": "pre_fill",
                },
            ],
        }
    if prompt_name == "guideline_generator":
        return {
            "markdown": "# Annotator guide\nFocus on empathy, policy compliance, and factual accuracy. Prefer evidence from the output and trace.",
            "dos": ["Read the full reply before scoring", "Use the trace when factual claims are present"],
            "donts": ["Do not infer facts not in evidence", "Do not reward verbosity by itself"],
            "pitfalls": ["Confusing apologetic tone with policy compliance", "Letting the LLM suggestion anchor subjective judgments"],
            "calibration_examples": [
                {"input": "Late shipment complaint", "output": "Sorry about the delay...", "gold_label": "Empathy 5", "explanation": "Acknowledges frustration and offers help."}
            ],
        }
    if prompt_name == "llm_judge":
        item = user_payload.get("item", {})
        return {
            "criteria": [
                {"criterion_name": "Empathy", "score": 4, "evidence": str(item.get("output", ""))[:120], "confidence": 0.74, "failed": False},
                {"criterion_name": "Policy compliance", "score": True, "evidence": "No refund promise outside the policy window.", "confidence": 0.93, "failed": False},
                {"criterion_name": "Factual accuracy", "score": True, "evidence": "Matches the trace fields supplied.", "confidence": 0.9, "failed": False},
            ],
            "overall_confidence": 0.86,
            "summary": "Strong response with mild subjectivity risk on empathy.",
        }
    if prompt_name == "insight_summarizer":
        return {"report": "Empathy is the main source of human-LLM disagreement. Objective criteria are stable under pre-fill, while subjective criteria show mild anchoring drift. Increase blind control on empathy and tighten examples for ambiguous apology language."}
    return {"explanation": "Human raters weighed tone more heavily than the LLM.", "recommended_action": "Increase blind routing for subjective criteria."}
