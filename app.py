#!/usr/bin/env python3
"""
Intelligent Customer Experience Infrastructure

CDK application that deploys a complete intelligent customer experience system
with DynamoDB, OpenSearch, and Bedrock integration for vector search and AI capabilities.
"""

import os

import aws_cdk as cdk
from cdk_nag import AwsSolutionsChecks, NagSuppressions
from dotenv import load_dotenv

from intelligent_cx_infrastructure.core_stack import IntelligentCXCoreStack
from intelligent_cx_infrastructure.integration_stack import (
    IntelligentCXIntegrationStack,
)
from intelligent_cx_infrastructure.opensearch_stack import IntelligentCXOpenSearchStack

load_dotenv()


def get_deployment_config():
    """Get deployment configuration from environment variables."""
    config = {
        "region": os.getenv("AWS_REGION", "us-east-1"),
        "account": os.getenv("AWS_ACCOUNT_ID"),
    }

    if not config["account"]:
        print(
            "Warning: AWS_ACCOUNT_ID not set in .env file. CDK will use default account."
        )

    return config


def create_app():
    """Create and configure CDK application with three-tier architecture."""
    app = cdk.App()

    # Enable security and best practice checks
    cdk.Aspects.of(app).add(AwsSolutionsChecks())

    config = get_deployment_config()
    env = cdk.Environment(region=config["region"], account=config["account"])

    common_tags = {
        "Project": "IntelligentCX",
        "Environment": "Demo",
        "ManagedBy": "CDK",
    }

    # Core infrastructure: DynamoDB tables, S3 buckets, IAM roles
    core_stack = IntelligentCXCoreStack(
        app,
        "IntelligentCXCoreStack",
        env=env,
        description="Core infrastructure - DynamoDB, S3, IAM, Secrets",
        tags=common_tags,
    )

    # OpenSearch domain for vector search and analytics
    opensearch_stack = IntelligentCXOpenSearchStack(
        app,
        "IntelligentCXOpenSearchStack",
        pipeline_role_arn=core_stack.iam_construct.pipeline_role.role_arn,
        env=env,
        description="OpenSearch domain infrastructure",
        tags=common_tags,
    )
    opensearch_stack.add_dependency(core_stack)

    # Zero-ETL integration pipeline for real-time data sync
    integration_stack = IntelligentCXIntegrationStack(
        app,
        "IntelligentCXIntegrationStack",
        product_catalog_table_arn=core_stack.product_catalog_table.table_arn,
        conversations_table_arn=core_stack.conversations_table.table_arn,
        user_profiles_table_arn=core_stack.user_profiles_table.table_arn,
        export_bucket_name=core_stack.export_bucket.bucket_name,
        pipeline_role=core_stack.iam_construct.pipeline_role,
        opensearch_domain_endpoint=opensearch_stack.opensearch_domain.domain_endpoint,
        opensearch_domain_arn=opensearch_stack.opensearch_domain.domain_arn,
        env=env,
        description="Integration infrastructure - Zero-ETL Pipeline",
        tags=common_tags,
    )
    integration_stack.add_dependency(core_stack)
    integration_stack.add_dependency(opensearch_stack)

    return app, (core_stack, opensearch_stack, integration_stack)


def main():
    """Main entry point for CDK application."""
    app, stacks = create_app()

    # Security check suppressions for demo environment
    # Note: Remove these for production deployments
    demo_suppressions = [
        {
            "id": "AwsSolutions-IAM4",
            "reason": "Demo uses managed policies for simplicity",
        },
        {
            "id": "AwsSolutions-IAM5",
            "reason": "Demo uses wildcard permissions for simplicity",
        },
        {
            "id": "AwsSolutions-DDB3",
            "reason": "Demo table doesn't need point-in-time recovery",
        },
        {
            "id": "AwsSolutions-OS1",
            "reason": "Demo environment - VPC not required for testing",
        },
        {
            "id": "AwsSolutions-OS3",
            "reason": "Demo environment - IP-based access for development",
        },
        {"id": "AwsSolutions-OS4", "reason": "Demo environment - t3.small instances"},
        {
            "id": "AwsSolutions-OS5",
            "reason": "Demo environment - permissive access policy",
        },
        {"id": "AwsSolutions-OS7", "reason": "Demo environment - single AZ deployment"},
        {"id": "AwsSolutions-OS9", "reason": "Demo environment - minimal logging"},
        {
            "id": "AwsSolutions-S1",
            "reason": "Demo environment - S3 access logs not required",
        },
        {
            "id": "AwsSolutions-S10",
            "reason": "Demo environment - SSL not required for internal operations",
        },
        {
            "id": "AwsSolutions-SMG4",
            "reason": "Demo environment - automatic rotation not required",
        },
    ]

    for stack in stacks:
        NagSuppressions.add_stack_suppressions(stack, demo_suppressions)

    app.synth()


if __name__ == "__main__":
    main()
