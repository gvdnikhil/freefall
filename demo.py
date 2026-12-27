"""Two assistant messages in one reply, through the real adapters and the real line parser. Offline."""
import asyncio, json, sys
import httpx
from test_chatgpt_provider import FRAME, MSGS, note, run_memory
from test_openai_adapters import mock_http
from freefall.commands import Command, LineParser
from freefall.providers.openai_responses import OpenAIResponses

MESSAGES = ["Opening a new tab.", 'press cmd+t\ntype "hello"']

def show(name, text):
    p = LineParser(width=1280, height=800)
    ran = [r.raw for r in p.feed(text) + p.flush() if isinstance(r, Command)]
    print(f"{name}\n  text sent to the parser: {text!r}\n  commands that run:       {ran}")

async def turn(t):
    for i, m in enumerate(MESSAGES):
        await t.from_codex.put(note("item/agentMessage/delta", itemId=f"m{i}", delta=m))
    await t.from_codex.put(note("turn/completed", turn={"id": "U", "status": "completed"}))

async def consume(p):
    return "".join([c async for c in p.stream(MSGS, images=[FRAME])])

async def responses():
    events = [{"type": "response.output_text.delta", "item_id": f"m{i}", "output_index": i, "delta": m} for i, m in enumerate(MESSAGES)]
    events.append({"type": "response.completed", "response": {}})
    body = "".join(f"data: {json.dumps(e)}\n\n" for e in events)
    with mock_http(lambda _: httpx.Response(200, text=body, headers={"content-type": "text/event-stream"})):
        return "".join([d async for d in OpenAIResponses(api_key="test").stream(MSGS)])

print("The model sends two messages:", MESSAGES)
show("openai: (Responses)", asyncio.run(responses()))
show("chatgpt: (Codex chat text)", run_memory(turn, consume)[0])
