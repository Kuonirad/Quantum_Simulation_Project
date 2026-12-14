"""Run from the checkout with uvicorn backend.app.main:app."""

from quantum_simulation.api import app

__all__ = ["app"]
