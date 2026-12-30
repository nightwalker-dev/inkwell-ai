from __future__ import annotations

import io
import re
import threading
import time
import uuid
import urllib.error
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from collections import Counter
from typing import Literal

from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field
from pypdf import PdfReader
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer

app = FastAPI(title="Inkwell API", version="1.3")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

jobs: dict[str, dict] = {}
lock = threading.Lock()


class RewriteRequest(BaseModel):
    text: str = Field(min_length=1, max_length=7000)
    style: Literal["Classic", "Modern"] = "Modern"
    context: str = Field(default="", max_length=2000)


class ResearchRequest(BaseModel):
    idea: str = Field(min_length=1, max_length=500)
    keywords: str = Field(default="", max_length=300)


def words(text: str) -> list[str]:
    return re.findall(r"[A-Za-z0-9]+(?:'[A-Za-z0-9]+)?", text)


def numbers(text: str) -> list[str]:
    return re.findall(r"\b\d+(?:\.\d+)?\b", text)


def protected_content(text: str) -> Counter[str]:
    protected = re.findall(
        r"\b\d+(?:\.\d+)?%?\b"
        r"|\b[A-Z][A-Z0-9-]{1,}\b"
        r"|\b[A-Z][a-z]+(?:[-'][A-Z]?[a-z]+)*(?:\s+[A-Z][a-z]+(?:[-'][A-Z]?[a-z]+)*)*\b"
        r"|[\"“”‘’'][^\"“”‘’']+[\"“”‘’']"
        r"|\b(?:not|no|never|cannot|can't|won't|isn't|aren't|wasn't|weren't|shouldn't|mustn't)\b",
        text,
    )
    return Counter(item.casefold() for item in protected)


def preservation_check(original: str, rewritten: str) -> dict:
    original_protected = protected_content(original)
    rewritten_protected = protected_content(rewritten)
    missing = list((original_protected - rewritten_protected).elements())
    return {
        "passed": not missing and numbers(original) == numbers(rewritten),
        "missing_items": missing,
        "numbers_preserved": numbers(original) == numbers(rewritten),
    }


def split_paragraphs(text: str) -> list[str]:
    cleaned = re.sub(r"\n{3,}", "\n\n", text.strip())
    parts = [p.strip() for p in re.split(r"\n\s*\n", cleaned) if p.strip()]
    return parts or ([text.strip()] if text.strip() else [])


def mock_rewrite(text: str, style: str) -> str:
    # Until a language model is integrated, exact pass-through avoids semantic drift.
    return text


def search_arxiv(query: str, max_results: int = 8) -> list[dict]:
    stop_words = {
        "about",
        "after",
        "among",
        "and",
        "are",
        "for",
        "from",
        "into",
        "that",
        "their",
        "these",
        "this",
        "with",
    }
    terms = [
        term.lower()
        for term in re.findall(r"[A-Za-z0-9][A-Za-z0-9-]*", query)
        if len(term) >= 2 and term.lower() not in stop_words
    ][:3]
    if not terms:
        raise ValueError("Provide at least one specific research term")
    params = urllib.parse.urlencode(
        {
            "search_query": " AND ".join(f"all:{term}" for term in terms),
            "start": 0,
            "max_results": max_results,
            "sortBy": "relevance",
        }
    )
    request = urllib.request.Request(
        f"https://export.arxiv.org/api/query?{params}",
        headers={"User-Agent": "Inkwell/1.3 (research source lookup)"},
    )
    with urllib.request.urlopen(request, timeout=20) as response:
        root = ET.fromstring(response.read())

    namespace = {"atom": "http://www.w3.org/2005/Atom"}
    papers = []
    for entry in root.findall("atom:entry", namespace):
        paper_url = (entry.findtext("atom:id", default="", namespaces=namespace)).strip()
        paper_url = paper_url.replace("http://arxiv.org/", "https://arxiv.org/")
        paper_id = paper_url.rsplit("/", 1)[-1]
        papers.append(
            {
                "id": paper_id,
                "title": " ".join(
                    entry.findtext("atom:title", default="", namespaces=namespace).split()
                ),
                "summary": " ".join(
                    entry.findtext("atom:summary", default="", namespaces=namespace).split()
                ),
                "authors": [
                    author.findtext("atom:name", default="", namespaces=namespace)
                    for author in entry.findall("atom:author", namespace)
                ],
                "published": entry.findtext("atom:published", default="", namespaces=namespace),
                "url": paper_url,
            }
        )
    return papers


def research_scaffold(idea: str, papers: list[dict]) -> list[dict]:
    if not papers:
        return []
    references = " ".join(f"[{index}]" for index in range(1, len(papers) + 1))
    related_work = " ".join(
        f"[{index}] {paper['title']}. {paper['summary']}"
        for index, paper in enumerate(papers, start=1)
    )
    return [
        {
            "heading": "Introduction",
            "content": (
                f"This draft frames the proposed research idea: {idea}. The related-work "
                f"records below provide starting points for checking the research context {references}. "
                "Verify each paper and formulate a specific research question before making claims."
            ),
            "status": "source-linked; claims require author verification",
        },
        {
            "heading": "Related work",
            "content": related_work,
            "status": "arXiv metadata and abstracts; not full-paper review",
        },
        {
            "heading": "Proposed method",
            "content": (
                "Describe the study design, data, measures, and analysis needed to answer "
                "the research question. No method has been performed or verified by this draft."
            ),
            "status": "proposal only",
        },
        {
            "heading": "Evaluation plan",
            "content": (
                "Predefine evaluation measures, baselines, and validation procedures. "
                "Insert only results obtained from your own experiments; none are generated here."
            ),
            "status": "no results supplied",
        },
        {
            "heading": "Limitations",
            "content": (
                "This scaffold uses arXiv search results and abstracts only. It may miss "
                "relevant work, and the source records may be preprints rather than peer-reviewed papers."
            ),
            "status": "review required",
        },
        {
            "heading": "Abstract",
            "content": (
                f"Proposed topic: {idea}. This is a planning abstract, not a report of "
                "completed research. Add verified methods and results before presenting "
                "it as an abstract."
            ),
            "status": "planning scaffold",
        },
    ]


def writing_datasets() -> list[dict]:
    return [
        {
            "name": "Common Pile — pre_1929_books_filtered",
            "url": "https://huggingface.co/datasets/common-pile/pre_1929_books_filtered",
            "fit": "Historical human-authored prose; useful as a Classic-style candidate, but may sound dated.",
            "license_status": "Check the dataset card and underlying work terms before use; preserve attribution.",
        },
        {
            "name": "Common Pile — libretexts_filtered",
            "url": "https://huggingface.co/datasets/common-pile/libretexts_filtered",
            "fit": "Modern educational writing; closer to contemporary explanatory English.",
            "license_status": "Check each page's license and attribution requirements before use, especially commercially.",
        },
    ]


def create_job(job_type: str, payload: dict) -> str:
    job_id = str(uuid.uuid4())
    with lock:
        jobs[job_id] = {
            "id": job_id,
            "type": job_type,
            "status": "processing",
            "progress": 8,
            "result": None,
            "error": None,
        }
    return job_id


@app.post("/rewrite")
def rewrite(payload: RewriteRequest):
    if len(words(payload.text)) > 1000:
        raise HTTPException(400, "Text must contain at most 1,000 words")
    job_id = create_job("rewrite", payload.model_dump())
    job = jobs[job_id]

    def run():
        time.sleep(0.35)
        job["progress"] = 55
        time.sleep(0.35)
        original = payload.text
        result = mock_rewrite(original, payload.style)
        paragraphs = [
            {"id": f"p{i}", "original": p, "rewritten": mock_rewrite(p, payload.style)}
            for i, p in enumerate(split_paragraphs(original))
        ]
        job["progress"] = 100
        job["status"] = "completed"
        job["result"] = {
            "text": result,
            "style": payload.style,
            "context": payload.context,
            "paragraphs": paragraphs,
            "preservation": preservation_check(original, result),
        }

    threading.Thread(target=run, daemon=True).start()
    return {"job_id": job_id}


@app.post("/research")
def research(payload: ResearchRequest):
    job_id = create_job("research", payload.model_dump())
    job = jobs[job_id]

    def run():
        try:
            query = " ".join(part for part in (payload.idea, payload.keywords) if part).strip()
            papers = search_arxiv(query)
            job["progress"] = 75
            sections = research_scaffold(payload.idea, papers)
            job["progress"] = 100
            job["status"] = "completed"
            job["result"] = {
                "idea": payload.idea,
                "sources": papers,
                "draft_sections": sections,
                "dataset_candidates": writing_datasets(),
                "notice": (
                    "This is a source-backed planning scaffold, not model-generated research. "
                    "No experiments or results are invented. Verify every source and claim."
                    if papers
                    else "No arXiv sources matched. No research draft was generated; try broader keywords."
                ),
                "check_report": {
                    "matches": [],
                    "grammar_issues": [],
                    "disclaimer": "No plagiarism or grammar check was run. This is not a full plagiarism check.",
                },
            }
        except (urllib.error.URLError, TimeoutError, ET.ParseError, ValueError) as exc:
            job["status"] = "failed"
            job["error"] = f"Could not retrieve arXiv sources: {exc}"

    threading.Thread(target=run, daemon=True).start()
    return {"job_id": job_id}


@app.post("/pdf")
async def pdf_rewrite(
    file: UploadFile = File(...),
    style: Literal["Classic", "Modern"] = Form("Modern"),
):
    content = await file.read()
    if not file.filename or not file.filename.lower().endswith(".pdf"):
        raise HTTPException(400, "Only PDF files are supported")
    if len(content) > 10 * 1024 * 1024:
        raise HTTPException(400, "PDF must be no larger than 10 MB")
    try:
        reader = PdfReader(io.BytesIO(content))
    except Exception as exc:
        raise HTTPException(400, "The PDF could not be read") from exc
    if len(reader.pages) > 30:
        raise HTTPException(400, "PDF must contain no more than 30 pages")
    extracted = "\n\n".join((page.extract_text() or "").strip() for page in reader.pages)
    if not extracted.strip():
        raise HTTPException(422, "This PDF appears to be scanned. OCR is not supported.")

    job_id = create_job("pdf", {"style": style, "filename": file.filename})
    job = jobs[job_id]

    def run():
        chunks = split_paragraphs(extracted)
        rewritten = []
        for index, chunk in enumerate(chunks):
            rewritten.append(mock_rewrite(chunk, style))
            job["progress"] = round(((index + 1) / max(len(chunks), 1)) * 100)
            time.sleep(0.12)
        job["status"] = "completed"
        job["result"] = {
            "text": "\n\n".join(rewritten),
            "paragraphs": [
                {"id": f"p{i}", "original": p, "rewritten": r}
                for i, (p, r) in enumerate(zip(chunks, rewritten))
            ],
            "filename": file.filename,
            "style": style,
        }

    threading.Thread(target=run, daemon=True).start()
    return {"job_id": job_id}


@app.get("/jobs/{job_id}")
def get_job(job_id: str):
    with lock:
        job = jobs.get(job_id)
    if not job:
        raise HTTPException(404, "Job not found")
    return job


@app.post("/jobs/{job_id}/export")
def export_pdf(job_id: str):
    job = jobs.get(job_id)
    if not job or job["status"] != "completed":
        raise HTTPException(404, "Completed job not found")
    result = job["result"]
    paragraphs = result.get("paragraphs", [])
    accepted = [p["rewritten"] for p in paragraphs]
    buffer = io.BytesIO()
    document = SimpleDocTemplate(buffer, pagesize=A4, title="Inkwell export")
    styles = getSampleStyleSheet()
    flowables = []
    for index, text in enumerate(accepted):
        flowables.append(Paragraph(text.replace("&", "&amp;"), styles["BodyText"]))
        if index < len(accepted) - 1:
            flowables.append(Spacer(1, 10))
    document.build(flowables)
    buffer.seek(0)
    return StreamingResponse(
        buffer,
        media_type="application/pdf",
        headers={"Content-Disposition": 'attachment; filename="inkwell-export.pdf"'},
    )
