import json

import httpx

from app.agent.harness import DashboardAgent
from app.llm.nvidia_client import NvidiaLLM


def test_tool_round_trip(layer, store):
    sent = []

    def handler(request):
        sent.append(json.loads(request.content))
        if len(sent) == 1:
            call = {"id": "c1", "function": {"name": "list_metrics", "arguments": "{}"}}
            message = {"content": None, "tool_calls": [call]}
        else:
            message = {"content": "<think>hmm</think>Done."}
        return httpx.Response(200, json={"choices": [{"message": message}]})

    llm = NvidiaLLM(
        model="m",
        api_key="k",
        base_url="https://example.test/v1",
        client=httpx.Client(transport=httpx.MockTransport(handler)),
    )
    reply = DashboardAgent(llm, layer, store).chat("riya", "what metrics are there?")
    assert reply.reply == "Done."
    assert reply.steps[0]["ok"]
    assert sent[1]["messages"][-1]["role"] == "tool"
    assert sent[1]["messages"][-1]["tool_call_id"] == "c1"
