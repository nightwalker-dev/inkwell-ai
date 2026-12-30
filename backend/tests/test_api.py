import time

from fastapi.testclient import TestClient

from app import main

app = main.app
client = TestClient(app)


def wait_for_job(job_id):
    for _ in range(40):
        job = client.get(f"/jobs/{job_id}").json()
        if job["status"] in {"completed", "failed"}:
            return job
        time.sleep(0.1)
    raise AssertionError("Job did not finish")


def test_rewrite_preserves_source_and_context():
    source = 'Dr. Rivera did not change 12 samples in "Study A".'
    context = "Keep the original conclusion and intended audience."
    response = client.post(
        "/rewrite",
        json={"text": source, "context": context, "style": "Modern"},
    )
    assert response.status_code == 200
    completed = wait_for_job(response.json()["job_id"])
    assert completed["status"] == "completed"
    assert completed["result"]["text"] == source
    assert completed["result"]["context"] == context
    assert completed["result"]["preservation"]["passed"] is True


def test_research_returns_sources_scaffold_and_dataset_candidates(monkeypatch):
    papers = [
        {
            "id": "1234.56789",
            "title": "A Relevant Paper",
            "summary": "A source abstract for the topic.",
            "authors": ["A. Author"],
            "published": "2026-01-01T00:00:00Z",
            "url": "https://arxiv.org/abs/1234.56789",
        }
    ]
    monkeypatch.setattr(main, "search_arxiv", lambda query: papers)
    response = client.post(
        "/research",
        json={"idea": "Human writing variation", "keywords": "prose"},
    )
    assert response.status_code == 200
    completed = wait_for_job(response.json()["job_id"])
    assert completed["status"] == "completed"
    result = completed["result"]
    assert result["sources"] == papers
    assert result["draft_sections"][-1]["heading"] == "Abstract"
    assert "not model-generated research" in result["notice"].lower()
    assert len(result["dataset_candidates"]) == 2


def test_research_does_not_create_draft_without_sources(monkeypatch):
    monkeypatch.setattr(main, "search_arxiv", lambda query: [])
    response = client.post("/research", json={"idea": "No matching topic"})
    completed = wait_for_job(response.json()["job_id"])
    assert completed["status"] == "completed"
    assert completed["result"]["draft_sections"] == []
    assert "No arXiv sources matched" in completed["result"]["notice"]


def test_rewrite_rejects_overlong_text():
    response = client.post("/rewrite", json={"text": "word " * 1001, "style": "Classic"})
    assert response.status_code == 400
