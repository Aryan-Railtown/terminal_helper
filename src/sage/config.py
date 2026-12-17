"""Loads ~/.sage/config.toml and ~/.sage/.env, and builds the configured LLM."""

from __future__ import annotations

import os
import tomllib
from dataclasses import dataclass, field
from pathlib import Path

from sage.models import BUILTIN_ALIASES, DEFAULT, Alias

DEFAULT_PROVIDER = DEFAULT.provider
DEFAULT_MODEL = DEFAULT.model

# Provider -> env var holding its API key (None: no key required, e.g. a local server).
KEY_ENV = {
    "gemini": "GEMINI_API_KEY",
    "anthropic": "ANTHROPIC_API_KEY",
    "openai": "OPENAI_API_KEY",
    "openai_compatible": None,
}

# Model id prefix -> provider, for bare ids like "claude-opus-5-5".
_PREFIX_PROVIDER = (("claude-", "anthropic"), ("gemini-", "gemini"), ("gpt-", "openai"))


def resolve_model(
    spec: str, current_provider: str, aliases: dict[str, Alias] | None = None
) -> tuple[str, str]:
    """Turn an alias, `provider:model`, or bare model id into (provider, model)."""
    alias = (BUILTIN_ALIASES if aliases is None else aliases).get(spec.strip().lower())
    if alias:
        return alias.provider, alias.model
    provider, sep, model = spec.partition(":")
    if sep and provider in KEY_ENV:
        return provider, model
    for prefix, prov in _PREFIX_PROVIDER:
        if spec.startswith(prefix):
            return prov, spec
    return current_provider, spec


class ConfigError(Exception):
    """A user-fixable configuration problem; shown as a one-line message."""


@dataclass
class Config:
    home: Path
    provider: str = DEFAULT_PROVIDER
    model: str = DEFAULT_MODEL
    api_base: str | None = None
    api_key_env: str | None = None
    history_turns: int = 6
    history_ttl_minutes: int = 30
    aliases: dict[str, Alias] = field(default_factory=lambda: dict(BUILTIN_ALIASES))

    def resolve(self, spec: str) -> tuple[str, str]:
        return resolve_model(spec, self.provider, self.aliases)

    @property
    def history_path(self) -> Path:
        return self.home / "history.json"


def sage_home() -> Path:
    return Path(os.environ.get("SAGE_HOME") or Path.home() / ".sage")


def load_config(home: Path | None = None) -> Config:
    home = Path(home) if home else sage_home()
    data: dict = {}
    path = home / "config.toml"
    if path.exists():
        try:
            data = tomllib.loads(path.read_text(encoding="utf-8"))
        except tomllib.TOMLDecodeError as e:
            raise ConfigError(f"Could not parse {path}: {e}") from e
    known = {"provider", "model", "api_base", "api_key_env", "history_turns", "history_ttl_minutes"}
    cfg = Config(home=home, **{k: v for k, v in data.items() if k in known})
    cfg.aliases.update(_user_aliases(data.get("aliases", {}), path))
    # An explicit `provider =` wins over model-id prefix guessing (e.g. a gemini-* id behind
    # an openai_compatible proxy); aliases and provider:model still switch it.
    if "provider" not in data or cfg.model.lower() in cfg.aliases or ":" in cfg.model:
        cfg.provider, cfg.model = cfg.resolve(cfg.model)
    if cfg.provider not in KEY_ENV:
        raise ConfigError(
            f"Unknown provider {cfg.provider!r} in {path}. Choose one of: {', '.join(KEY_ENV)}."
        )
    if cfg.provider == "openai_compatible" and not cfg.api_base:
        raise ConfigError(f"provider 'openai_compatible' needs api_base set in {path}.")
    return cfg


def _user_aliases(table: object, path: Path) -> dict[str, Alias]:
    """Parse `[aliases]` entries like `fast = "openai:gpt-6-luna"` or `fast = "gpt-6-luna"`."""
    if not isinstance(table, dict):
        raise ConfigError(f'[aliases] in {path} must be a table of name = "provider:model" entries.')
    out = {}
    for name, spec in table.items():
        if not isinstance(spec, str) or not spec.strip():
            raise ConfigError(
                f'Alias {name!r} in {path} must be a model id string, e.g. "openai:gpt-6-luna".'
            )
        provider, model = resolve_model(spec.strip(), "", aliases={})
        if provider not in KEY_ENV:
            raise ConfigError(
                f"Alias {name!r} in {path}: can't tell the provider of {spec!r}. Write it as provider:model."
            )
        out[name.strip().lower()] = Alias(provider, model, "from config.toml")
    return out


def load_env(home: Path) -> None:
    """Load API keys from <home>/.env without overriding the real environment."""
    from dotenv import load_dotenv

    load_dotenv(home / ".env", override=False)


def api_key_var(cfg: Config) -> str | None:
    return cfg.api_key_env or KEY_ENV.get(cfg.provider)


def check_api_key(cfg: Config) -> None:
    var = api_key_var(cfg)
    if var and not os.environ.get(var):
        raise ConfigError(
            f"{var} is not set. Add `{var}=...` to {cfg.home / '.env'} or set it in your environment."
        )


def build_llm(cfg: Config):
    import railtracks as rt

    if cfg.provider == "gemini":
        return rt.llm.GeminiLLM(cfg.model)
    if cfg.provider == "anthropic":
        return rt.llm.AnthropicLLM(cfg.model)
    if cfg.provider == "openai":
        return rt.llm.OpenAILLM(cfg.model)
    api_key = os.environ.get(cfg.api_key_env) if cfg.api_key_env else None
    return rt.llm.OpenAICompatibleProvider(cfg.model, api_base=cfg.api_base, api_key=api_key or "none")
