"""Pytest configuration and shared fixtures."""
import os
import pytest

# Set dummy env vars so modules can be imported without a real DB or API keys
os.environ.setdefault("DATABASE_URL", "postgresql://signalsmith:signalsmith@localhost:5433/signalsmith")
os.environ.setdefault("GROQ_API_KEY", "dummy-key-for-tests")
os.environ.setdefault("FINNHUB_API_KEY", "dummy-key-for-tests")
os.environ.setdefault("ENVIRONMENT", "test")
