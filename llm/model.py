
from ollama import chat

from llm.guardrails import validate_input, validate_output, safety_message
from llm.context import build_context


MODEL_NAME = "qwen2.5:7b"


def generate(
    prompt: str,
    system: str | None = None,
    context: dict | None = None,
) -> str:

    # Validate user input before sending it to the LLM.
    if not validate_input(prompt):
        return safety_message()

    messages = []

    # Add the system prompt.
    if system:
        messages.append({
            "role": "system",
            "content": system,
        })

    # Add contextual information.
    if context:
        context_text = build_context(context)

        messages.append({
            "role": "system",
            "content": context_text,
        })

    # Add the user prompt.
    messages.append({
        "role": "user",
        "content": prompt,
    })

    # Generate a deterministic response using Ollama.
    response = chat(
        model=MODEL_NAME,
        messages=messages,
        options={
            "temperature": 0,
            "seed": 42,
        },
    )

    content = response["message"]["content"]

    # Validate generated output before returning it.
    if not validate_output(content):
        return safety_message()

    return content
