import argparse
import json
import logging

from openai import OpenAI

logging.getLogger("httpx").setLevel(logging.WARNING)

DEFAULT_CONVERSATION = [{"role": "system", "content": "You read a founder's quarterly update to their investors and return exactly one line of JSON, with no other text. Keys, in this order: company, arr, mrr, gross_burn, net_burn_stated, cash, runway_stated, highlights, lowlights, asks. Rules: Copy numbers exactly as the founder states them, as plain numbers with no currency symbol (1.2M becomes 1200000, 640.000 becomes 640000). arr is annual recurring revenue. mrr is monthly recurring revenue or monthly revenue. gross_burn is total monthly spending. net_burn_stated is the monthly net burn only if the founder gives a number for it. cash is the cash in the bank now. runway_stated is the runway in months as a single number the founder states. Use null for anything the founder does not state, for a range or an open-ended value such as 11-12 or 40+, and for words such as unlimited or not applicable. Never calculate, estimate or guess a number, and never fix a founder's figures even if they contradict each other. highlights are good news, lowlights are bad news, and asks are things the founder wants help with, each as a short phrase taken from the update. Use [] when there are none."}, {"role": "user", "content": "Extract the fund report fields from this founder update.\n\nUpdate:\nPortfolio Company: CyberMesh AI (Fund II)\nUpdate Date: Q3 / November 2026\n\nHey investment team!\nQuick quarterly wrap-up. Momentum has been strong on product - we shipped our v2 agent pipeline ahead of schedule and customer NPS jumped to 74. On the numbers, ARR closed at $1,450,000 (up from $1,200,000 last quarter). Gross cash spending was roughly $110,000/mo, and monthly revenue is currently at $120,000, so we operated near cash-flow break-even with net burn around $15,000/mo.\n\nHowever, enterprise sales cycles in DACH have lengthened - we lost a key renewal with a large insurer to an incumbent competitor. Also, our Lead ML Engineer left for a Big Tech offer.\n\nAsks from the fund:\n1. Urgent intro to enterprise CISOs in Munich or Berlin.\n2. Recommendations for a Senior Staff ML recruiter."}]

TOOLS = None

SAMPLING = {'temperature': 0.1}

EXTRA_SAMPLING = {'top_k': 50, 'repetition_penalty': 1.05}

RESPONSE_FORMAT = {'type': 'json_object'}


class DistilLabsLLM(object):
    def __init__(self, model_name: str, base_url: str, api_key: str = None):
        self.model_name = model_name
        self.client = OpenAI(base_url=base_url, api_key=api_key or "local-dev-key")

    def invoke(self, conversation_history: list[dict]):
        if not conversation_history or conversation_history[0].get("role") != "system":
            raise ValueError("The conversation must start with a system message")
        messages = conversation_history

        tool_kwargs = {"tools": TOOLS, "tool_choice": "auto"} if TOOLS else {}
        response_kwargs = {"response_format": RESPONSE_FORMAT} if RESPONSE_FORMAT else {}
        chat_response = self.client.chat.completions.create(
            model=self.model_name,
            messages=messages,
            **SAMPLING,
            **tool_kwargs,
            **response_kwargs,
            extra_body={"chat_template_kwargs": {"enable_thinking": False}, **EXTRA_SAMPLING},
        )
        return chat_response.choices[0].message


def to_openai_arguments(tool_call, i):
    if not isinstance(tool_call["function"]["arguments"], str):
        tool_call["function"]["arguments"] = json.dumps(tool_call["function"]["arguments"], ensure_ascii=False)
    if "id" not in tool_call:
        tool_call["id"] = str(i)
    return tool_call


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    # --conversation takes a JSON conversation (list of role/content messages, the system
    # message first); defaults to the bundled example conversation when omitted.
    parser.add_argument("--conversation", type=str, default=None, required=False)
    parser.add_argument("--api-key", type=str, default="EMPTY", required=False)
    parser.add_argument("--model", type=str, default="model", required=False)
    parser.add_argument("--base-url", type=str, default="http://127.0.0.1:8000/v1", required=False)
    args = parser.parse_args()

    conversation = json.loads(args.conversation) if args.conversation else DEFAULT_CONVERSATION
    for msg in conversation:
        if "tool_calls" in msg:
            msg["tool_calls"] = [to_openai_arguments(t, i) for i, t in enumerate(msg["tool_calls"])]

    client = DistilLabsLLM(model_name=args.model, base_url=args.base_url, api_key=args.api_key)

    answer = client.invoke(conversation)
    print(answer.model_dump_json(exclude_none=True))