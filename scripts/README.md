# Scripts

## Core Scripts

- `deploy.py` - Deploy CDK infrastructure
- `setup_bedrock_connector_simple.py` - Configure OpenSearch Bedrock integration
- `ingest_products.py` - Load product data
- `ingest_user_profiles.py` - Load user profiles and orders

## Testing

- `test_neural_search.py` - Test semantic search
- `test_specific_search.py` - Test specific queries

## Utilities

- `get_stack_outputs.py` - Display stack outputs
- `clear_dynamodb_products.py` - Clear product data

## Usage

```bash
# Deploy and setup
python scripts/deploy.py
python scripts/setup_bedrock_connector_simple.py

# Load data
python scripts/ingest_products.py
python scripts/ingest_user_profiles.py

# Test
python scripts/test_neural_search.py
```

## Configuration

All scripts use `.env` file for configuration. Key variables:
- `AWS_REGION`
- `AWS_ACCOUNT_ID` 
- `OPENSEARCH_MASTER_USER_PASSWORD`

## Options

Most scripts support `--dry-run` for testing without making changes.