"""
Test suite for gamma_client.py async functions.
"""
import os
import asyncio
import pytest
from unittest.mock import patch, AsyncMock
import gamma_client

# Set a dummy API key for testing
def setup_module(module):
    os.environ['GAMMA_API_KEY'] = 'dummy-key'

@pytest.mark.asyncio
async def test_post_generation_success():
    """Test _post_generation returns response on success."""
    # Mock aiohttp's async context manager for session.post
    class MockResponse:
        def __init__(self):
            self.status = 200
            self.ok = True
        async def text(self):
            return '{"id": "123"}'
        async def json(self):
            return {"id": "123"}
        def raise_for_status(self):
            pass
    class MockCM:
        async def __aenter__(self):
            return MockResponse()
        async def __aexit__(self, exc_type, exc, tb):
            pass
    from unittest.mock import Mock
    mock_session = Mock()
    mock_session.post.return_value = MockCM()
    headers = {}
    resp, err = await gamma_client._post_generation('test deck', gamma_client.THEME_PRIMARY, headers, mock_session)
    assert resp.status == 200
    assert err is None

@pytest.mark.asyncio
async def test_generate_gamma_deck_no_api_key(monkeypatch):
    """Test generate_gamma_deck fails if no API key."""
    monkeypatch.delenv('GAMMA_API_KEY', raising=False)
    result = await gamma_client.generate_gamma_deck('test deck')
    assert result['status'] == 'failed'
    assert 'not set' in result['error_message']

# More tests can be added for polling and error cases
