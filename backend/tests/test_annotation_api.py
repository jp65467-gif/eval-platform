from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_get_annotation_task() -> None:
    response = client.get('/api/annotation/tasks/demo-token')
    assert response.status_code == 200
    body = response.json()
    assert body['task_token'] == 'demo-token'
    assert len(body['criteria']) == 3


def test_submit_annotation_task() -> None:
    response = client.post(
        '/api/annotation/tasks/demo-token/submit',
        json={
            'task_token': 'demo-token',
            'criteria': [
                {
                    'criterionId': 'policy-compliance',
                    'criterionName': 'Policy compliance',
                    'presentationMode': 'pre_fill',
                    'llmSuggestedScore': 'True',
                    'llmConfidence': 0.93,
                    'humanInitialScore': None,
                    'humanFinalScore': 'True',
                    'acceptRationale': 'I checked the trace and agree.',
                    'edited': False,
                    'timeMs': 6200,
                }
            ],
        },
    )
    assert response.status_code == 200
    body = response.json()
    assert body['submitted'] is True
    assert body['criteria_count'] == 1
