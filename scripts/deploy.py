#!/usr/bin/env python3
"""
Simple deployment script for Intelligent CX Infrastructure
"""
import json
import os
import subprocess
import sys

import boto3
from dotenv import load_dotenv

load_dotenv()


def run_command(cmd, description):
    """Run command and return success status"""
    print(f"🔄 {description}...")
    result = subprocess.run(cmd, capture_output=True, text=True)

    if result.returncode == 0:
        print(f"✅ {description} completed")
        return True
    else:
        print(f"❌ {description} failed: {result.stderr}")
        return False


def validate_setup():
    """Quick validation of setup"""
    print("🔍 Validating setup...")

    # Check AWS credentials
    try:
        sts = boto3.client("sts")
        identity = sts.get_caller_identity()
        print(f"✅ AWS Account: {identity['Account']}")
    except Exception as e:
        print(f"❌ AWS credentials error: {e}")
        return False

    # Check CDK CLI
    if not run_command(["cdk", "--version"], "CDK CLI check"):
        return False

    # Check required files
    for file in [".env", "app.py", "cdk.json"]:
        if not os.path.exists(file):
            print(f"❌ Missing file: {file}")
            return False

    return True


def deploy_stack(auto_approve=False):
    """Deploy the CDK stack"""
    region = os.getenv("AWS_REGION", "us-east-1")
    stack_name = os.getenv("STACK_NAME", "IntelligentCXStack")

    print(f"🚀 Deploying {stack_name} to {region}")

    # Validate setup
    if not validate_setup():
        return False

    # Bootstrap if needed
    if not run_command(["cdk", "bootstrap"], "CDK bootstrap"):
        return False

    # Deploy all stacks
    cmd = ["cdk", "deploy", "--all", "--outputs-file", "cdk-outputs.json"]
    if auto_approve:
        cmd.append("--require-approval=never")

    if not run_command(cmd, "Stack deployment"):
        return False

    # Show key outputs
    if os.path.exists("cdk-outputs.json"):
        with open("cdk-outputs.json", "r") as f:
            outputs = json.load(f).get(stack_name, {})

        print("\n📋 Key Outputs:")
        key_outputs = [
            "ProductCatalogTableName",
            "OpenSearchDomainEndpoint",
            "CloudWatchDashboardURL",
        ]

        for key in key_outputs:
            if key in outputs:
                print(f"  {key}: {outputs[key]}")

    print("🎉 Deployment completed!")
    print("💡 Run 'python get_stack_outputs.py' to see all outputs")
    return True


def main():
    import argparse

    parser = argparse.ArgumentParser(description="Deploy Intelligent CX Infrastructure")
    parser.add_argument(
        "--auto-approve", action="store_true", help="Auto-approve deployment"
    )
    parser.add_argument(
        "--validate-only", action="store_true", help="Only validate setup"
    )

    args = parser.parse_args()

    if args.validate_only:
        success = validate_setup()
    else:
        success = deploy_stack(args.auto_approve)

    sys.exit(0 if success else 1)


if __name__ == "__main__":
    main()
