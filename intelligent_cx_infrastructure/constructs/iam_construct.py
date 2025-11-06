"""
IAM Construct for Intelligent Customer Experience

Based on: https://aws.amazon.com/blogs/big-data/build-an-intelligent-customer-experience-with-amazon-dynamodb-and-amazon-opensearch-service/

Creates and manages IAM roles and policies for:
- OpenSearch Ingestion Pipeline (DynamoDB to OpenSearch sync)
- Bedrock integration (AI embeddings and text processing)
- Lambda functions (connector setup and management)
"""



from aws_cdk import (
    CfnOutput,
)
from aws_cdk import aws_dynamodb as dynamodb
from aws_cdk import aws_iam as iam
from aws_cdk import aws_opensearchservice as opensearch
from aws_cdk import aws_s3 as s3
from aws_cdk import aws_secretsmanager as secretsmanager
from constructs import Construct


class IntelligentCXIAMConstruct(Construct):
    """IAM construct providing roles and policies for service integration."""

    @staticmethod
    def create_opensearch_access_policies(
        account_id: str, region: str, pipeline_role_arn: str = None
    ) -> list[iam.PolicyStatement]:
        """Create OpenSearch access policies for demo environment (permissive for development)."""
        return [
            iam.PolicyStatement(
                effect=iam.Effect.ALLOW,
                principals=[iam.ArnPrincipal("*")],
                actions=["es:*"],
                resources=[f"arn:aws:es:{region}:{account_id}:domain/*/*"],
            )
        ]

    def __init__(
        self,
        scope: Construct,
        construct_id: str,
        product_catalog_table: dynamodb.Table,
        export_bucket: s3.Bucket,
        opensearch_credentials: secretsmanager.Secret,
        account_id: str,
        region: str,
        opensearch_domain: opensearch.Domain = None,
        **kwargs,
    ) -> None:
        super().__init__(scope, construct_id, **kwargs)

        self.product_catalog_table = product_catalog_table
        self.export_bucket = export_bucket
        self.opensearch_domain = opensearch_domain
        self.opensearch_credentials = opensearch_credentials
        self.account_id = account_id
        self.region = region

        # Create all IAM roles
        self.pipeline_role = self._create_pipeline_role()
        self.bedrock_role = self._create_bedrock_role()
        self.lambda_role = self._create_lambda_role()

    def _create_pipeline_role(self) -> iam.Role:
        """
        Create IAM role for OpenSearch Ingestion Pipeline with comprehensive permissions
        """
        pipeline_role = iam.Role(
            self,
            "OpenSearchIngestionPipelineRole",
            role_name="OpenSearchIngestionPipelineRole",
            assumed_by=iam.ServicePrincipal("osis-pipelines.amazonaws.com"),
            description="IAM role for OpenSearch Ingestion Pipeline to access DynamoDB, S3, and OpenSearch",
        )

        # Add comprehensive permissions for DynamoDB access (table, streams, and exports)
        pipeline_role.add_to_policy(
            iam.PolicyStatement(
                effect=iam.Effect.ALLOW,
                actions=[
                    "dynamodb:DescribeTable",
                    "dynamodb:DescribeStream",
                    "dynamodb:GetRecords",
                    "dynamodb:GetShardIterator",
                    "dynamodb:ListStreams",
                    "dynamodb:DescribeExport",
                    "dynamodb:ExportTableToPointInTime",
                    "dynamodb:ListExports",
                    "dynamodb:DescribeContinuousBackups",  # Required for OpenSearch Ingestion Pipeline
                ],
                resources=[
                    self.product_catalog_table.table_arn,
                    f"{self.product_catalog_table.table_arn}/export/*",
                    f"{self.product_catalog_table.table_arn}/stream/*",
                ],
            )
        )

        # Add permissions for S3 bucket access (for DynamoDB exports)
        pipeline_role.add_to_policy(
            iam.PolicyStatement(
                effect=iam.Effect.ALLOW,
                actions=[
                    "s3:GetObject",
                    "s3:PutObject",
                    "s3:DeleteObject",
                    "s3:ListBucket",
                    "s3:GetBucketLocation",
                ],
                resources=[
                    self.export_bucket.bucket_arn,
                    f"{self.export_bucket.bucket_arn}/*",
                ],
            )
        )

        # Add permissions for OpenSearch domain access (always add for any domain)
        pipeline_role.add_to_policy(
            iam.PolicyStatement(
                effect=iam.Effect.ALLOW,
                actions=[
                    "es:DescribeDomain",
                    "es:DescribeDomains",
                    "es:ESHttpGet",
                    "es:ESHttpPost",
                    "es:ESHttpPut",
                    "es:ESHttpDelete",
                    "es:ESHttpHead",
                ],
                resources=[f"arn:aws:es:{self.region}:{self.account_id}:domain/*"],
            )
        )

        # Add permissions for OpenSearch Ingestion Service operations
        pipeline_role.add_to_policy(
            iam.PolicyStatement(
                effect=iam.Effect.ALLOW,
                actions=[
                    "osis:Ingest",
                    "osis:CreatePipeline",
                    "osis:UpdatePipeline",
                    "osis:GetPipeline",
                    "osis:ListPipelines",
                ],
                resources=["*"],
            )
        )

        # Add permissions for CloudWatch Logs (for pipeline logging)
        pipeline_role.add_to_policy(
            iam.PolicyStatement(
                effect=iam.Effect.ALLOW,
                actions=[
                    "logs:CreateLogGroup",
                    "logs:CreateLogStream",
                    "logs:PutLogEvents",
                    "logs:DescribeLogGroups",
                    "logs:DescribeLogStreams",
                ],
                resources=[
                    f"arn:aws:logs:{self.region}:{self.account_id}:log-group:/aws/vendedlogs/pipelinelogs/*"
                ],
            )
        )

        # Output pipeline role ARN
        CfnOutput(
            self,
            "IngestionPipelineRoleArn",
            value=pipeline_role.role_arn,
            description="IAM role ARN for OpenSearch Ingestion Pipeline",
        )

        return pipeline_role

    def _create_bedrock_role(self) -> iam.Role:
        """
        Create IAM role for Bedrock access from OpenSearch
        """
        bedrock_role = iam.Role(
            self,
            "OpenSearchBedrockRole",
            role_name="OpenSearchBedrockRole",
            assumed_by=iam.CompositePrincipal(
                iam.ServicePrincipal("es.amazonaws.com"),
                iam.ServicePrincipal("es.aws.internal"),
                iam.ServicePrincipal("opensearch.amazonaws.com"),
                iam.ArnPrincipal(f"arn:aws:iam::{self.account_id}:root"),
            ),
            description="IAM role for OpenSearch to access Amazon Bedrock",
        )

        # Add Bedrock permissions for foundation models
        bedrock_role.add_to_policy(
            iam.PolicyStatement(
                effect=iam.Effect.ALLOW,
                actions=["bedrock:InvokeModel"],
                resources=[f"arn:aws:bedrock:*::foundation-model/*"],
            )
        )

        # Output Bedrock role ARN
        CfnOutput(
            self,
            "BedrockRoleArn",
            value=bedrock_role.role_arn,
            description="IAM role ARN for OpenSearch Bedrock access",
        )

        return bedrock_role

    def _create_lambda_role(self) -> iam.Role:
        """
        Create IAM role for Lambda function with comprehensive permissions
        """
        lambda_role = iam.Role(
            self,
            "OpenSearchConnectorLambdaRole",
            role_name="OpenSearchConnectorLambdaRole",
            assumed_by=iam.ServicePrincipal("lambda.amazonaws.com"),
            description="IAM role for Lambda function to configure OpenSearch Bedrock connector",
            managed_policies=[
                iam.ManagedPolicy.from_aws_managed_policy_name(
                    "service-role/AWSLambdaBasicExecutionRole"
                )
            ],
        )

        # Add comprehensive permissions for demo environment
        lambda_role.add_to_policy(
            iam.PolicyStatement(effect=iam.Effect.ALLOW, actions=["*"], resources=["*"])
        )

        # PassRole permission for the Bedrock role will be added in add_iam_role_management_permissions method

        # Output Lambda role ARN for external reference
        CfnOutput(
            self,
            "OpenSearchConnectorLambdaRoleArn",
            value=lambda_role.role_arn,
            description="IAM role ARN for OpenSearch connector Lambda function",
        )

        return lambda_role

    def update_opensearch_permissions(self):
        """Update IAM policies with OpenSearch domain permissions after domain is created"""
        if not self.opensearch_domain:
            return

        # Add OpenSearch permissions to pipeline role
        self.pipeline_role.add_to_policy(
            iam.PolicyStatement(
                effect=iam.Effect.ALLOW,
                actions=[
                    "es:DescribeDomain",
                    "es:DescribeDomains",
                    "es:ESHttpGet",
                    "es:ESHttpPost",
                    "es:ESHttpPut",
                    "es:ESHttpDelete",
                    "es:ESHttpHead",
                ],
                resources=[
                    self.opensearch_domain.domain_arn,
                    f"{self.opensearch_domain.domain_arn}/*",
                ],
            )
        )

        # Add OpenSearch permissions to lambda role
        self.lambda_role.add_to_policy(
            iam.PolicyStatement(
                effect=iam.Effect.ALLOW,
                actions=["es:*", "opensearch:*"],
                resources=[
                    self.opensearch_domain.domain_arn,
                    f"{self.opensearch_domain.domain_arn}/*",
                ],
            )
        )

    def add_iam_role_management_permissions(self) -> None:
        """
        Add permissions for IAM role management (for role mapping configuration)
        This is called after all roles are created to avoid circular dependencies
        """
        self.lambda_role.add_to_policy(
            iam.PolicyStatement(
                effect=iam.Effect.ALLOW,
                actions=["iam:GetRole", "iam:ListRoles", "iam:PassRole"],
                resources=[
                    self.bedrock_role.role_arn,
                    self.pipeline_role.role_arn,
                    self.lambda_role.role_arn,
                ],
            )
        )

        # Add explicit PassRole permission for OpenSearch to use the Bedrock role
        self.lambda_role.add_to_policy(
            iam.PolicyStatement(
                effect=iam.Effect.ALLOW,
                actions=["iam:PassRole"],
                resources=[self.bedrock_role.role_arn],
                conditions={
                    "StringEquals": {
                        "iam:PassedToService": [
                            "es.amazonaws.com",
                            "opensearch.amazonaws.com",
                        ]
                    }
                },
            )
        )
