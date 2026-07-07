import json
import os
from typing import cast

from dotenv import load_dotenv
from groq import Groq
from groq.types.chat import ChatCompletionMessageParam, ChatCompletionToolParam

load_dotenv()

MODEL = "llama-3.3-70b-versatile"


def call_llm(
    prompt: str,
    json_mode: bool = False,
    tools: list[dict] | None = None,
    tool_impls: dict | None = None,
) -> str:
    client = Groq(api_key=os.environ["GROQ_API_KEY"])
    messages: list[dict] = [{"role": "user", "content": prompt}]
    response = client.chat.completions.create(
        model=MODEL,
        messages=cast(list[ChatCompletionMessageParam], messages),
        response_format={"type": "json_object"} if json_mode else None,
        tools=cast(list[ChatCompletionToolParam], tools) if tools else None,
    )
    message = response.choices[0].message

    if message.tool_calls and tool_impls:
        messages.append(message.model_dump())
        for call in message.tool_calls:
            args = json.loads(call.function.arguments)
            print(f"[tool call] {call.function.name}({args})")
            result = tool_impls[call.function.name](**args)
            messages.append(
                {"role": "tool", "tool_call_id": call.id, "content": str(result)}
            )
        response = client.chat.completions.create(
            model=MODEL, messages=cast(list[ChatCompletionMessageParam], messages)
        )
        message = response.choices[0].message

    return message.content or ""
