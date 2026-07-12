import pytest
from domain.entities.ai_response import AIResponse
from pydantic import ValidationError

def test_ai_response_valid():
    json_data = '''
    {
        "reply_to_user": "Sure, let me help.",
        "lead_info": {
            "name": "Alex",
            "contact": "alex@mail.com",
            "service_interested": "SEO",
            "budget": null,
            "timeline": null,
            "extra_details": null
        },
        "next_action": "submit_lead",
        "confidence": 0.9,
        "missing_fields": [],
        "submit_reason": "User provided email and request."
    }
    '''
    response = AIResponse.model_validate_json(json_data)
    assert response.next_action == "submit_lead"
    assert response.confidence == 0.9
    assert response.lead_info.name == "Alex"
    assert response.lead_info.contact == "alex@mail.com"

def test_ai_response_invalid_action_is_normalized():
    """Invalid next_action values are normalized to 'ask_clarification'."""
    json_data = '''
    {
        "reply_to_user": "Hello",
        "lead_info": {},
        "next_action": "invalid_action",
        "confidence": 0.9
    }
    '''
    response = AIResponse.model_validate_json(json_data)
    assert response.next_action == "ask_clarification"
