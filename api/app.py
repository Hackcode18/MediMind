import hmac, json, os, uuid
from datetime import datetime, timedelta, timezone
import boto3

table = boto3.resource("dynamodb").Table(os.environ["TABLE"])
scheduler = boto3.client("scheduler")


def reply(code, body):
    return {"statusCode": code, "headers": {"content-type": "application/json"},
            "body": json.dumps(body)}


def handler(event, context):
    token = event.get("headers", {}).get("x-demo-token", "")
    if not hmac.compare_digest(token.encode(), os.environ["TOKEN"].encode()):
        return reply(401, {"error": "Wrong token"})

    if event["requestContext"]["http"]["method"] == "GET":
        return reply(200, table.scan(Limit=50)["Items"])

    try:
        data = json.loads(event.get("body") or "")
        name = str(data["name"]).strip()[:50]
        medicine = str(data["medicine"]).strip()[:50]
        minutes = int(data["minutes"])
        if not name or not medicine or not 2 <= minutes <= 1440:
            raise ValueError
    except (ValueError, KeyError, TypeError):
        return reply(400, {"error": "Need name, medicine and minutes (2-1440)"})

    rid = str(uuid.uuid4())
    due = datetime.now(timezone.utc) + timedelta(minutes=minutes)
    item = {"id": rid, "name": name, "medicine": medicine,
            "due": due.isoformat(timespec="seconds"), "status": "SCHEDULED"}
    table.put_item(Item=item)
    scheduler.create_schedule(
        Name=f"medimind-{rid}",
        ScheduleExpression=f"at({due:%Y-%m-%dT%H:%M:%S})",
        FlexibleTimeWindow={"Mode": "OFF"},
        ActionAfterCompletion="DELETE",
        Target={"Arn": os.environ["SENDER_ARN"],
                "RoleArn": os.environ["ROLE_ARN"],
                "Input": json.dumps({"id": rid})},
    )
    return reply(201, item)
