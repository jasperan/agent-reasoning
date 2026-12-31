"""Tests for ReasoningEnsemble."""

import asyncio
from unittest.mock import patch

import numpy as np
import pytest

from agent_reasoning.agents import ReasoningResult
from agent_reasoning.ensemble import ReasoningEnsemble


class TestReasoningEnsemble:
    """Test suite for ReasoningEnsemble."""

    def test_available_strategies(self):
        """Test that all strategies are available."""
        ensemble = ReasoningEnsemble()
        strategies = ensemble.available_strategies

        assert "cot" in strategies
        assert "tot" in strategies
        assert "react" in strategies
        assert "consistency" in strategies
        assert "standard" in strategies
        assert "debate" in strategies
        assert "adversarial" in strategies
        assert "mcts" in strategies
        assert "monte_carlo" in strategies
        assert "analogical" in strategies
        assert "analogy" in strategies
        assert "socratic" in strategies
        assert "questioning" in strategies
        assert "meta" in strategies
        assert "auto" in strategies

    def test_single_strategy_no_voting(self):
        """Test that single strategy bypasses voting."""
        ensemble = ReasoningEnsemble()

        with patch.object(ensemble, "_run_single_strategy") as mock_run:
            mock_run.return_value = ("Test response", 100.0)

            result = asyncio.run(ensemble.run("test query", ["cot"]))

            assert result["winner"]["strategy"] == "cot"
            assert result["winner"]["response"] == "Test response"
            assert result["voting_details"] is None

    def test_cluster_by_similarity(self):
        """Test similarity clustering."""
        ensemble = ReasoningEnsemble(similarity_threshold=0.9)

        # Create mock embeddings - two similar, one different
        embeddings = np.array(
            [
                [1.0, 0.0, 0.0],  # Response 0
                [0.99, 0.1, 0.0],  # Response 1 - similar to 0
                [0.0, 1.0, 0.0],  # Response 2 - different
            ]
        )

        clusters = ensemble._cluster_by_similarity(embeddings)

        # Should have 2 clusters
        assert len(clusters) == 2

    def test_invalid_strategy_skipped(self):
        """Test that invalid strategies are skipped with warning."""
        ensemble = ReasoningEnsemble()

        with patch.object(ensemble, "_run_single_strategy") as mock_run:
            mock_run.return_value = ("Test response", 100.0)

            asyncio.run(ensemble.run("test", ["cot", "invalid_strategy"]))

            # Should only run cot
            assert mock_run.call_count == 1

    def test_empty_strategies_returns_error(self):
        """Test handling of empty strategy list."""
        ensemble = ReasoningEnsemble()

        result = asyncio.run(ensemble.run("test", []))

        assert result["winner"]["strategy"] is None
        assert "No valid strategies" in result["winner"]["response"]

    def test_host_and_config_reach_the_agent(self):
        """The ensemble talks to its own host and applies per-strategy settings."""
        seen = {}

        def solve(agent, query):
            seen.update(host=agent.client.base_url, depth=agent.depth)
            return ReasoningResult(answer="42", trace="")

        ensemble = ReasoningEnsemble(host="http://ollama.test:1234")
        with patch("agent_reasoning.agents.tot.ToTAgent.solve", solve):
            asyncio.run(ensemble.run("q", ["tot"], {"tot": {"depth": 1}}))

        assert seen["host"].startswith("http://ollama.test:1234")
        assert seen["depth"] == 1

    def test_responses_are_reported_as_they_finish(self):
        """A fast strategy is reported before a slow one; a failure does not hide either."""
        ensemble = ReasoningEnsemble()
        reported = []

        async def run_one(query, strategy, config):
            if strategy == "tot":
                raise RuntimeError("model not found")
            await asyncio.sleep(0.05 if strategy == "cot" else 0)
            return "42", 1.0

        with patch.object(ensemble, "_run_single_strategy", run_one):
            with patch.object(ensemble, "_majority_vote", return_value=({}, {})):
                result = asyncio.run(
                    ensemble.run("q", ["cot", "react", "tot"], on_response=reported.append)
                )

        assert reported[-1]["strategy"] == "cot"
        assert [r["strategy"] for r in result["all_responses"]] == ["cot", "react", "tot"]
        assert [r["error"] for r in result["all_responses"]] == [False, False, True]
        assert "model not found" in result["all_responses"][2]["response"]


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
