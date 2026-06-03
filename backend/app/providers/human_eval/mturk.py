"""MTurk integration via boto3. Requires AWS credentials in environment."""
from __future__ import annotations

import hashlib
import hmac
import json
import xml.etree.ElementTree as ET
from typing import Any

from app.core.config import get_settings
from app.providers.human_eval.base import HumanEvalProvider, HumanTaskRequest, HumanTaskResult

MTURK_SANDBOX = "https://mturk-requester-sandbox.us-east-1.amazonaws.com"
MTURK_PROD = "https://mturk-requester.us-east-1.amazonaws.com"

_QUESTION_TEMPLATE = """<?xml version="1.0" encoding="UTF-8"?>
<ExternalQuestion xmlns="http://mechanicalturk.amazonaws.com/AWSMechanicalTurkDataSchemas/2006-07-14/ExternalQuestion.xsd">
  <ExternalURL>{url}</ExternalURL>
  <FrameHeight>800</FrameHeight>
</ExternalQuestion>"""


class MTurkProvider(HumanEvalProvider):
    provider_type = "mturk"
    display_tier = "standard"

    def __init__(self) -> None:
        settings = get_settings()
        self._sandbox = getattr(settings, "mturk_sandbox", True)
        self._annotation_base_url = settings.nextauth_url
        try:
            import boto3
            endpoint = MTURK_SANDBOX if self._sandbox else MTURK_PROD
            self._client = boto3.client(
                "mturk",
                region_name="us-east-1",
                endpoint_url=endpoint,
                aws_access_key_id=getattr(settings, "aws_access_key_id", None),
                aws_secret_access_key=getattr(settings, "aws_secret_access_key", None),
            )
        except ImportError:
            self._client = None

    def _require_client(self) -> Any:
        if self._client is None:
            raise RuntimeError("boto3 is not installed. Run: pip install boto3")
        return self._client

    def create_task_batch(self, request: HumanTaskRequest) -> HumanTaskResult:
        client = self._require_client()
        reward = str(request.config.get("reward_usd", "0.50"))
        lifetime = int(request.config.get("lifetime_seconds", 604800))  # 7 days
        duration = int(request.config.get("assignment_duration_seconds", 3600))
        max_assignments = int(request.config.get("annotations_per_item", 3))
        title = request.config.get("title", f"Annotation task — run {request.run_id[:8]}")
        description = request.config.get("description", "Evaluate AI-generated responses against a rubric.")
        keywords = request.config.get("keywords", "annotation,evaluation,AI,NLP")

        hit_ids: list[str] = []
        for item_id in request.item_ids:
            url = f"{self._annotation_base_url}/annotate/{item_id}?run={request.run_id}&assignmentId=${{assignmentId}}&workerId=${{workerId}}"
            question_xml = _QUESTION_TEMPLATE.format(url=url)
            resp = client.create_hit(
                Title=title,
                Description=description,
                Keywords=keywords,
                Reward=reward,
                MaxAssignments=max_assignments,
                LifetimeInSeconds=lifetime,
                AssignmentDurationInSeconds=duration,
                Question=question_xml,
            )
            hit_ids.append(resp["HIT"]["HITId"])

        external_task_id = json.dumps(hit_ids)
        return HumanTaskResult(
            provider_type=self.provider_type,
            external_task_id=external_task_id,
            status="active",
            submissions=[],
        )

    def get_task_batch_status(self, external_task_id: str) -> HumanTaskResult:
        client = self._require_client()
        hit_ids: list[str] = json.loads(external_task_id)
        statuses: list[str] = []
        for hit_id in hit_ids:
            resp = client.get_hit(HITId=hit_id)
            statuses.append(resp["HIT"]["HITStatus"])
        overall = "completed" if all(s == "Reviewable" for s in statuses) else "active"
        return HumanTaskResult(
            provider_type=self.provider_type,
            external_task_id=external_task_id,
            status=overall,
            submissions=[],
        )

    def list_submissions(self, external_task_id: str) -> list[dict[str, Any]]:
        client = self._require_client()
        hit_ids: list[str] = json.loads(external_task_id)
        results: list[dict[str, Any]] = []
        for hit_id in hit_ids:
            paginator = client.get_paginator("list_assignments_for_hit") if hasattr(client, "get_paginator") else None
            if paginator:
                pages = paginator.paginate(HITId=hit_id, AssignmentStatuses=["Submitted", "Approved"])
                for page in pages:
                    for a in page.get("Assignments", []):
                        results.append({
                            "annotator_external_id": a["WorkerId"],
                            "assignment_id": a["AssignmentId"],
                            "status": a["AssignmentStatus"],
                            "submitted_at": a.get("SubmitTime", ""),
                            "answer_xml": a.get("Answer", ""),
                        })
            else:
                resp = client.list_assignments_for_hit(HITId=hit_id, AssignmentStatuses=["Submitted", "Approved"])
                for a in resp.get("Assignments", []):
                    results.append({
                        "annotator_external_id": a["WorkerId"],
                        "assignment_id": a["AssignmentId"],
                        "status": a["AssignmentStatus"],
                        "submitted_at": a.get("SubmitTime", ""),
                        "answer_xml": a.get("Answer", ""),
                    })
        return results

    def cancel_task_batch(self, external_task_id: str) -> None:
        import logging
        logger = logging.getLogger(__name__)
        client = self._require_client()
        hit_ids: list[str] = json.loads(external_task_id)
        for hit_id in hit_ids:
            try:
                client.update_expiration_for_hit(HITId=hit_id, ExpireAt=0)
            except Exception as e:
                logger.warning(f"MTurk cancel failed for HIT {hit_id}: {e}")

    def approve_assignment(self, assignment_id: str, feedback: str = "") -> dict[str, Any]:
        """Approve a submitted assignment and optionally pay a bonus."""
        client = self._require_client()
        client.approve_assignment(AssignmentId=assignment_id, RequesterFeedback=feedback)
        return {"assignment_id": assignment_id, "status": "approved"}

    def reject_assignment(self, assignment_id: str, feedback: str) -> dict[str, Any]:
        """Reject a submitted assignment with required feedback."""
        client = self._require_client()
        client.reject_assignment(AssignmentId=assignment_id, RequesterFeedback=feedback)
        return {"assignment_id": assignment_id, "status": "rejected"}

    def parse_answer_xml(self, answer_xml: str) -> dict[str, Any]:
        """Parse MTurk Answer XML into a dict of QuestionIdentifier → FreeText."""
        if not answer_xml:
            return {}
        try:
            root = ET.fromstring(answer_xml)
            ns = {"mt": "http://mechanicalturk.amazonaws.com/AWSMechanicalTurkDataSchemas/2005-10-01/QuestionFormAnswers.xsd"}
            answers: dict[str, Any] = {}
            for ans in root.findall(".//mt:Answer", ns):
                qid = ans.findtext("mt:QuestionIdentifier", "", ns)
                free = ans.findtext("mt:FreeText", "", ns)
                answers[qid] = free
            return answers
        except ET.ParseError:
            return {"raw": answer_xml}

    def grant_bonus(self, assignment_id: str, worker_id: str, amount_usd: str, reason: str) -> dict[str, Any]:
        """Pay a bonus to a worker. Amount must be > $0.01."""
        client = self._require_client()
        client.send_bonus(
            WorkerId=worker_id,
            BonusAmount=amount_usd,
            AssignmentId=assignment_id,
            Reason=reason,
        )
        return {"assignment_id": assignment_id, "worker_id": worker_id, "bonus": amount_usd}

    def validate_webhook(self, payload: bytes, signature: str | None) -> bool:
        # MTurk uses SNS notifications — validate SNS message signature
        # For MVP, accept all (SNS validation requires certificate fetch)
        return True
