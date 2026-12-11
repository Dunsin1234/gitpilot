import pytest

from app.services.repository import (
    validate_repository_url,
    is_supported_file
)


def test_valid_repository_url():
    result = validate_repository_url(
        "https://github.com/pallets/itsdangerous"
    )

    assert result == (
        "https://github.com/pallets/itsdangerous.git"
    )


@pytest.mark.parametrize("url", [
    "https://google.com/example/repo",
    "http://github.com/user/repo",
    "file:///etc/passwd",
    "https://github.com/user/../repo",
    "https://github.com/user/repo?token=test"
])
def test_invalid_repository_url(url):
    with pytest.raises(ValueError):
        validate_repository_url(url)


def test_supported_python_file():
    assert is_supported_file("src/main.py")


def test_unsupported_binary_file():
    assert not is_supported_file("images/logo.png")


def test_ignore_environment_file():
    assert not is_supported_file(".env")


def test_ignore_dependencies():
    assert not is_supported_file(
        "node_modules/package/index.js"
    )


def test_ignore_credentials():
    assert not is_supported_file(
        "src/credentials.py"
    )
