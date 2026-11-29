import os
import boto3

table = boto3.resource("dynamodb").Table(os.environ["TABLE"])
sns = boto3.client("sns")


def handler(event, context):
    key = {"id": event["id"]}
    item = table.get_item(Key=key)["Item"]
    sns.publish(TopicArn=os.environ["TOPIC"], Subject="MediMind demo reminder",
                Message=f"{item['name']}: time for {item['medicine']} (demo data)")
    table.update_item(Key=key, UpdateExpression="SET #s = :s",
                      ExpressionAttributeNames={"#s": "status"},
                      ExpressionAttributeValues={":s": "SENT"})
