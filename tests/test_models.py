import sys
from unittest.mock import MagicMock, patch

import pytest
import requests

sys.path.insert(0, "src")

from models import (
    DEFAULT_MODEL,
    Model,
    ModelNotFoundError,
    _lookup_meta,
    check_subscription,
    list_local_models,
    select_model,
    with_fallback,
)


# ---------------------------------------------------------------------------
# _lookup_meta
# ---------------------------------------------------------------------------

def test_lookup_meta_exact_prefix():
    meta = _lookup_meta("smollm2:135m")
    assert meta["context"] == "8k"
    assert meta["best_for"] == "Quick tasks"


def test_lookup_meta_unknown_returns_fallback():
    meta = _lookup_meta("unknown-model:latest")
    assert meta["context"] == "—"
    assert meta["best_for"] == "—"


def test_lookup_meta_coder_variant():
    meta = _lookup_meta("qwen2.5-coder:7b")
    assert meta["best_for"] == "Coding"


# ---------------------------------------------------------------------------
# list_local_models
# ---------------------------------------------------------------------------

TAGS_RESPONSE = {
    "models": [
        {"name": "smollm2:135m"},
        {"name": "llama3.2:3b"},
    ]
}


def test_list_local_models_returns_model_list():
    mock_resp = MagicMock()
    mock_resp.json.return_value = TAGS_RESPONSE
    mock_resp.raise_for_status.return_value = None

    with patch("models.requests.get", return_value=mock_resp):
        models = list_local_models()

    assert len(models) == 2
    assert models[0].name == "smollm2:135m"
    assert models[0].type == "Local"
    assert models[0].available is True
    assert models[1].name == "llama3.2:3b"
    assert models[1].context == "128k"


def test_list_local_models_empty_response():
    mock_resp = MagicMock()
    mock_resp.json.return_value = {"models": []}
    mock_resp.raise_for_status.return_value = None

    with patch("models.requests.get", return_value=mock_resp):
        models = list_local_models()

    assert models == []


def test_list_local_models_connection_error_exits():
    with patch("models.requests.get", side_effect=requests.ConnectionError):
        with pytest.raises(SystemExit) as exc_info:
            console = MagicMock()
            select_model(console)
        assert exc_info.value.code == 1


def test_list_local_models_timeout_exits():
    with patch("models.requests.get", side_effect=requests.Timeout):
        with pytest.raises(SystemExit) as exc_info:
            select_model(MagicMock())
        assert exc_info.value.code == 1


def test_select_model_exits_when_no_local_models():
    mock_resp = MagicMock()
    mock_resp.json.return_value = {"models": []}
    mock_resp.raise_for_status.return_value = None

    with patch("models.requests.get", return_value=mock_resp):
        with pytest.raises(SystemExit) as exc_info:
            select_model(MagicMock())
        assert exc_info.value.code == 1


# ---------------------------------------------------------------------------
# check_subscription (stub)
# ---------------------------------------------------------------------------

def test_check_subscription_returns_empty_list():
    assert check_subscription() == []


# ---------------------------------------------------------------------------
# select_model — single model auto-selects
# ---------------------------------------------------------------------------

def test_select_model_single_model_auto_selects():
    mock_resp = MagicMock()
    mock_resp.json.return_value = {"models": [{"name": "smollm2:135m"}]}
    mock_resp.raise_for_status.return_value = None

    with patch("models.requests.get", return_value=mock_resp):
        result = select_model(MagicMock())

    assert result == "smollm2:135m"


# ---------------------------------------------------------------------------
# select_model — multiple models, valid choice
# ---------------------------------------------------------------------------

def test_select_model_valid_number_choice():
    mock_resp = MagicMock()
    mock_resp.json.return_value = TAGS_RESPONSE
    mock_resp.raise_for_status.return_value = None

    with patch("models.requests.get", return_value=mock_resp), \
         patch("models.Prompt.ask", return_value="2"):
        result = select_model(MagicMock())

    assert result == "llama3.2:3b"


def test_select_model_enter_confirms_default():
    mock_resp = MagicMock()
    mock_resp.json.return_value = TAGS_RESPONSE
    mock_resp.raise_for_status.return_value = None

    # Prompt.ask returns the default value when user hits Enter
    with patch("models.requests.get", return_value=mock_resp), \
         patch("models.Prompt.ask", return_value="1"):
        result = select_model(MagicMock())

    assert result == "smollm2:135m"


# ---------------------------------------------------------------------------
# select_model — invalid input falls back to default
# ---------------------------------------------------------------------------

def test_select_model_invalid_input_returns_default():
    mock_resp = MagicMock()
    mock_resp.json.return_value = TAGS_RESPONSE
    mock_resp.raise_for_status.return_value = None

    with patch("models.requests.get", return_value=mock_resp), \
         patch("models.Prompt.ask", return_value="99"):
        result = select_model(MagicMock())

    assert result == DEFAULT_MODEL


# ---------------------------------------------------------------------------
# with_fallback
# ---------------------------------------------------------------------------

def test_with_fallback_success_returns_result():
    chat_fn = MagicMock(return_value="hello")
    result = with_fallback("smollm2:135m", chat_fn, MagicMock())
    assert result == "hello"
    chat_fn.assert_called_once_with("smollm2:135m")


def test_with_fallback_on_model_not_found_uses_default():
    call_count = {"n": 0}

    def chat_fn(model: str) -> str:
        call_count["n"] += 1
        if call_count["n"] == 1:
            raise ModelNotFoundError(model)
        return f"reply from {model}"

    console = MagicMock()
    result = with_fallback("missing-model:7b", chat_fn, console)

    assert result == f"reply from {DEFAULT_MODEL}"
    assert call_count["n"] == 2
    console.print.assert_called_once()
