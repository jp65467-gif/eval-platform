from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_demo_project_route_returns_dashboard_payload() -> None:
    response = client.get('/api/demo/project')
    assert response.status_code == 200
    body = response.json()
    assert body['projectName'] == 'Support Quality Calibration'
    assert len(body['criteria']) >= 3
    assert len(body['annotationPreview']) >= 3


def test_rubric_generation_endpoint() -> None:
    response = client.post(
        '/api/rubrics/generate',
        json={
            'task_description': 'Evaluate support responses for empathy and policy compliance',
            'dataset_field_summary': {'input': 'prompt', 'output': 'response'},
            'sample_items': [{'input': 'Help', 'output': 'Sure'}],
        },
    )
    assert response.status_code == 200
    body = response.json()
    assert body['rubric']['rubric_name']
    assert any('objective' in criterion for criterion in body['rubric']['criteria'])


def test_llm_judge_endpoint_returns_routing() -> None:
    response = client.post(
        '/api/runs/judge',
        json={
            'item': {'input': 'Customer asks for refund', 'output': 'Sorry, I can escalate this request.'},
            'rubric': {
                'criteria': [
                    {'name': 'Empathy', 'objective': False},
                    {'name': 'Policy compliance', 'objective': True},
                ]
            },
        },
    )
    assert response.status_code == 200
    body = response.json()
    assert 'judgement' in body
    assert 'routing' in body
    assert body['routing']['human_review_tier'] in {'standard', 'premium'}
