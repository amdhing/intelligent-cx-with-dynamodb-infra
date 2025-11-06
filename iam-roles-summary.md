# IAM Roles and Permissions Summary

This document summarizes the IAM roles and permissions for the OpenSearch Bedrock connector and Zero-ETL integration.

## 1. OpenSearch Bedrock Role

**Role Name:** `OpenSearchBedrockRole`
**Purpose:** Allows OpenSearch to access Amazon Bedrock for embedding generation

### Trust Policy:
- `opensearch.amazonaws.com` (primary service principal)
- `es.amazonaws.com` (legacy compatibility)

### Permissions:
- `bedrock:InvokeModel` - Invoke Titan V2 embedding model
- `bedrock:InvokeModelWithResponseStream` - Stream responses from Bedrock
- `sts:AssumeRole` - Allow role assumption for cross-service access

### Resource Scope:
- `arn:aws:bedrock:us-east-1::foundation-model/amazon.titan-embed-text-v2:0`

## 2. OpenSearch Ingestion Pipeline Role

**Role Name:** `OpenSearchIngestionPipelineRole`
**Purpose:** Enables Zero-ETL integration between DynamoDB and OpenSearch

### Trust Policy:
- `osis-pipelines.amazonaws.com` (OpenSearch Ingestion Service)

### DynamoDB Permissions:
- `dynamodb:DescribeTable` - Read table metadata
- `dynamodb:DescribeStream` - Access stream configuration
- `dynamodb:GetRecords` - Read stream records
- `dynamodb:GetShardIterator` - Navigate stream shards
- `dynamodb:ListStreams` - Enumerate available streams
- `dynamodb:DescribeExport` - Access export metadata
- `dynamodb:ExportTableToPointInTime` - Create table exports
- `dynamodb:ListExports` - List available exports

### S3 Permissions:
- `s3:GetObject` - Read exported data
- `s3:PutObject` - Write export files
- `s3:DeleteObject` - Clean up temporary files
- `s3:ListBucket` - Navigate bucket contents
- `s3:GetBucketLocation` - Determine bucket region

### OpenSearch Permissions:
- `es:DescribeDomain` - Read domain configuration
- `es:ESHttpGet/Post/Put/Delete/Head` - Full HTTP access to indices

### OSIS Permissions:
- `osis:Ingest` - Write data to pipeline
- `osis:CreatePipeline` - Create ingestion pipelines
- `osis:UpdatePipeline` - Modify pipeline configuration
- `osis:GetPipeline` - Read pipeline status
- `osis:ListPipelines` - Enumerate pipelines

### CloudWatch Logs Permissions:
- `logs:CreateLogGroup/CreateLogStream/PutLogEvents` - Pipeline logging

## 3. OpenSearch Connector Lambda Role

**Role Name:** `OpenSearchConnectorLambdaRole`
**Purpose:** Configure OpenSearch Bedrock connector and security mappings

### Trust Policy:
- `lambda.amazonaws.com`

### OpenSearch Permissions:
- `es:*` - Full OpenSearch domain management
- `opensearch:*` - Full OpenSearch service access

### Secrets Manager Permissions:
- `secretsmanager:GetSecretValue` - Retrieve admin credentials
- `secretsmanager:DescribeSecret` - Read secret metadata

### Bedrock Permissions:
- `bedrock:InvokeModel` - Test embedding generation
- `bedrock:InvokeModelWithResponseStream` - Stream responses
- `bedrock:ListFoundationModels` - Enumerate available models
- `bedrock:GetFoundationModel` - Read model metadata

### IAM Permissions:
- `iam:GetRole` - Read role configuration
- `iam:ListRoles` - Enumerate roles
- `iam:PassRole` - Allow role delegation

## 4. OpenSearch Security Role Mappings

The Lambda function configures the following OpenSearch security role mappings:

### all_access Role Mapping:
- **Users:** admin
- **Backend Roles:** Lambda role, AOSI role, Bedrock role
- **Purpose:** Full administrative access for all service roles

### ml_full_access Role Mapping:
- **Users:** admin
- **Backend Roles:** Lambda role, Bedrock role
- **Purpose:** Machine learning operations (connector, model management)

### security_manager Role Mapping:
- **Users:** admin
- **Backend Roles:** Lambda role
- **Purpose:** Security configuration management

## 5. Resource Outputs

The following CloudFormation outputs are available for external access:

- `BedrockRoleArn` - OpenSearch Bedrock role ARN
- `IngestionPipelineRoleArn` - Pipeline role ARN
- `OpenSearchConnectorLambdaRoleArn` - Lambda role ARN
- `OpenSearchCredentialsSecretArn` - Admin credentials secret ARN

## Security Considerations

- Each role has minimum required permissions
- Resource-specific permission scoping where possible
- Service principal validation in trust policies
- Admin credentials stored in AWS Secrets Manager

## Current Configuration

- **OpenSearch Domain**: `genai-product-vectors`
- **Bedrock Model**: `amazon.titan-embed-text-v2:0` (1024 dimensions)
- **Authentication**: Username/password + IAM
- **Pipeline**: Zero-ETL DynamoDB to OpenSearch sync