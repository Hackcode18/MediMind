import os
import boto3

table = boto3.resource("dynamodb").Table(os.environ["TABLE"])
sns = boto3.client("sns")


def handler(event, context):
    key = {"id": event["id"]}
    item = table.get_item(Key=key)["Item"]

    # Skip reminders already marked SENT. A duplicate is still possible
    # if the email sends but the status update below fails.
    if item.get("status") == "SENT":
        print(f"Reminder {event['id']} already sent, skipping.")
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
