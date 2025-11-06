#!/usr/bin/env python3
"""
Simple script to get CDK stack outputs
"""
import json
import os

import boto3
from dotenv import load_dotenv

load_dotenv()


def get_outputs():
    """Get stack outputs from CloudFormation"""
    region = os.getenv("AWS_REGION", "us-east-1")
    stack_name = os.getenv("STACK_NAME", "IntelligentCXStack")

    try:
        cf = boto3.client("cloudformation", region_name=region)
        response = cf.describe_stacks(StackName=stack_name)

        outputs = {}
        if "Outputs" in response["Stacks"][0]:
            for output in response["Stacks"][0]["Outputs"]:
                outputs[output["OutputKey"]] = output["OutputValue"]

        return outputs
    except Exception as e:
        print(f"❌ Error getting outputs: {e}")
        return None


def display_outputs(category=None):
    """Display outputs organized by category"""
    outputs = get_outputs()
    if not outputs:
        return

    categories = {
        "Tables": [
            "ProductCatalogTableName",
            "ConversationsTableName",
            "UserProfilesTableName",
        ],
        "OpenSearch": [
            "OpenSearchDomainEndpoint",
            "OpenSearchDashboardsURL",
            "OpenSearchIndexName",
        ],
        "Pipeline": ["IngestionPipelineArn", "ExportBucketName"],
        "Monitoring": ["CloudWatchDashboardURL"],
    }

    print(f"📋 Stack Outputs")
    print("=" * 50)

    for cat_name, keys in categories.items():
        if category and category.lower() not in cat_name.lower():
            continue

        cat_outputs = {k: v for k, v in outputs.items() if k in keys}
        if cat_outputs:
            print(f"\n🔹 {cat_name}")
            for key, value in cat_outputs.items():
                print(f"  {key}: {value}")


def export_demo_config():
    """Export configuration for demo applications"""
    outputs = get_outputs()
    if not outputs:
        return

    config = {
        "region": os.getenv("AWS_REGION", "us-east-1"),
        "tables": {
            "products": outputs.get("ProductCatalogTableName"),
            "conversations": outputs.get("ConversationsTableName"),
            "profiles": outputs.get("UserProfilesTableName"),
        },
        "opensearch": {
            "endpoint": outputs.get("OpenSearchDomainEndpoint"),
            "index": outputs.get("OpenSearchIndexName", "genai-products"),
        },
        "monitoring": {"dashboard": outputs.get("CloudWatchDashboardURL")},
    }

    with open("demo-config.json", "w") as f:
        json.dump(config, f, indent=2)

    print("✅ Demo config saved to demo-config.json")
    print(json.dumps(config, indent=2))


def main():
    import argparse

    parser = argparse.ArgumentParser(description="Get stack outputs")
    parser.add_argument("--category", "-c", help="Filter by category")
    parser.add_argument(
        "--demo-config", "-d", action="store_true", help="Export demo configuration"
    )
    parser.add_argument(
        "--json", "-j", action="store_true", help="Export all outputs as JSON"
    )

    args = parser.parse_args()

    if args.demo_config:
        export_demo_config()
    elif args.json:
        outputs = get_outputs()
        if outputs:
            with open("stack-outputs.json", "w") as f:
                json.dump(outputs, f, indent=2)
            print("✅ All outputs saved to stack-outputs.json")
    else:
        display_outputs(args.category)


if __name__ == "__main__":
    main()
