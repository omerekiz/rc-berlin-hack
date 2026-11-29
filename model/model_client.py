import argparse
import json
import logging
import os
import sys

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
    parser = argparse.ArgumentParser(allow_abbrev=False)
    # --conversation-file reads a JSON conversation (list of role/content messages, the system
    # message first) from a file, or from standard input when "-" is given; defaults to the
    # bundled example conversation when omitted. Conversation content and credentials are
    # deliberately not accepted as command-line values, because process arguments are
    # visible to other local users, process monitors, CI logs and shell history.
    parser.add_argument("--conversation-file", type=str, default=None, required=False)
    parser.add_argument("--api-key-file", type=str, default=None, required=False,
                        help="File containing the API key. Alternatively set the DISTILLABS_API_KEY "
                             "or OPENAI_API_KEY environment variable.")
    parser.add_argument("--model", type=str, default="model", required=False)
    parser.add_argument("--base-url", type=str, default="http://127.0.0.1:8000/v1", required=False)
    # Legacy options are retained only to fail with a clear message instead of accepting secrets in argv.
    parser.add_argument("--api-key", dest="legacy_api_key", default=None, help=argparse.SUPPRESS)
    parser.add_argument("--conversation", dest="legacy_conversation", default=None, help=argparse.SUPPRESS)
    args = parser.parse_args()

    if args.legacy_api_key is not None:
        parser.error("--api-key is no longer supported because command-line values are exposed to other "
                     "processes; use --api-key-file or the DISTILLABS_API_KEY / OPENAI_API_KEY environment variable")
    if args.legacy_conversation is not None:
        parser.error("--conversation is no longer supported because command-line values are exposed to other "
                     "processes; use --conversation-file <path> (or '-' to read from standard input)")

    api_key = "EMPTY"
    if args.api_key_file:
        with open(args.api_key_file, "r", encoding="utf-8") as f:
            api_key = f.read().strip() or api_key
    else:
        api_key = os.environ.get("DISTILLABS_API_KEY") or os.environ.get("OPENAI_API_KEY") or api_key

    if args.conversation_file == "-":
        conversation = json.load(sys.stdin)
    elif args.conversation_file:
        with open(args.conversation_file, "r", encoding="utf-8") as f:
            conversation = json.load(f)
    else:
        conversation = DEFAULT_CONVERSATION
    for msg in conversation:
        if "tool_calls" in msg:
            msg["tool_calls"] = [to_openai_arguments(t, i) for i, t in enumerate(msg["tool_calls"])]

    client = DistilLabsLLM(model_name=args.model, base_url=args.base_url, api_key=api_key)

    answer = client.invoke(conversation)
    print(answer.model_dump_json(exclude_none=True))