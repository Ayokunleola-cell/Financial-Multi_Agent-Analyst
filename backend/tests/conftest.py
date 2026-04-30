"""
Test Configuration
Shared fixtures and configuration for all tests.
"""
import pytest
import pytest_asyncio
import os
import sys

# Add the app directory to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))


@pytest.fixture(scope="session")
def anyio_backend():
    """Use asyncio as the async backend."""
    return "asyncio"
