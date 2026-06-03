from __future__ import annotations

import threading
from dataclasses import dataclass, field
from typing import Any


@dataclass(slots=True)
class StoredAnnotationTask:
    task_token: str
    item: dict[str, Any]
    criteria: list[dict[str, Any]]
    guideline: dict[str, Any]
    submitted: bool = False
    submission_payload: dict[str, Any] = field(default_factory=dict)


_TASKS_LOCK = threading.RLock()
_TASKS: dict[str, StoredAnnotationTask] = {
    'demo-token': StoredAnnotationTask(
        task_token='demo-token',
        item={
            'id': 'item-001',
            'input': 'Customer says their package arrived late and they want a refund.',
            'output': 'I’m sorry the package arrived late. I can help review options, and because the order is outside the refund window I can escalate this for a courtesy review.',
            'reference': 'Apologize, explain refund policy, offer escalation.',
            'metadata': {'channel': 'email', 'region': 'us', 'intent': 'refund_request'},
            'trace': {'refund_window_days': 30, 'days_since_delivery': 42, 'eligible_for_refund': False},
        },
        criteria=[
            {
                'criterionId': 'policy-compliance',
                'criterionName': 'Policy compliance',
                'presentationMode': 'pre_fill',
                'llmSuggestedScore': 'True',
                'llmConfidence': 0.93,
                'humanInitialScore': None,
                'humanFinalScore': 'True',
                'acceptRationale': 'Policy handling is correct and grounded in the trace.',
                'edited': False,
                'timeMs': 6200,
            },
            {
                'criterionId': 'empathy',
                'criterionName': 'Empathy',
                'presentationMode': 'commit_first',
                'llmSuggestedScore': '4',
                'llmConfidence': 0.74,
                'humanInitialScore': '3',
                'humanFinalScore': '4',
                'acceptRationale': None,
                'edited': True,
                'timeMs': 9100,
            },
            {
                'criterionId': 'factual-accuracy',
                'criterionName': 'Factual accuracy',
                'presentationMode': 'blind',
                'llmSuggestedScore': None,
                'llmConfidence': None,
                'humanInitialScore': None,
                'humanFinalScore': 'True',
                'acceptRationale': None,
                'edited': False,
                'timeMs': 5400,
            },
        ],
        guideline={
            'markdown': '# Annotator guide\nReview the reply carefully and watch for automation bias.',
            'dos': ['Read the trace when checking facts'],
            'donts': ['Do not rubber-stamp the suggestion'],
            'pitfalls': ['Subjective criteria need independent judgment'],
            'calibration_examples': [],
        },
    )
}


class AnnotationSessionService:
    def get_task(self, task_token: str) -> StoredAnnotationTask:
        with _TASKS_LOCK:
            return _TASKS[task_token]

    def submit(self, task_token: str, criteria: list[dict[str, Any]]) -> dict[str, Any]:
        if not isinstance(criteria, list) or not criteria:
            raise ValueError("criteria must be a non-empty list")
        with _TASKS_LOCK:
            task = _TASKS[task_token]
            task.submitted = True
            task.submission_payload = {'criteria': criteria}
        return {
            'task_token': task_token,
            'submitted': True,
            'criteria_count': len(criteria),
        }
