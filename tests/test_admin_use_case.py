import pytest
from unittest.mock import AsyncMock, MagicMock
from domain.entities.lead import Lead
from application.use_cases.admin_use_case import AdminUseCase

@pytest.mark.asyncio
async def test_get_failed_leads():
    # Setup mocks
    mock_lead_repo = MagicMock()
    mock_webhook = MagicMock()
    
    expected_leads = [
        Lead(name="Lead 1", status="failed"),
        Lead(name="Lead 2", status="failed")
    ]
    mock_lead_repo.get_failed_leads = AsyncMock(return_value=expected_leads)
    
    use_case = AdminUseCase(lead_repo=mock_lead_repo, webhook_service=mock_webhook)
    result = await use_case.get_failed_leads()
    
    assert result == expected_leads
    mock_lead_repo.get_failed_leads.assert_called_once()

@pytest.mark.asyncio
async def test_get_stats():
    # Setup mocks
    mock_lead_repo = MagicMock()
    mock_webhook = MagicMock()
    
    expected_stats = [("collecting", 5), ("submitted", 10), ("failed", 2)]
    mock_lead_repo.get_stats = AsyncMock(return_value=expected_stats)
    
    use_case = AdminUseCase(lead_repo=mock_lead_repo, webhook_service=mock_webhook)
    result = await use_case.get_stats()
    
    assert result == expected_stats
    mock_lead_repo.get_stats.assert_called_once()

@pytest.mark.asyncio
async def test_resend_failed_leads():
    # Setup mocks
    mock_lead_repo = MagicMock()
    mock_webhook = MagicMock()
    
    lead_success = Lead(name="Success Lead", status="failed")
    lead_fail = Lead(name="Fail Lead", status="failed")
    
    mock_lead_repo.get_failed_leads = AsyncMock(return_value=[lead_success, lead_fail])
    mock_lead_repo.save_lead = AsyncMock()
    
    # First resend succeeds, second fails
    mock_webhook.send_lead = AsyncMock(side_effect=[True, False])
    
    use_case = AdminUseCase(lead_repo=mock_lead_repo, webhook_service=mock_webhook)
    success_count, fail_count = await use_case.resend_failed_leads()
    
    assert success_count == 1
    assert fail_count == 1
    
    # Verifications
    assert lead_success.status == "submitted"
    assert lead_fail.status == "failed"  # Remains failed
    
    mock_lead_repo.save_lead.assert_called_once_with(lead_success)
    assert mock_webhook.send_lead.call_count == 2
