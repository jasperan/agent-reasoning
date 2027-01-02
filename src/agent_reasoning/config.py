"""Configuration management for Agent Reasoning."""

import functools
import os
import sys
from pathlib import Path

# Model used when the caller does not name one
DEFAULT_MODEL = "qwen3.5:4b"

# Ready-made choice that Ollama cannot run. Its own server speaks the OpenAI API.
MUSE_MODEL = "muse-glimmer"
MUSE_URL = "http://127.0.0.1:8020/v1"

# Default configuration
DEFAULT_CONFIG = {"ollama": {"host": "http://localhost:11434"}}


def _locate(root: Path) -> tuple[Path, Path]:
    """The file to save settings in, and the one to read while that does not exist.

    A clone keeps ``config.yaml`` in its root. An installed package has no such folder:
    ``root`` is then ``lib/python3.x``, where versions up to 1.2.0 saved the file.
    """
    local = root / "config.yaml"
    if (root / "pyproject.toml").exists():
        return local, local
    home = Path(os.environ.get("XDG_CONFIG_HOME") or Path.home() / ".config")
    # Not config.yaml, which holds the terminal UI's settings in this folder.
    return home / "agent-reasoning" / "ollama.yaml", local


CONFIG_FILE, _OLD_CONFIG_FILE = _locate(Path(__file__).resolve().parent.parent.parent)
CONFIG_DIR = CONFIG_FILE.parent


def get_config_dir() -> Path:
    """Get the configuration directory path."""
    return CONFIG_DIR


def get_config_file() -> Path:
    """Get the configuration file path."""
    return CONFIG_FILE


def ensure_config_dir() -> None:
    """Ensure the configuration directory exists."""
    CONFIG_FILE.parent.mkdir(parents=True, exist_ok=True)


@functools.cache
def _warn_unreadable(path: Path, reason: str) -> None:
    """Say once that the settings in ``path``, such as a saved address, are not in use."""
    print(f"Ignoring {path}, which cannot be read: {reason}", file=sys.stderr)


def load_config() -> dict:
    """
    Load configuration from the YAML file.

    Returns default config if file doesn't exist.
    Merges with defaults to ensure all keys are present.
    """
    import copy

    import yaml

    config = copy.deepcopy(DEFAULT_CONFIG)

    path = CONFIG_FILE if CONFIG_FILE.exists() else _OLD_CONFIG_FILE
    if path.exists():
        try:
            with open(path, "r") as f:
                user_config = yaml.safe_load(f) or {}

            # Deep merge user config with defaults
            for key, value in user_config.items():
                if isinstance(value, dict) and key in config:
                    config[key].update(value)
                else:
                    config[key] = value
        except (OSError, ValueError, AttributeError, yaml.YAMLError) as e:
            config = copy.deepcopy(DEFAULT_CONFIG)
            _warn_unreadable(path, " ".join(str(e).split()))

    return config


def save_config(config: dict) -> None:
    """Save configuration to the YAML file."""
    ensure_config_dir()

    import yaml

    with open(CONFIG_FILE, "w") as f:
        yaml.safe_dump(config, f, default_flow_style=False)


def get_ollama_host() -> str:
    """Get the Ollama host URL: ``AGENT_REASONING_OLLAMA_HOST`` if set, else from config."""
    if host := os.environ.get("AGENT_REASONING_OLLAMA_HOST"):
        return host
    config = load_config()
    return config.get("ollama", {}).get("host", DEFAULT_CONFIG["ollama"]["host"])


def get_muse_url() -> str:
    """Address of the Muse-Glimmer server: ``AGENT_REASONING_MUSE_URL``, else from config."""
    url = os.environ.get("AGENT_REASONING_MUSE_URL")
    if not url:
        muse = load_config().get("muse")
        url = muse.get("url") if isinstance(muse, dict) else None
    return (url or MUSE_URL).rstrip("/")


def set_ollama_host(host: str) -> None:
    """Set the Ollama host URL in config."""
    config = load_config()
    if "ollama" not in config:
        config["ollama"] = {}
    if config["ollama"].get("host") == host:
        return  # rewriting the file would drop its comments
    config["ollama"]["host"] = host
    save_config(config)
