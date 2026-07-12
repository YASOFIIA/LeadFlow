import pytest
from unittest.mock import patch, MagicMock
from domain.entities.lead import Lead
from infrastructure.webhook.http_webhook_service import HttpWebhookService
import httpx

@pytest.mark.asyncio
@patch('infrastructure.webhook.http_webhook_service.httpx.AsyncClient.post')
@patch('infrastructure.webhook.http_webhook_service.asyncio.sleep')
async def test_webhook_retry_success_after_failure(mock_sleep, mock_post):
    lead = Lead()
    service = HttpWebhookService("http://test.url")
    
    # Mock post to fail twice, then succeed
    mock_response = MagicMock()
    mock_response.raise_for_status.return_value = None
    
    mock_post.side_effect = [
        httpx.RequestError("Error 1"),
        httpx.RequestError("Error 2"),
        mock_response
    ]
    
    result = await service.send_lead(lead)
    assert result is True
    assert mock_post.call_count == 3
    assert mock_sleep.call_count == 2

@pytest.mark.asyncio
@patch('infrastructure.webhook.http_webhook_service.httpx.AsyncClient.post')
@patch('infrastructure.webhook.http_webhook_service.asyncio.sleep')
async def test_webhook_retry_failure(mock_sleep, mock_post):
    lead = Lead()
    service = HttpWebhookService("http://test.url")
    
    # Fail always
    mock_post.side_effect = httpx.RequestError("Always fail")
    
    result = await service.send_lead(lead)
    assert result is False
    assert mock_post.call_count == 3
    assert mock_sleep.call_count == 2
