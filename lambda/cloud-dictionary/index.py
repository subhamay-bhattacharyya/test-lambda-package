"""
AWS Lambda handler.

Entry point: lambda.handler
Runtime:     Python 3.x (standard library only, no third-party dependencies)
"""

import json
import boto3
from structured_logging import get_env_var_or_raise, inject_lambda_context, logger
from util import get_item


def _get_table_name() -> str:
    """Read DYNAMODB_TABLE_NAME from the JSON stored in the CUSTOM environment variable."""
    custom = json.loads(get_env_var_or_raise("CUSTOM"))
    table_name = custom.get("DYNAMODB_TABLE_NAME")
    if not table_name:
        raise ValueError("DYNAMODB_TABLE_NAME is missing from CUSTOM")
    return table_name


# Read at module load so a misconfigured environment fails on cold start.
DYNAMODB_TABLE_NAME = _get_table_name()

# Initialized at module load so the client is reused across warm invocations.
dynamodb_client = boto3.client("dynamodb")


def _response(status_code: int, body: dict) -> dict:
    """Build an API Gateway-compatible proxy response."""
    return {
        "statusCode": status_code,
        "headers": {
            "Content-Type": "application/json",
            "Access-Control-Allow-Origin": "*",
            "Access-Control-Allow-Methods": "OPTIONS,GET",
            "Access-Control-Allow-Headers": "Content-Type",
        },
        "body": json.dumps(body),
    }


@inject_lambda_context
def handler(event, context):
    """
    Lambda entry point.

    Args:
        event:   Invocation payload (dict for JSON events, or service-specific shape).
        context: Runtime context object (request id, remaining time, etc.).

    Returns:
        A dict. Shape depends on the trigger; this returns a generic result.
    """
    logger.info("Received event", extra={"event": event})

    try:

        term = event.get("queryStringParameters", {}).get("term", "")

        if not term:
            raise ValueError("term is required in the event payload")

        item = get_item(dynamodb_client, DYNAMODB_TABLE_NAME, term)
        if item is None:
            return _response(404, {"error": f"No definition found for term: {term}"})

        logger.info("Fetched definition", extra={"term": term, "definition": item})
        return _response(
            200, {"term": item.get("term"), "definition": item.get("definition")}
        )

    except ValueError as exc:
        # Expected, client-side problem (bad input).
        logger.warning("Validation error: %s", exc)
        return _response(400, {"error": str(exc)})

    except Exception:  # pylint: disable=broad-exception-caught
        # Unexpected failure: log the full traceback and return a generic 500.
        logger.exception("Unhandled error")
        return _response(500, {"error": "Internal server error"})
