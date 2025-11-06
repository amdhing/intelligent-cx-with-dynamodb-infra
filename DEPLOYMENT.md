# Deployment Guide

## Prerequisites

- AWS CLI configured
- CDK CLI: `npm install -g aws-cdk`
- Python 3.11+
- Bedrock model access for `amazon.titan-embed-text-v2:0`

## Setup

1. **Environment**
   ```bash
   cp .env.example .env
   # Edit .env with your AWS account ID and OpenSearch password
   ```

2. **Deploy**
   ```bash
   python scripts/deploy.py
   python scripts/setup_bedrock_connector_simple.py
   python scripts/ingest_products.py
   python scripts/ingest_user_profiles.py
   ```

3. **Test**
   ```bash
   python scripts/test_neural_search.py
   ```

## Deployment Process

The deployment script performs these steps:

1. **Prerequisites Validation**
   - AWS credentials check
   - CDK CLI availability
   - Required files verification

2. **CDK Bootstrap** (if needed)
   - Creates CDK toolkit stack
   - Sets up deployment resources

3. **Stack Synthesis**
   - Generates CloudFormation template
   - Validates CDK code

4. **Stack Deployment**
   - Deploys infrastructure resources
   - Captures stack outputs

5. **Resource Validation**
   - Verifies DynamoDB tables
   - Checks OpenSearch domain
   - Validates IAM roles

6. **Rollback** (if validation fails)
   - Destroys failed resources
   - Reports error details

## Stack Outputs

After successful deployment, the stack provides comprehensive outputs for external applications:

### Viewing Stack Outputs

```bash
# Display all outputs organized by category
python get_stack_outputs.py

# Filter by category
python get_stack_outputs.py --category "DynamoDB"
python get_stack_outputs.py --category "OpenSearch"

# Export to JSON file
python get_stack_outputs.py --export-json

# Export demo application configuration
python get_stack_outputs.py --demo-config
```

### Output Categories

#### DynamoDB Tables
- `ProductCatalogTableName`: GenAI Product Catalog table
- `ConversationsTableName`: GenAI Conversations table  
- `UserProfilesTableName`: GenAI User Profiles table
- Table ARNs and stream ARNs

#### OpenSearch Service
- `OpenSearchDomainEndpoint`: Domain endpoint for API access
- `OpenSearchDashboardsURL`: Management interface URL
- `OpenSearchIndexName`: Vector search index name
- `VectorDimensions`: Embedding vector dimensions (1536)

#### Zero-ETL Integration
- `IngestionPipelineArn`: Pipeline ARN for monitoring
- `IngestionPipelineEndpoint`: Pipeline endpoint URL
- `ExportBucketName`: S3 bucket for DynamoDB exports

#### IAM Roles
- `BedrockRoleArn`: OpenSearch Bedrock connector role
- `PipelineRoleArn`: Ingestion pipeline role
- `LambdaRoleArn`: Lambda execution role

#### Bedrock Configuration
- `BedrockRegion`: Bedrock service region
- `EmbeddingModelId`: Titan embedding model identifier



## Using Outputs in External Applications

### Method 1: JSON Configuration File

```bash
# Generate demo configuration
python get_stack_outputs.py --demo-config

# Use in your application
cat demo-config.json
```

### Method 2: CloudFormation Exports

All outputs are exported with the pattern `{StackName}-{OutputKey}`:

```python
import boto3

cf = boto3.client('cloudformation')
exports = cf.list_exports()

# Find specific export
for export in exports['Exports']:
    if export['Name'] == 'IntelligentCXStack-ProductCatalogTableName':
        table_name = export['Value']
```

### Method 3: Direct Stack Query

```python
import boto3

cf = boto3.client('cloudformation')
response = cf.describe_stacks(StackName='IntelligentCXStack')
outputs = response['Stacks'][0]['Outputs']

# Extract specific output
table_name = next(
    output['OutputValue'] for output in outputs 
    if output['OutputKey'] == 'ProductCatalogTableName'
)
```

## Troubleshooting

### Common Issues

1. **CDK Bootstrap Required**
   ```
   Error: Need to perform AWS CDK bootstrap
   Solution: Run `cdk bootstrap` or use deployment script
   ```

2. **Environment Variables Missing**
   ```
   Error: AWS_ACCOUNT_ID not set
   Solution: Configure .env file with your AWS account ID
   ```

3. **OpenSearch Domain Creation Timeout**
   ```
   Error: Domain creation takes 15-20 minutes
   Solution: Wait for completion or check AWS console
   ```

4. **IAM Permission Errors**
   ```
   Error: Access denied for service
   Solution: Ensure AWS credentials have required permissions
   ```

### Validation Failures

If deployment validation fails:

1. **Check Resource Status**
   ```bash
   # View stack events
   aws cloudformation describe-stack-events --stack-name IntelligentCXStack
   
   # Check specific resources
   aws dynamodb describe-table --table-name GenAIProductCatalog
   aws opensearch describe-domain --domain-name genai-product-vectors
   ```

2. **Manual Rollback**
   ```bash
   # If automatic rollback fails
   cdk destroy --force
   ```

### Monitoring Deployment

1. **CloudFormation Console**
   - Monitor stack creation progress
   - View resource creation events
   - Check error messages

2. **CloudWatch Logs**
   - Lambda function logs
   - OpenSearch Ingestion Pipeline logs

3. **AWS Service Consoles**
   - DynamoDB: Table status and metrics
   - OpenSearch: Domain health and indices
   - Bedrock: Model access and usage

## Quick Start

1. **Deploy Infrastructure:**
   ```bash
   python scripts/deploy.py
   ```

2. **Get Stack Outputs:**
   ```bash
   python scripts/get_stack_outputs.py --demo-config
   ```

3. **Load Sample Data:**
   ```bash
   python scripts/ingest_products.py
   python scripts/ingest_user_profiles.py
   ```

4. **Test Neural Search:**
   ```bash
   python scripts/test_neural_search.py
   python scripts/test_specific_search.py
   ```

## Next Steps

After successful deployment:

1. **Verify Zero-ETL Integration**
   - Check OpenSearch index for replicated data
   - Verify vector embeddings generation

2. **Test Neural Search**
   - Run `python scripts/test_neural_search.py`
   - Test specific queries with `python scripts/test_specific_search.py`
   - Use OpenSearch Dashboards for manual queries

3. **Monitor Infrastructure**
   - Check pipeline processing metrics via AWS Console
   - Monitor OpenSearch domain health

## Security Considerations

- **OpenSearch Access**: Currently configured for demo with IP-based access
- **Credentials**: Master password stored in environment variables
- **IAM Roles**: Minimal permissions for demo purposes
- **Encryption**: Enabled for all data at rest and in transit

For production deployments, implement:
- VPC-based OpenSearch access
- AWS Secrets Manager for credentials
- Least-privilege IAM policies
- Additional monitoring and alerting