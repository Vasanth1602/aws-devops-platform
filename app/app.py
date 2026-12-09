"""
AWS DevOps Platform
Flask API Application — Vasanth A
"""

import json
import os
import platform
from datetime import datetime

import boto3
from botocore.exceptions import BotoCoreError, ClientError
from flask import Flask, jsonify

app = Flask(__name__)

APP_VERSION = "1.0.0"
APP_NAME = "aws-devops-platform"
START_TIME = datetime.utcnow().isoformat()

# S3 client — initialised once at module level.
# boto3 uses the EC2 instance profile (IAM role) automatically in production.
# In non-production environments the client is created but never called.
s3_client = boto3.client("s3")


def _write_s3_snapshot(payload: dict) -> dict:
    """
    Write a JSON health snapshot to S3.

    Returns a dict describing the outcome:
      - {"uploaded": True, "key": "<s3-key>"}  on success
      - {"uploaded": False, "reason": "<message>"}  on any error

    This function is intentionally non-blocking — it must never raise.
    The /info endpoint returns 200 regardless of the S3 outcome.
    """
    bucket = os.environ.get("S3_BUCKET_NAME", "")
    if not bucket:
        return {"uploaded": False, "reason": "S3_BUCKET_NAME not set"}

    timestamp = datetime.utcnow().strftime("%Y-%m-%dT%H-%M-%S")
    key = f"health-snapshots/{timestamp}.json"

    try:
        s3_client.put_object(
            Bucket=bucket,
            Key=key,
            Body=json.dumps(payload, indent=2),
            ContentType="application/json",
        )
        return {"uploaded": True, "key": key, "bucket": bucket}
    except (BotoCoreError, ClientError) as exc:
        return {"uploaded": False, "reason": str(exc)}


@app.route("/")
def index():
    """Root endpoint — confirms app is running."""
    return jsonify({
        "app": APP_NAME,
        "status": "running",
        "message": "Welcome to AWS DevOps Platform — CI/CD demo v1"
    })


@app.route("/health")
def health():
    """Health check endpoint — used by CI/CD pipeline validation."""
    return jsonify({
        "status": "healthy",
        "timestamp": datetime.utcnow().isoformat()
    })


@app.route("/info")
def info():
    """
    Info endpoint — returns app and environment metadata.

    In production (ENVIRONMENT=production), also writes a JSON health
    snapshot to S3 using the EC2 IAM role. The S3 write is best-effort:
    a failure is reported in the response but never causes a 500 error.
    """
    environment = os.environ.get("ENVIRONMENT", "development")

    payload = {
        "app": APP_NAME,
        "version": APP_VERSION,
        "started_at": START_TIME,
        "python_version": platform.python_version(),
        "host": platform.node(),
        "environment": environment,
    }

    # S3 snapshot — only in production (EC2 has the IAM role attached)
    if environment == "production":
        s3_result = _write_s3_snapshot(payload)
    else:
        s3_result = {"uploaded": False, "reason": "non-production environment"}

    return jsonify({**payload, "s3_snapshot": s3_result})


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=False)
