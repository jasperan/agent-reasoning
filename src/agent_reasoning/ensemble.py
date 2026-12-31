"""
ReasoningEnsemble: Run multiple reasoning strategies in parallel with majority voting.

Usage:
    from agent_reasoning.ensemble import ReasoningEnsemble

    ensemble = ReasoningEnsemble(model_name=DEFAULT_MODEL)
    result = await ensemble.run(
        query="What is 2+2?",
        strategies=["cot", "tot", "consistency"]
    )
    print(result["winner"]["response"])
"""

import time
from typing import Any, Callable, Dict, List, Optional

from agent_reasoning.agents import AGENT_MAP
from agent_reasoning.config import DEFAULT_MODEL


class ReasoningEnsemble:
    """
    Orchestrates multiple reasoning strategies in parallel and aggregates
    results via majority voting using semantic similarity clustering.
    """

    def __init__(
        self,
        model_name: str = DEFAULT_MODEL,
        similarity_threshold: float = 0.85,
        embedding_model: str = "all-MiniLM-L6-v2",
        host: Optional[str] = None,
    ):
        """
        Initialize the ensemble.

        Args:
            model_name: Base LLM model to use for all strategies
            similarity_threshold: Cosine similarity threshold for clustering (0.0-1.0)
            embedding_model: Sentence transformer model for response embeddings
            host: Ollama URL; defaults to the configured host
        """
        self.model_name = model_name
        self.similarity_threshold = similarity_threshold
        self.embedding_model_name = embedding_model
        self.host = host
        self._embedding_model = None
        self._executor = None

    def _get_executor(self):
        """Create the thread pool on first strategy run (keeps import cheap)."""
        if self._executor is None:
            from concurrent.futures import ThreadPoolExecutor

            self._executor = ThreadPoolExecutor(max_workers=10)
        return self._executor

    @property
    def embedding_model(self):
        """Lazy load embedding model."""
        if self._embedding_model is None:
            try:
                from sentence_transformers import SentenceTransformer

                self._embedding_model = SentenceTransformer(self.embedding_model_name)
            except ImportError:
                raise ImportError(
                    "sentence-transformers required for ensemble voting. "
                    "Install with: pip install sentence-transformers"
                )
        return self._embedding_model

    @property
    def available_strategies(self) -> List[str]:
        """Return list of available strategy names."""
        return list(set(AGENT_MAP.keys()))

    async def run(
        self,
        query: str,
        strategies: List[str],
        config: Optional[Dict[str, Any]] = None,
        on_response: Optional[Callable[[Dict[str, Any]], None]] = None,
    ) -> Dict[str, Any]:
        """
        Run ensemble of reasoning strategies.

        Args:
            query: The question/prompt to process
            strategies: List of strategy names to run (e.g., ["cot", "tot"])
            config: Optional per-strategy configuration
                   e.g., {"tot": {"depth": 3}, "consistency": {"samples": 5}}
            on_response: Called with each entry of ``all_responses`` as soon as that
                   strategy finishes, while the others are still running

        Returns:
            Dict with keys:
                - winner: {strategy, response, vote_count}
                - all_responses: [{strategy, response, duration_ms}, ...]
                - total_duration_ms: float
                - voting_details: {clusters, threshold}
        """
        config = config or {}
        start_time = time.time()

        # Validate strategies
        valid_strategies = []
        for s in strategies:
            if s in AGENT_MAP:
                valid_strategies.append(s)
            else:
                print(f"Warning: Unknown strategy '{s}', skipping")

        if not valid_strategies:
            return {
                "winner": {
                    "strategy": None,
                    "response": "No valid strategies provided",
                    "vote_count": 0,
                },
                "all_responses": [],
                "total_duration_ms": 0,
                "voting_details": None,
            }

        # Single strategy - return directly without voting
        if len(valid_strategies) == 1:
            strategy = valid_strategies[0]
            strategy_config = config.get(strategy, {})
            response, duration = await self._run_single_strategy(query, strategy, strategy_config)
            entry = {"strategy": strategy, "response": response, "duration_ms": duration}
            if on_response:
                on_response(entry)

            return {
                "winner": {"strategy": strategy, "response": response, "vote_count": 1},
                "all_responses": [entry],
                "total_duration_ms": (time.time() - start_time) * 1000,
                "voting_details": None,  # No voting for single strategy
            }

        # Multiple strategies - run in parallel
        responses = await self._run_parallel(query, valid_strategies, config, on_response)

        # Perform majority voting
        winner, voting_details = self._majority_vote(responses)

        total_duration = (time.time() - start_time) * 1000

        return {
            "winner": winner,
            "all_responses": responses,
            "total_duration_ms": total_duration,
            "voting_details": voting_details,
        }

    async def _run_single_strategy(
        self, query: str, strategy: str, config: Dict[str, Any]
    ) -> tuple:
        """Run a single strategy and return (response, duration_ms)."""
        start = time.time()

        # Get agent class and instantiate with config
        agent_class = AGENT_MAP[strategy]

        agent = agent_class(model=self.model_name, **{**config, "base_url": self.host})

        # Run in thread pool to not block event loop
        import asyncio

        loop = asyncio.get_event_loop()
        result = await loop.run_in_executor(self._get_executor(), agent.solve, query)

        duration = (time.time() - start) * 1000
        return result.answer, duration

    async def _run_parallel(
        self,
        query: str,
        strategies: List[str],
        config: Dict[str, Any],
        on_response: Optional[Callable[[Dict[str, Any]], None]] = None,
    ) -> List[Dict[str, Any]]:
        """Run multiple strategies in parallel; one failing does not stop the others."""
        import asyncio

        async def run_one(strategy):
            try:
                response, duration = await self._run_single_strategy(
                    query, strategy, config.get(strategy, {})
                )
                error = False
            except Exception as e:
                response, duration, error = f"Error: {e}", 0, True
            entry = {
                "strategy": strategy,
                "response": response,
                "duration_ms": duration,
                "error": error,
            }
            if on_response:
                on_response(entry)
            return entry

        return list(await asyncio.gather(*(run_one(s) for s in strategies)))

    def _majority_vote(self, responses: List[Dict[str, Any]]) -> tuple:
        """
        Cluster responses by semantic similarity and return the most common answer.

        Returns:
            (winner_dict, voting_details_dict)
        """
        # Filter out error responses
        valid_responses = [r for r in responses if not r.get("error", False)]

        if not valid_responses:
            return {"strategy": None, "response": "All strategies failed", "vote_count": 0}, {
                "clusters": [],
                "threshold": self.similarity_threshold,
            }

        if len(valid_responses) == 1:
            r = valid_responses[0]
            return {"strategy": r["strategy"], "response": r["response"], "vote_count": 1}, {
                "clusters": [[0]],
                "threshold": self.similarity_threshold,
            }

        # Get embeddings for all responses
        texts = [r["response"] for r in valid_responses]
        embeddings = self.embedding_model.encode(texts, convert_to_numpy=True)

        # Cluster by cosine similarity
        clusters = self._cluster_by_similarity(embeddings)

        # Find largest cluster
        largest_cluster = max(clusters, key=len)
        winner_idx = largest_cluster[0]

        # Handle ties - prefer CoT as fallback
        if len([c for c in clusters if len(c) == len(largest_cluster)]) > 1:
            # Multiple clusters of same size - prefer CoT
            for cluster in clusters:
                if len(cluster) == len(largest_cluster):
                    for idx in cluster:
                        if valid_responses[idx]["strategy"] in ["cot", "chain_of_thought"]:
                            winner_idx = idx
                            largest_cluster = cluster
                            break

        winner = valid_responses[winner_idx]

        return {
            "strategy": winner["strategy"],
            "response": winner["response"],
            "vote_count": len(largest_cluster),
        }, {
            "clusters": clusters,
            "threshold": self.similarity_threshold,
            "total_responses": len(valid_responses),
        }

    def _cluster_by_similarity(self, embeddings) -> List[List[int]]:
        """
        Cluster embeddings by cosine similarity.

        Returns list of clusters, where each cluster is a list of indices.
        """
        n = len(embeddings)

        import numpy as np

        # Normalize for cosine similarity
        norms = np.linalg.norm(embeddings, axis=1, keepdims=True)
        normalized = embeddings / (norms + 1e-10)

        # Compute similarity matrix
        similarity_matrix = np.dot(normalized, normalized.T)

        # Greedy clustering
        assigned = [False] * n
        clusters = []

        for i in range(n):
            if assigned[i]:
                continue

            # Start new cluster with this response
            cluster = [i]
            assigned[i] = True

            # Find all similar responses
            for j in range(i + 1, n):
                if not assigned[j] and similarity_matrix[i, j] >= self.similarity_threshold:
                    cluster.append(j)
                    assigned[j] = True

            clusters.append(cluster)

        return clusters

    def run_sync(
        self, query: str, strategies: List[str], config: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """Synchronous wrapper for run()."""
        import asyncio

        return asyncio.run(self.run(query, strategies, config))
