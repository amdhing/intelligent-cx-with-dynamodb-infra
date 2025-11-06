import os

from aws_cdk import (
    CfnOutput,
    RemovalPolicy,
    SecretValue,
    Stack,
)
from aws_cdk import aws_ec2 as ec2
from aws_cdk import aws_iam as iam
from aws_cdk import aws_opensearchservice as opensearch
from constructs import Construct


class IntelligentCXOpenSearchStack(Stack):
    """OpenSearch infrastructure stack"""

    def __init__(
        self, scope: Construct, construct_id: str, pipeline_role_arn: str, **kwargs
    ) -> None:
        super().__init__(scope, construct_id, **kwargs)

        self.pipeline_role_arn = pipeline_role_arn

        # Create OpenSearch domain
        self.opensearch_domain = self._create_opensearch_domain()

        # Create outputs
        self._create_outputs()

    def _create_opensearch_domain(self) -> opensearch.Domain:
        """Create OpenSearch domain with vector search capabilities - using username/password auth like working template"""
        master_password = os.getenv("OPENSEARCH_MASTER_USER_PASSWORD")
        if not master_password:
            raise ValueError(
                "OPENSEARCH_MASTER_USER_PASSWORD environment variable is required"
            )

        # Create a permissive access policy exactly like the working CloudFormation template
        opensearch_access_policies = [
            iam.PolicyStatement(
                effect=iam.Effect.ALLOW,
                principals=[iam.AnyPrincipal()],  # Use "*" like working template
                actions=["es:*"],
                resources=[
                    f"arn:aws:es:{self.region}:{self.account}:domain/*/*"
                ],  # Match working template pattern
            )
        ]

        domain = opensearch.Domain(
            self,
            "GenAIProductVectorsDomain",
            domain_name="genai-product-vectors",
            version=opensearch.EngineVersion.OPENSEARCH_2_11,  # Match working template version
            capacity=opensearch.CapacityConfig(
                data_nodes=1,
                data_node_instance_type="r6g.xlarge.search",  # Match working template instance type
                master_nodes=0,
                multi_az_with_standby_enabled=False,
            ),
            ebs=opensearch.EbsOptions(
                volume_size=20, volume_type=ec2.EbsDeviceVolumeType.GP3
            ),
            encryption_at_rest=opensearch.EncryptionAtRestOptions(enabled=True),
            node_to_node_encryption=True,
            enforce_https=True,
            # Use username/password authentication like the working template
            fine_grained_access_control=opensearch.AdvancedSecurityOptions(
                master_user_name="admin",  # Use username/password like working template
                master_user_password=SecretValue.unsafe_plain_text(
                    master_password
                ),  # Use .env password
            ),
            access_policies=opensearch_access_policies,
            zone_awareness=opensearch.ZoneAwarenessConfig(enabled=False),
            logging=opensearch.LoggingOptions(
                app_log_enabled=True, slow_index_log_enabled=True
            ),
            removal_policy=RemovalPolicy.DESTROY,
        )

        return domain

    def _create_outputs(self):
        """Create stack outputs for cross-stack references"""
        CfnOutput(
            self,
            "OpenSearchDomainEndpoint",
            value=self.opensearch_domain.domain_endpoint,
        )
        CfnOutput(self, "OpenSearchDomainArn", value=self.opensearch_domain.domain_arn)
        CfnOutput(
            self, "OpenSearchDomainName", value=self.opensearch_domain.domain_name
        )
