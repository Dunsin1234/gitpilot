import json

from unittest.mock import patch

from app.agents.coding import coding_agent


def test_coding_agent():

    state = {
        "issue": "Unexpected additional cart charge",
        "analysis": "An extra 10 is added to the total",
        "plan": "Remove the additional charge",

        "editable_files": {
            "cart.py": "return total + 10\n"
        }
    }

    mock_response = json.dumps({
        "edits": [
            {
                "path": "cart.py",
                "old_text": "return total + 10",
                "new_text": "return total"
            }
        ]
    })

    with patch(
        "app.agents.coding.generate_response",
        return_value=mock_response
    ) as mock_llm:

        result = coding_agent(state)

    mock_llm.assert_called_once()

    assert result["modified_files"] == ["cart.py"]

    assert result["updated_files"]["cart.py"] == (
        "return total\n"
    )

    assert "+return total" in result["patch"]
