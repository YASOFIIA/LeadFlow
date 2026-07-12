from domain.entities.lead import Lead
from domain.entities.ai_response import AIResponse, ExtractedLeadInfo
from application.use_cases.chat_use_case import ChatUseCase

def test_should_submit_lead():
    # Instantiate the use case with mock dependencies
    use_case = ChatUseCase(None, None, None, None, None)
    ai_response = AIResponse(
        reply_to_user="Thanks!",
        lead_info=ExtractedLeadInfo(name="Alice", contact="foo@bar.com", service_interested="Design"),
        next_action="submit_lead",
        confidence=0.9
    )
    
    # Ready lead (name + contact + service)
    lead_ready = Lead(name="Alice", contact="foo@bar.com", service_interested="Design")
    assert use_case._should_submit_lead(ai_response, lead_ready) is True
    
    # Missing name
    lead_no_name = Lead(contact="foo@bar.com", service_interested="Design")
    assert use_case._should_submit_lead(ai_response, lead_no_name) is False
    
    # Missing contact
    lead_no_contact = Lead(name="Alice", service_interested="Design")
    assert use_case._should_submit_lead(ai_response, lead_no_contact) is False
    
    # AI not confident
    ai_response_low_conf = ai_response.model_copy(update={"confidence": 0.5})
    assert use_case._should_submit_lead(ai_response_low_conf, lead_ready) is False
    
    # AI says different action
    ai_response_ask = ai_response.model_copy(update={"next_action": "ask_contact"})
    assert use_case._should_submit_lead(ai_response_ask, lead_ready) is False
    
    # Already submitted
    lead_submitted = Lead(name="Alice", contact="foo@bar.com", service_interested="Design", status="submitted")
    assert use_case._should_submit_lead(ai_response, lead_submitted) is False
