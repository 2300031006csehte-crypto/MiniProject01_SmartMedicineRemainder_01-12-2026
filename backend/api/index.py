"""Vercel Python serverless entrypoint exposing the MediPal FastAPI application."""

from pathlib import Path
import sys

BACKEND_DIR = str(Path(__file__).resolve().parent.parent)
if BACKEND_DIR not in sys.path:
    sys.path.insert(0, BACKEND_DIR)

from app.main import app  # noqa: E402, F401
