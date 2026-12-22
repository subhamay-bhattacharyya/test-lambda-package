"""DynamoDB helpers for the cloud-dictionary Lambda."""

from typing import Any, Optional

from boto3.dynamodb.types import TypeDeserializer

PARTITION_KEY = "term"

_deserializer = TypeDeserializer()


def get_item(client: Any, table_name: str, term: str) -> Optional[dict[str, Any]]:
    """
    Fetch a single item by its partition key, `term`.

    Args:
        client:     A boto3 low-level DynamoDB client (boto3.client("dynamodb")),
                    created by the caller and reused across invocations.
        table_name: Name of the DynamoDB table.
        term:       Value of the partition key (string type).

    Returns:
        The item as a plain Python dict (attribute values deserialized), or None
        if no item has this term.

    Raises:
        ValueError: If table_name or term is empty.
        botocore.exceptions.ClientError: If DynamoDB rejects the request.
    """
    if not table_name:
        raise ValueError("table_name is required")
    if not term:
        raise ValueError("term is required")

    response = client.get_item(
        TableName=table_name,
        Key={PARTITION_KEY: {"S": term}},
    )
    item = response.get("Item")
    if item is None:
        return None
    return {name: _deserializer.deserialize(value) for name, value in item.items()}
