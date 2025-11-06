"""
Integration Infrastructure Stack

Provides real-time data integration between DynamoDB and OpenSearch:
- Zero-ETL pipeline for automatic data synchronization
- CloudWatch logging for pipeline operations
- Bedrock connector integration for AI embeddings
"""

from aws_cdk import (
    CfnOutput,
    CfnTag,
    RemovalPolicy,
    Stack,
)
from aws_cdk import aws_iam as iam
from aws_cdk import aws_logs as logs
from aws_cdk import aws_osis as osis
from constructs import Construct


class IntelligentCXIntegrationStack(Stack):
    """Integration stack providing Zero-ETL pipeline and monitoring capabilities."""

    def __init__(
        self,
        scope: Construct,
        construct_id: str,
        product_catalog_table_arn: str,
        conversations_table_arn: str,
        user_profiles_table_arn: str,
        export_bucket_name: str,
        pipeline_role: iam.Role,
        opensearch_domain_endpoint: str,
        opensearch_domain_arn: str,
        **kwargs,
    ) -> None:
        super().__init__(scope, construct_id, **kwargs)

        self.product_catalog_table_arn = product_catalog_table_arn
        self.opensearch_domain_endpoint = opensearch_domain_endpoint
        self.opensearch_domain_arn = opensearch_domain_arn
        self.pipeline_role = pipeline_role
        self.export_bucket_name = export_bucket_name

        # Create Zero-ETL pipeline for real-time data sync
        self.ingestion_pipeline = self._create_zero_etl_pipeline()

        self._create_outputs()

    def _create_zero_etl_pipeline(self) -> osis.CfnPipeline:
        """Create Zero-ETL pipeline for real-time DynamoDB to OpenSearch synchronization."""
        # CloudWatch log group for pipeline monitoring
        pipeline_log_group = logs.LogGroup(
            self,
            "IngestionPipelineLogGroup",
            log_group_name="/aws/vendedlogs/pipelinelogs/ddb-genai-product-pipe",
            retention=logs.RetentionDays.ONE_WEEK,
            removal_policy=RemovalPolicy.DESTROY,
        )

        # Pipeline configuration using OpenSearch Ingestion Service
        pipeline_config = f"""version: '2'
dynamodb-pipeline:
  source:
    dynamodb:
      acknowledgments: true
      aws:
        region: {self.region}
        sts_role_arn: {self.pipeline_role.role_arn}
      tables:
      - table_arn: {self.product_catalog_table_arn}
        stream:
          start_position: LATEST
        export:
          s3_bucket: {self.export_bucket_name}
          s3_prefix: ddb-to-opensearch-export/
          s3_region: {self.region}
  sink:
  - opensearch:
      aws:
        region: {self.region}
        sts_role_arn: {self.pipeline_role.role_arn}
      hosts:
      - https://{self.opensearch_domain_endpoint}
      index: genai-products
      index_type: custom
      document_id: "${{getMetadata(\\"primary_key\\")}}"
      action: "${{getMetadata(\\"opensearch_action\\")}}"
      document_version: "${{getMetadata(\\"document_version\\")}}"
      document_version_type: 'external'"""

        return osis.CfnPipeline(
            self,
            "DDBGenAIProductPipeline",
            pipeline_name="ddb-genai-product-pipe",
            pipeline_configuration_body=pipeline_config,
            min_units=1,
            max_units=3,
            log_publishing_options=osis.CfnPipeline.LogPublishingOptionsProperty(
                is_logging_enabled=True,
                cloud_watch_log_destination=osis.CfnPipeline.CloudWatchLogDestinationProperty(
                    log_group=pipeline_log_group.log_group_name
                ),
            ),
            tags=[
                CfnTag(key="Environment", value="Demo"),
                CfnTag(key="Purpose", value="Zero-ETL-Integration"),
            ],
        )

    def _create_outputs(self):
        """Export pipeline ARN for monitoring and management."""
        CfnOutput(
            self,
            "IngestionPipelineArn",
            value=self.ingestion_pipeline.attr_pipeline_arn,
        )
