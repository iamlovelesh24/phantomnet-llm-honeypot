"""Local Ollama-backed model integration for PhantomNet.

The Ollama client is imported only when generation is requested. This keeps
filesystem, validation, and other offline tests importable on machines that
have not installed or started Ollama.
"""

import os

from llm.context import build_context
from llm.guardrails import validate_input, validate_output, safety_message


MODEL_NAME = os.getenv("OLLAMA_MODEL", "qwen2.5:7b")


def generate(
    prompt: str,
    system: str | None = None,
    context: dict | None = None,
) -> str:
    """
    Generate a response from the local PhantomNet LLM.

    Uses Ollama with a locally hosted Qwen2.5 7B model, applies PhantomNet
    safety guardrails, and optionally includes structured context.
    """
    if not validate_input(prompt):
        return safety_message()

    try:
        from ollama import chat
    except ImportError as exc:
        raise RuntimeError(
            "Ollama support is not installed. Install project dependencies "
            "with 'python -m pip install -r requirements.txt', then install "
            "and start Ollama and pull the configured model."
        ) from exc

    messages = []

    if system:
        messages.append({"role": "system", "content": system})

    if context:
        messages.append({
            "role": "system",
            "content": build_context(context),
        })

    messages.append({"role": "user", "content": prompt})

    response = chat(
        model=MODEL_NAME,
        messages=messages,
        options={
            "temperature": 0,
            "seed": 42,
        },
    )

    content = response["message"]["content"]

    if not validate_output(content):
        return safety_message()

    return content