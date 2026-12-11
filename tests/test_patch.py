import pytest

from app.services.patch import (
    parse_edits,
    preview_edits
)


def make_edit(
    path="cart.py",
    old_text="return total + 10",
    new_text="return total"
):
    return {
        "path": path,
        "old_text": old_text,
        "new_text": new_text
    }


def test_valid_patch():

    files = {
        "cart.py": "return total + 10\n"
    }

    result = preview_edits(
        files,
        [make_edit()]
    )

    assert result["updated_files"]["cart.py"] == (
        "return total\n"
    )

    assert result["modified_files"] == ["cart.py"]

    assert "-return total + 10" in result["diff"]
    assert "+return total" in result["diff"]

    # Original source must remain unchanged.
    assert files["cart.py"] == "return total + 10\n"


def test_unauthorized_file():

    with pytest.raises(ValueError):

        preview_edits(
            {"cart.py": "return total + 10"},
            [make_edit(path="../secret.py")]
        )


def test_missing_original_code():

    with pytest.raises(ValueError):

        preview_edits(
            {"cart.py": "return 100"},
            [make_edit()]
        )


def test_ambiguous_match():

    files = {
        "cart.py": (
            "return total + 10\n"
            "return total + 10\n"
        )
    }

    with pytest.raises(ValueError):

        preview_edits(
            files,
            [make_edit()]
        )


def test_duplicate_edit():

    with pytest.raises(ValueError):

        preview_edits(
            {"cart.py": "return total + 10"},
            [make_edit(), make_edit()]
        )


def test_no_changes():

    with pytest.raises(ValueError):

        preview_edits(
            {"cart.py": "return total + 10"},
            [
                make_edit(
                    new_text="return total + 10"
                )
            ]
        )


def test_invalid_json():

    with pytest.raises(ValueError):

        parse_edits("This is not JSON")


def test_parse_json():

    response = """
    {
        "edits": [
            {
                "path": "cart.py",
                "old_text": "return total + 10",
                "new_text": "return total"
            }
        ]
    }
    """

    edits = parse_edits(response)

    assert edits == [make_edit()]
