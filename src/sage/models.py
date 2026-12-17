"""The model aliases sage ships with. This is the only place model ids are written down.

Users add or override aliases under `[aliases]` in ~/.sage/config.toml, so a new model
release needs a config edit, not a new sage version. `sage --models` lists them.
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Alias:
    provider: str
    model: str
    note: str = ""


DEFAULT_ALIAS = "flash-lite"

BUILTIN_ALIASES: dict[str, Alias] = {
    "flash-lite": Alias("gemini", "gemini-3.5-flash-lite", "default; free tier"),
    "luna": Alias("openai", "gpt-6-luna", "cheapest OpenAI"),
    "sol": Alias("openai", "gpt-6.2-sol", "everyday OpenAI"),
    "astra": Alias("openai", "gpt-6.3-astra", "OpenAI flagship"),
    "haiku": Alias("anthropic", "claude-haiku-5-5", "cheapest Claude"),
    "sonnet": Alias("anthropic", "claude-sonnet-5-5"),
    "opus": Alias("anthropic", "claude-opus-5-5"),
    "fable": Alias("anthropic", "claude-fable-5-2"),
}
BUILTIN_ALIASES["gemini"] = BUILTIN_ALIASES[DEFAULT_ALIAS]

DEFAULT = BUILTIN_ALIASES[DEFAULT_ALIAS]
