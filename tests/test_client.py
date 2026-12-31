"""Tests for OllamaClient."""

import json
from unittest.mock import MagicMock, patch

import pytest
import requests as real_requests

from agent_reasoning.client import OllamaClient, OllamaError


def _make_client():
    """Create an OllamaClient with explicit base_url (skips config)."""
    return OllamaClient(model="test-model", base_url="http://localhost:11434")


class TestOllamaClient:
    @patch("agent_reasoning.client._SESSION")
    def test_generate_streaming(self, mock_req):
        """Streaming generate should yield chunks."""
        client = _make_client()
        lines = [
            json.dumps({"response": "Hello", "done": False}).encode(),
            json.dumps({"response": " world", "done": False}).encode(),
            json.dumps({"response": "", "done": True}).encode(),
        ]
        mock_response = MagicMock()
        mock_response.iter_lines.return_value = lines
        mock_response.raise_for_status = MagicMock()
        mock_req.post.return_value = mock_response

        chunks = list(client.generate("test prompt"))
        # The done=True chunk yields its (empty) response before breaking
        assert chunks == ["Hello", " world", ""]

    @patch("agent_reasoning.client._SESSION")
    def test_generate_non_streaming(self, mock_req):
        """Non-streaming generate should yield single response."""
        client = _make_client()
        mock_response = MagicMock()
        mock_response.json.return_value = {"response": "Full response"}
        mock_response.raise_for_status = MagicMock()
        mock_req.post.return_value = mock_response

        chunks = list(client.generate("test", stream=False))
        assert chunks == ["Full response"]

    @patch("agent_reasoning.client._SESSION")
    def test_generate_connection_error(self, mock_req):
        """Connection errors raise, so an outage can never be read as an answer."""
        client = _make_client()
        mock_req.post.side_effect = real_requests.exceptions.ConnectionError("Connection refused")

        with pytest.raises(OllamaError, match="Connection refused"):
            list(client.generate("test"))

    @patch("agent_reasoning.client._SESSION")
    def test_generate_passes_stop_tokens(self, mock_req):
        """Stop tokens should be passed to the API."""
        client = _make_client()
        mock_response = MagicMock()
        mock_response.json.return_value = {"response": "ok"}
        mock_response.raise_for_status = MagicMock()
        mock_req.post.return_value = mock_response

        list(client.generate("test", stream=False, stop=["Observation:"]))
        call_data = mock_req.post.call_args[1]["json"]
        assert call_data["options"]["stop"] == ["Observation:"]
        assert "stop" not in call_data

    @patch("agent_reasoning.client._SESSION")
    def test_generate_passes_system_prompt(self, mock_req):
        """System prompt should be passed to the API."""
        client = _make_client()
        mock_response = MagicMock()
        mock_response.json.return_value = {"response": "ok"}
        mock_response.raise_for_status = MagicMock()
        mock_req.post.return_value = mock_response

        list(client.generate("test", stream=False, system="You are helpful"))
        call_data = mock_req.post.call_args[1]["json"]
        assert call_data["system"] == "You are helpful"

    @patch("agent_reasoning.client._SESSION")
    def test_generate_default_params(self, mock_req):
        """Default parameters should be set correctly."""
        client = _make_client()
        mock_response = MagicMock()
        mock_response.json.return_value = {"response": "ok"}
        mock_response.raise_for_status = MagicMock()
        mock_req.post.return_value = mock_response

        list(client.generate("test", stream=False))
        call_data = mock_req.post.call_args[1]["json"]
        assert call_data["options"]["temperature"] == 0.7
        assert call_data["options"]["top_k"] == 40
        assert call_data["options"]["top_p"] == 0.9
        assert call_data["options"]["num_predict"] == 2048

    @patch("agent_reasoning.client._SESSION")
    def test_generate_no_stop_when_none(self, mock_req):
        """Stop tokens should NOT be in the payload when not provided."""
        client = _make_client()
        mock_response = MagicMock()
        mock_response.json.return_value = {"response": "ok"}
        mock_response.raise_for_status = MagicMock()
        mock_req.post.return_value = mock_response

        list(client.generate("test", stream=False))
        call_data = mock_req.post.call_args[1]["json"]
        assert "stop" not in call_data["options"]

    @patch("agent_reasoning.client._SESSION")
    def test_generate_no_system_when_none(self, mock_req):
        """System prompt should NOT be in the payload when not provided."""
        client = _make_client()
        mock_response = MagicMock()
        mock_response.json.return_value = {"response": "ok"}
        mock_response.raise_for_status = MagicMock()
        mock_req.post.return_value = mock_response

        list(client.generate("test", stream=False))
        call_data = mock_req.post.call_args[1]["json"]
        assert "system" not in call_data

    @patch("agent_reasoning.client._SESSION")
    def test_generate_uses_correct_url(self, mock_req):
        """Should POST to /api/generate on the configured base_url."""
        client = _make_client()
        mock_response = MagicMock()
        mock_response.json.return_value = {"response": "ok"}
        mock_response.raise_for_status = MagicMock()
        mock_req.post.return_value = mock_response

        list(client.generate("test", stream=False))
        url = mock_req.post.call_args[0][0]
        assert url == "http://localhost:11434/api/generate"

    @patch("agent_reasoning.client._SESSION")
    def test_generate_sends_model_name(self, mock_req):
        """Should include the model name in the request payload."""
        client = _make_client()
        mock_response = MagicMock()
        mock_response.json.return_value = {"response": "ok"}
        mock_response.raise_for_status = MagicMock()
        mock_req.post.return_value = mock_response

        list(client.generate("test", stream=False))
        call_data = mock_req.post.call_args[1]["json"]
        assert call_data["model"] == "test-model"

    @patch("agent_reasoning.client._SESSION")
    def test_generate_sends_prompt(self, mock_req):
        """Should include the prompt text in the request payload."""
        client = _make_client()
        mock_response = MagicMock()
        mock_response.json.return_value = {"response": "ok"}
        mock_response.raise_for_status = MagicMock()
        mock_req.post.return_value = mock_response

        list(client.generate("my custom prompt", stream=False))
        call_data = mock_req.post.call_args[1]["json"]
        assert call_data["prompt"] == "my custom prompt"

    @patch("agent_reasoning.client._SESSION")
    def test_generate_streaming_done_behavior(self, mock_req):
        """Streaming yields content from done=True chunk, then stops."""
        client = _make_client()
        lines = [
            json.dumps({"response": "only chunk", "done": False}).encode(),
            json.dumps({"response": "also yielded", "done": True}).encode(),
        ]
        mock_response = MagicMock()
        mock_response.iter_lines.return_value = lines
        mock_response.raise_for_status = MagicMock()
        mock_req.post.return_value = mock_response

        chunks = list(client.generate("test"))
        # The code yields content THEN checks done, so both appear
        assert "only chunk" in chunks
        assert "also yielded" in chunks
        assert len(chunks) == 2

    @patch("agent_reasoning.client._SESSION")
    def test_generate_empty_response_field(self, mock_req):
        """Non-streaming with empty response should yield empty string."""
        client = _make_client()
        mock_response = MagicMock()
        mock_response.json.return_value = {}
        mock_response.raise_for_status = MagicMock()
        mock_req.post.return_value = mock_response

        chunks = list(client.generate("test", stream=False))
        assert chunks == [""]

    @patch("agent_reasoning.client._SESSION")
    def test_generate_custom_temperature(self, mock_req):
        """Custom temperature should override the default."""
        client = _make_client()
        mock_response = MagicMock()
        mock_response.json.return_value = {"response": "ok"}
        mock_response.raise_for_status = MagicMock()
        mock_req.post.return_value = mock_response

        list(client.generate("test", stream=False, temperature=0.2))
        call_data = mock_req.post.call_args[1]["json"]
        assert call_data["options"]["temperature"] == 0.2

    @patch("agent_reasoning.client._SESSION")
    def test_generate_mid_stream_error(self, mock_req):
        """An error Ollama reports after streaming has begun raises too."""
        client = _make_client()
        mock_req.post.return_value.iter_lines.return_value = [
            json.dumps({"response": "par", "done": False}).encode(),
            json.dumps({"error": "out of memory"}).encode(),
        ]

        with pytest.raises(OllamaError, match="out of memory"):
            list(client.generate("test"))

    @patch("agent_reasoning.client._SESSION")
    def test_generate_drains_and_closes_stream(self, mock_req):
        """After the done chunk the body is drained and the response is closed."""
        client = _make_client()
        lines = iter(
            [
                json.dumps({"response": "a", "done": False}).encode(),
                json.dumps({"response": "", "done": True}).encode(),
                b"",
            ]
        )
        mock_response = MagicMock()
        mock_response.iter_lines.return_value = lines
        mock_req.post.return_value = mock_response

        assert list(client.generate("test")) == ["a", ""]
        assert next(lines, None) is None
        mock_response.close.assert_called_once()

    @patch("agent_reasoning.client._SESSION")
    def test_generate_closes_response_on_early_exit(self, mock_req):
        """Abandoning the generator mid-stream still releases the connection."""
        client = _make_client()
        mock_response = MagicMock()
        mock_response.iter_lines.return_value = [
            json.dumps({"response": "a", "done": False}).encode(),
            json.dumps({"response": "b", "done": False}).encode(),
        ]
        mock_req.post.return_value = mock_response

        gen = client.generate("test")
        assert next(gen) == "a"
        gen.close()
        mock_response.close.assert_called_once()

    def test_clients_share_one_pooled_session(self):
        """Every client uses the module session so connections are reused."""
        from agent_reasoning import client as client_mod

        session = client_mod._get_session()
        assert isinstance(session, real_requests.Session)
        adapter = session.get_adapter("http://localhost:11434")
        assert adapter._pool_maxsize >= 16
        assert client_mod._get_session() is session


if __name__ == "__main__":
    pytest.main([__file__, "-v"])


class TestThinkingModels:
    """Thinking tokens count against num_predict, so they can crowd out the answer."""

    def _generate(self, body, stream=False, think=None, **kwargs):
        with patch("agent_reasoning.client._SESSION") as session:
            response = session.post.return_value
            response.json.return_value = body
            response.iter_lines.return_value = [json.dumps(body).encode()]
            client = OllamaClient(model="m", base_url="http://test", think=think)
            chunks = list(client.generate("q", stream=stream, **kwargs))
            return chunks, session.post.call_args[1]["json"]

    @pytest.mark.parametrize("think", [None, True])
    def test_short_capped_replies_never_think(self, think):
        _, sent = self._generate({"response": "0.8", "done": True}, think=think, num_predict=16)
        assert sent["think"] is False

    def test_thinking_is_off_unless_the_caller_asks(self):
        _, sent = self._generate({"response": "ok", "done": True})
        assert sent["think"] is False
        _, sent = self._generate({"response": "ok", "done": True}, think=True)
        assert sent["think"] is True

    def test_context_fits_multi_step_prompts_and_can_be_overridden(self):
        _, sent = self._generate({"response": "ok", "done": True})
        assert sent["options"]["num_ctx"] == 16384
        with patch("agent_reasoning.client._SESSION") as session:
            session.post.return_value.json.return_value = {"response": "ok"}
            client = OllamaClient(model="m", base_url="http://test", options={"num_ctx": 4096})
            list(client.generate("q", stream=False))
            assert session.post.call_args[1]["json"]["options"]["num_ctx"] == 4096

    @pytest.mark.parametrize("stream", [True, False])
    def test_budget_spent_on_thinking_is_an_error(self, stream):
        body = {"response": "", "thinking": "hmm", "done": True, "done_reason": "length"}
        with pytest.raises(OllamaError, match="token limit"):
            self._generate(body, stream=stream)

    @pytest.mark.parametrize("stream", [True, False])
    def test_truncated_text_is_still_returned(self, stream):
        body = {"response": "partial", "done": True, "done_reason": "length"}
        chunks, _ = self._generate(body, stream=stream)
        assert chunks == ["partial"]
