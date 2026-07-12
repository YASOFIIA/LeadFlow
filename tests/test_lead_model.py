from domain.entities.lead import Lead

def test_lead_model_has_required_data():
    # If no contact, not ready (even with name)
    lead = Lead(name="John", service_interested="Web Dev")
    assert not lead.has_required_submit_data
    
    # If contact but no service/details, not ready
    lead2 = Lead(name="John", contact="john@example.com")
    assert not lead2.has_required_submit_data
    
    # If contact + service but no name, not ready
    lead3_no_name = Lead(contact="john@example.com", service_interested="Web Dev")
    assert not lead3_no_name.has_required_submit_data
    
    # If name + contact + service, ready
    lead3 = Lead(name="John", contact="john@example.com", service_interested="Web Dev")
    assert lead3.has_required_submit_data
    
    # username is not contact
    lead4 = Lead(name="John", telegram_username="johnny", service_interested="Web Dev")
    assert not lead4.has_required_submit_data

def test_lead_defaults():
    lead = Lead()
    assert lead.status == "collecting"
    assert lead.contact is None
