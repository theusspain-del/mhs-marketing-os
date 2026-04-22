import json

def get_mock_response(agent_name: str, user_message: str) -> str:
    """Returns a deterministic mock JSON response based on the agent and attempt number."""
    
    is_revision = "[REVISED]" in user_message

    if agent_name == "creative_director":
        if is_revision:
            draft = "[MOCK] [REVISED] O mercado brasileiro paga caro por conexões. A MHS Importadora audita fábricas e garante sua margem."
        else:
            draft = "[MOCK] O mercado brasileiro paga caro por conexões. A MHS muda isso."
            
        return json.dumps({
            "primary_hook": "[MOCK] O custo invisível das conexões hidráulicas.",
            "core_message": "[MOCK] Reduza custos com sourcing estratégico.",
            "call_to_action": "[MOCK] Fale com a MHS Importadora.",
            "visual_direction": "[MOCK] Foto industrial premium.",
            "draft_copy": draft
        })

    elif agent_name == "copy_chief":
        if not is_revision:
            return json.dumps({
                "copy_quality_score": 7.0,
                "hooks_feedback": "[MOCK] Hook is weak.",
                "persuasion_feedback": "[MOCK] Needs more urgency.",
                "clarity_feedback": "[MOCK] Clear enough.",
                "rewrite_demands": [
                    {"location": "Headline", "issue": "Weak hook", "direction": "Make it punchier"}
                ]
            })
        else:
            return json.dumps({
                "copy_quality_score": 9.5,
                "hooks_feedback": "[MOCK] Hook is excellent.",
                "persuasion_feedback": "[MOCK] Highly persuasive.",
                "clarity_feedback": "[MOCK] Crystal clear.",
                "rewrite_demands": []
            })

    elif agent_name == "brand_guardian":
        if not is_revision:
            return json.dumps({
                "brand_approval_score": 7.0,
                "approved": False,
                "violations": ["[MOCK] Used a forbidden phrase"],
                "revision_notes": ["[MOCK] Fix tone"],
                "must_rewrite": ["[MOCK] Remove generic terms"]
            })
        else:
            return json.dumps({
                "brand_approval_score": 9.5,
                "approved": True,
                "violations": [],
                "revision_notes": [],
                "must_rewrite": []
            })

    elif agent_name == "anti_generic_critic":
        if not is_revision:
            return json.dumps({
                "anti_generic_score": 7.0,
                "approved": False,
                "detected_patterns": ["[MOCK] 'solução completa'"],
                "cliche_count": 1,
                "rewrite_demands": [
                    {"location": "Body", "issue": "Cliche", "direction": "Remove cliche"}
                ]
            })
        else:
            return json.dumps({
                "anti_generic_score": 9.5,
                "approved": True,
                "detected_patterns": [],
                "cliche_count": 0,
                "rewrite_demands": []
            })

    return "{}"

def get_mock_rewrite(user_message: str) -> str:
    """Returns a mocked rewritten content."""
    # We append [REVISED] so the agents know to pass it on the next loop
    return "[MOCK] [REVISED] O mercado brasileiro paga caro por conexões. A MHS Importadora audita fábricas e garante sua margem."
