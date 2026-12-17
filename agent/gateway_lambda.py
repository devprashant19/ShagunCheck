"""AgentCore Gateway Lambda target for investigator tools."""
import tools


def handler(event, ctx):
    custom = getattr(getattr(ctx, "client_context", None), "custom", None) or {}
    raw_name = custom.get("bedrockAgentCoreToolName") or (event or {}).get("tool", "")
    tool_name = raw_name.split("___")[-1]
    args = {k: v for k, v in (event or {}).items() if k != "tool"}
    if tool_name == "linked_samples":
        return {"samples": tools.linked_samples(kind=args["kind"], value=args["value"])}
    if tool_name == "save_draft_report":
        rid = tools.save_draft_report(kind=args["kind"], value=args["value"], summary=args["summary"])
        return {"draftId": rid}
    raise ValueError(f"unsupported tool: {raw_name}")
