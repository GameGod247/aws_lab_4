import json
import boto3
import os

dynamodb = boto3.resource('dynamodb')
sns = boto3.client('sns')

TABLE_NAME = os.environ.get("TABLE_NAME")
TOPIC_ARN = os.environ.get("SNS_TOPIC_ARN")
table = dynamodb.Table(TABLE_NAME)


def handler(event, context):
    try:
        http_method = event.get("requestContext", {}).get("http", {}).get("method") or event.get("httpMethod")
        path = event.get("rawPath") or event.get("path", "")

        if http_method == "PUT" and "/status" in path:
            parts = path.strip("/").split("/")
            order_id = parts[1] if len(parts) >= 2 else "unknown"

            body = json.loads(event.get("body", "{}"))
            new_status = body.get("status", "updated")

            table.put_item(Item={
                "id": order_id,
                "status": new_status
            })

            sns.publish(
                TopicArn=TOPIC_ARN,
                Message=f"Статус замовлення {order_id} було змінено на: {new_status}",
                Subject=f"Оновлення статусу замовлення #{order_id}"
            )

            return {
                "statusCode": 200,
                "headers": {"Content-Type": "application/json"},
                "body": json.dumps({"notified": True, "order_id": order_id, "status": new_status})
            }
        else:
            return {
                "statusCode": 400,
                "body": json.dumps({"message": "Use PUT /orders/{id}/status"})
            }

    except Exception as e:
        print(f"Error: {str(e)}")
        return {
            "statusCode": 500,
            "body": json.dumps({"message": "Internal Server Error"})
        }