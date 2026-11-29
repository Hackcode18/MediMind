import os
import boto3

table = boto3.resource("dynamodb").Table(os.environ["TABLE"])
sns = boto3.client("sns")


def handler(event, context):
    key = {"id": event["id"]}
    item = table.get_item(Key=key)["Item"]

    # Idempotency guard — REL04-BP04
    # If this Lambda is retried after a partial failure (email sent but
    # DynamoDB update crashed), skip the publish so the user never gets
    # a duplicate reminder.
    if item.get("status") == "SENT":
        print(f"Reminder {event['id']} already sent — skipping duplicate.")
        return {"skipped": "already_sent"}

    sns.publish(
        TopicArn=os.environ["TOPIC"],
        Subject="MediMind reminder",
        Message=f"{item['name']}: time for {item['medicine']}",
    )

    table.update_item(
        Key=key,
        UpdateExpression="SET #s = :s",
        ExpressionAttributeNames={"#s": "status"},
        ExpressionAttributeValues={":s": "SENT"},
    )

    print(f"Reminder {event['id']} sent successfully.")
    return {"sent": event["id"]}
