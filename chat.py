"""Chat tab: OpenAI gpt-4o-mini with tools served via MCP."""

import json
import os

import streamlit as st
from openai import OpenAI

from mcp_bridge import MCPBridge, run_async, todos_server_spec

MODEL = "gpt-4o-mini"
SYSTEM_PROMPT = (
    "You are a helpful assistant for a todo app. You have tools to read the "
    "user's todos. Use them whenever the user asks about their tasks, "
    "progress, or wants a summary. Be concise."
)
MAX_TOOL_HOPS = 5


def _client() -> OpenAI:
    key = os.environ.get("OPENAI_API_KEY")
    if not key:
        raise RuntimeError("OPENAI_API_KEY is not set")
    return OpenAI(api_key=key)


async def _respond(user_id: int, history: list[dict]) -> str:
    async with MCPBridge([todos_server_spec(user_id)]) as bridge:
        client = _client()
        messages = [{"role": "system", "content": SYSTEM_PROMPT}] + history

        for _ in range(MAX_TOOL_HOPS):
            resp = client.chat.completions.create(
                model=MODEL,
                messages=messages,
                tools=bridge.openai_tools,
            )
            msg = resp.choices[0].message

            if not msg.tool_calls:
                return msg.content or ""

            messages.append(
                {
                    "role": "assistant",
                    "content": msg.content,
                    "tool_calls": [
                        {
                            "id": tc.id,
                            "type": "function",
                            "function": {
                                "name": tc.function.name,
                                "arguments": tc.function.arguments,
                            },
                        }
                        for tc in msg.tool_calls
                    ],
                }
            )

            for tc in msg.tool_calls:
                try:
                    args = json.loads(tc.function.arguments or "{}")
                except json.JSONDecodeError:
                    args = {}
                result = await bridge.call_tool(tc.function.name, args)
                messages.append(
                    {
                        "role": "tool",
                        "tool_call_id": tc.id,
                        "content": result,
                    }
                )

        return "(Tool loop limit reached. Try rephrasing.)"


def render_chat():
    user_id = st.session_state.user_id
    st.title("Chat")
    st.caption(f"Powered by {MODEL} + MCP")

    if "chat_history" not in st.session_state:
        st.session_state.chat_history = []

    for msg in st.session_state.chat_history:
        with st.chat_message(msg["role"]):
            st.markdown(msg["content"])

    prompt = st.chat_input("Ask about your todos...")
    if not prompt:
        return

    st.session_state.chat_history.append({"role": "user", "content": prompt})
    with st.chat_message("user"):
        st.markdown(prompt)

    with st.chat_message("assistant"):
        with st.spinner("Thinking..."):
            try:
                reply = run_async(_respond(user_id, st.session_state.chat_history))
            except Exception as e:
                reply = f"Error: {e}"
        st.markdown(reply)

    st.session_state.chat_history.append({"role": "assistant", "content": reply})
