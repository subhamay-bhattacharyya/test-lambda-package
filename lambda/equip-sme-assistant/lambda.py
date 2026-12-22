"""
AWS Lambda boilerplate handler.

Entry point: lambda.handler
Runtime:     Python 3.x (standard library only, no third-party dependencies)
"""

import json

# 1 Import boto3 and create client connection with bedrock
import boto3

from structured_logging import inject_lambda_context, logger

bedrock_client = boto3.client("bedrock-runtime")


def _response(status_code: int, body: dict) -> dict:
    """Build an API Gateway-compatible proxy response."""
    return {
        "statusCode": status_code,
        "headers": {"Content-Type": "application/json"},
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

    try:
        # ---- Your business logic goes here ----
        user_input = event["prompt"]
        logger.info("User Prompt", extra={"event": event, "user_input": user_input})

        # Define one or more messages using the "user" and "assistant" roles.
        message_prompt = [{"role": "user", "content": [{"text": user_input}]}]

        # Define system prompt(s).
        system_prompt = [
            {
                "text": "Act as a wind turbine manufacturing assistant. Summarize the logs in 5 lines"
            }
        ]

        inference_params = {
            "maxTokens": 2500,
            "topP": 0.9,
            "topK": 20,
            "temperature": 0.7,
        }

        request_body = {
            "schemaVersion": "messages-v1",
            "messages": message_prompt,
            "system": system_prompt,
            "inferenceConfig": inference_params,
        }

        response = bedrock_client.invoke_model(
            body=json.dumps(request_body),
            contentType="application/json",
            accept="application/json",
            modelId="amazon.nova-pro-v1:0",
            trace="ENABLED",
            # guardrailIdentifier='string',
            # guardrailVersion='string',
            performanceConfigLatency="standard",
            # serviceTier='priority'|'default'|'flex'|'reserved',
            # requestMetadata='string'
        )

        # 4 Read the Streaming Body to Bytes (.read method) and then Bytes to Dictionary using json.loads
        # 5 Extract the text from the dictionary
        # 6. Update the return statement to return the final response

        result = {
            "message": "Bedrock Response",
            "response": json.loads(response["body"].read()),
        }
        # ---------------------------------------

        return _response(200, result)

    except ValueError as exc:
        # Expected, client-side problem (bad input).
        logger.warning("Validation error: %s", exc)
        return _response(400, {"error": str(exc)})

    except Exception:
        # Unexpected failure: log the full traceback and return a generic 500.
        logger.exception("Unhandled error")
        return _response(500, {"error": "Internal server error"})
