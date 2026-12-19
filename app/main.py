from dataclasses import asdict

from fastapi import FastAPI
from pydantic import BaseModel

from .engine import scan

app = FastAPI(title="Prompt Injection Firewall", version="0.1.0")


class ScanRequest(BaseModel):
    text: str
    untrusted_source: bool = False  # True for retrieved web/doc/email content


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/scan")
def scan_endpoint(req: ScanRequest):
    return asdict(scan(req.text, req.untrusted_source))
