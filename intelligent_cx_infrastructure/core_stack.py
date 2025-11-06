"""
Core Infrastructure Stack

Provides foundational AWS resources for the Intelligent CX system:
- DynamoDB tables for product catalog, conversations, and user profiles
- S3 bucket for data exports
- IAM roles and policies for service integration
"""

import os

from aws_cdk import (
    CfnOutput,
    RemovalPolicy,
    Stack,
)
from aws_cdk import aws_dynamodb as dynamodb
from aws_cdk import aws_s3 as s3
from constructs import Construct

from .constructs import IntelligentCXIAMConstruct


class IntelligentCXCoreStack(Stack):
    """Core infrastructure stack providing DynamoDB tables, S3 storage, and IAM roles."""

    def __init__(self, scope: Construct, construct_id: str, **kwargs) -> None:
        super().__init__(scope, construct_id, **kwargs)

        # Create DynamoDB tables for data storage
        self.product_catalog_table = self._create_product_catalog_table()
        self.conversations_table = self._create_conversations_table()
        self.user_profiles_table = self._create_user_profiles_table()

        # Create S3 bucket for DynamoDB exports
        self.export_bucket = self._create_export_bucket()

        # Create IAM roles for service integration
        self.iam_construct = IntelligentCXIAMConstruct(
            self,
            "IntelligentCXIAM",
            product_catalog_table=self.product_catalog_table,
            export_bucket=self.export_bucket,
            opensearch_credentials=None,
            account_id=self.account,
            region=self.region,
        )

        self.iam_construct.add_iam_role_management_permissions()
        self._create_outputs()

    def _create_product_catalog_table(self) -> dynamodb.Table:
        """Create product catalog table with DynamoDB Streams enabled for real-time sync."""
        return dynamodb.Table(
            self,
            "GenAIProductCatalog",
            table_name=os.getenv(
                "GENAI_PRODUCT_CATALOG_TABLE_NAME", "GenAIProductCatalog"
            ),
            partition_key=dynamodb.Attribute(
                name="PK", type=dynamodb.AttributeType.STRING
            ),
            billing_mode=dynamodb.BillingMode.PAY_PER_REQUEST,
            stream=dynamodb.StreamViewType.NEW_AND_OLD_IMAGES,
            removal_policy=RemovalPolicy.DESTROY,
            point_in_time_recovery_specification=dynamodb.PointInTimeRecoverySpecification(
                point_in_time_recovery_enabled=True
            ),
        )

    def _create_conversations_table(self) -> dynamodb.Table:
        """Create conversations table with TTL for automatic message expiration."""
        return dynamodb.Table(
            self,
            "GenAIConversations",
            table_name=os.getenv(
                "GENAI_CONVERSATIONS_TABLE_NAME", "GenAIConversations"
            ),
            partition_key=dynamodb.Attribute(
                name="PK", type=dynamodb.AttributeType.STRING
            ),
            sort_key=dynamodb.Attribute(name="SK", type=dynamodb.AttributeType.STRING),
            billing_mode=dynamodb.BillingMode.PAY_PER_REQUEST,
            removal_policy=RemovalPolicy.DESTROY,
            point_in_time_recovery_specification=dynamodb.PointInTimeRecoverySpecification(
                point_in_time_recovery_enabled=True
            ),
            time_to_live_attribute="expires_at",
        )

    def _create_user_profiles_table(self) -> dynamodb.Table:
        """Create user profiles and order history table."""
        return dynamodb.Table(
            self,
            "GenAIUserProfiles",
            table_name=os.getenv("GENAI_USER_PROFILES_TABLE_NAME", "GenAIUserProfiles"),
            partition_key=dynamodb.Attribute(
                name="PK", type=dynamodb.AttributeType.STRING
            ),
            sort_key=dynamodb.Attribute(name="SK", type=dynamodb.AttributeType.STRING),
            billing_mode=dynamodb.BillingMode.PAY_PER_REQUEST,
            removal_policy=RemovalPolicy.DESTROY,
            point_in_time_recovery_specification=dynamodb.PointInTimeRecoverySpecification(
                point_in_time_recovery_enabled=True
            ),
        )

    def _create_export_bucket(self) -> s3.Bucket:
        """Create S3 bucket for DynamoDB export operations."""
        return s3.Bucket(
            self,
            "DynamoDBExportBucket",
            bucket_name=f"intelligent-cx-ddb-exports-{self.account}-{self.region}",
            removal_policy=RemovalPolicy.DESTROY,
            auto_delete_objects=True,
        )

    def _create_outputs(self):
        """Export stack outputs for use by other stacks."""
        # DynamoDB table outputs
        CfnOutput(
            self, "ProductCatalogTableName", value=self.product_catalog_table.table_name
        )
        CfnOutput(
            self, "ProductCatalogTableArn", value=self.product_catalog_table.table_arn
        )
        CfnOutput(
            self, "ConversationsTableName", value=self.conversations_table.table_name
        )
        CfnOutput(
            self, "ConversationsTableArn", value=self.conversations_table.table_arn
        )
        CfnOutput(
            self, "UserProfilesTableName", value=self.user_profiles_table.table_name
        )
        CfnOutput(
            self, "UserProfilesTableArn", value=self.user_profiles_table.table_arn
        )

        # S3 bucket outputs
        CfnOutput(self, "ExportBucketName", value=self.export_bucket.bucket_name)
        CfnOutput(self, "ExportBucketArn", value=self.export_bucket.bucket_arn)

        # IAM role outputs
        CfnOutput(
            self, "PipelineRoleArn", value=self.iam_construct.pipeline_role.role_arn
        )
        CfnOutput(
            self, "BedrockRoleArn", value=self.iam_construct.bedrock_role.role_arn
        )
        CfnOutput(self, "LambdaRoleArn", value=self.iam_construct.lambda_role.role_arn)
