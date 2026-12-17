"""Investigator tools. Read facts and write a DRAFT. There is deliberately no send tool."""
import os, time, uuid, boto3
def table():
    return boto3.resource("dynamodb").Table(os.environ["TABLE"])

def linked_samples(kind: str, value: str) -> list[str]:
    """Samples that share one indicator (kind is 'cert' or 'host')."""
    if kind not in ("cert", "host"):
        raise ValueError("kind must be cert or host")
    out = table().query(KeyConditionExpression="pk = :p", ExpressionAttributeValues={":p": f"IND#{kind}#{value}"}, Limit=50)
    return [i["sk"] for i in out["Items"]]

def save_draft_report(kind: str, value: str, summary: str) -> str:
    """Store a takedown report draft for human review. Evidence comes from the database, not the model."""
    samples = linked_samples(kind, value)
    if not samples:
        raise ValueError("no evidence for this indicator")
    rid = uuid.uuid4().hex
    table().put_item(Item={"pk": f"DRAFT#{rid}", "sk": "REPORT", "kind": kind, "value": value, "samples": samples,
                           "summary": summary[:4000], "approved": False, "created": int(time.time())})
    return rid
