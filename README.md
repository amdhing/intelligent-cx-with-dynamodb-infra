# Intelligent Customer Experience with DynamoDB Infrastructure

> ⚠️ **Development Demo Project**  
> This is a development and demonstration project. Some AWS architecture best practices may not have been followed in favor of simplicity and demo purposes. Not intended for production use without proper security and architecture review.

[![Code style: black](https://img.shields.io/badge/code%20style-black-000000.svg)](https://github.com/psf/black)
[![Imports: isort](https://img.shields.io/badge/%20imports-isort-%231674b1?style=flat&labelColor=ef8336)](https://pycqa.github.io/isort/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)

A demo system showcasing intelligent customer experiences with AWS CDK, featuring real-time data sync, vector search, and AI embeddings.

**🔗 Related Repository**: [Demo Application](https://github.com/amdhing/intelligent-cx-with-dynamodb-demo) - Frontend application that uses this infrastructure

## 🏗️ Architecture

- **Amazon DynamoDB**: Product catalog, conversations, and user profiles with streams enabled
- **Amazon OpenSearch Service**: Vector search with Bedrock embeddings and KNN indexing
- **OpenSearch Ingestion Pipeline**: Zero-ETL real-time data synchronization
- **Amazon Bedrock**: AI embeddings using Titan Text Embeddings V2 model
- **AWS Lambda**: Bedrock connector configuration and management
- **Amazon S3**: DynamoDB export storage for initial data loads

## 🚀 Quick Start

### Prerequisites

- Python 3.11+
- AWS CLI configured with appropriate permissions
- AWS CDK CLI: `npm install -g aws-cdk`
- Bedrock model access for `amazon.titan-embed-text-v2:0`

### Installation

1. **Clone and Setup Environment**
   ```bash
   git clone <repository-url>
   cd intelligent-cx-ddb-infrastructure
   pip install -r requirements.txt
   ```

2. **Configure Environment**
   ```bash
   cp .env.example .env
   # Edit .env with your AWS account details and OpenSearch password
   ```

3. **Deploy Infrastructure**
   ```bash
   python scripts/deploy.py
   ```

4. **Setup Bedrock Integration**
   ```bash
   python scripts/setup_bedrock_connector_simple.py
   ```

5. **Load Sample Data**
   ```bash
   python scripts/ingest_products.py
   python scripts/ingest_user_profiles.py
   ```

6. **Test Neural Search**
   ```bash
   python scripts/test_neural_search.py
   python scripts/test_specific_search.py
   ```

## Features

- Real-time data sync via Zero-ETL pipeline
- AI-powered semantic search with Bedrock embeddings
- Vector search with 1024-dimensional embeddings
- Single-command deployment with CDK

## 📁 Project Structure

```
├── app.py                                    # CDK application entry point
├── intelligent_cx_infrastructure/            # Infrastructure code
│   ├── core_stack.py                       # DynamoDB, S3, IAM resources
│   ├── opensearch_stack.py                 # OpenSearch domain and security
│   ├── integration_stack.py                # Zero-ETL pipeline and logging
│   └── constructs/
│       └── iam_construct.py                # IAM roles and policies
├── scripts/                                  # Utility scripts
│   ├── deploy.py                            # Infrastructure deployment
│   ├── ingest_products.py                  # Product data ingestion
│   ├── ingest_user_profiles.py             # User profile and order data
│   ├── setup_bedrock_connector_simple.py   # Bedrock integration setup
│   ├── test_neural_search.py               # Neural search testing
│   ├── test_specific_search.py             # Specific query testing
│   └── clear_dynamodb_products.py          # Data cleanup utility
├── data/                                     # Sample data
│   └── clean_products_opensearch_ready.jsonl # 697 cleaned products
├── nosql-workbench-models/                  # NoSQL Workbench models
│   ├── README.md                            # Data models documentation
│   ├── IntelligentCX-Complete-Model.json   # Complete data model
│   ├── GenAIProductCatalog.json            # Product catalog model
│   ├── GenAIConversations.json             # Conversations model
│   └── GenAIUserProfiles.json              # User profiles model
├── pyproject.toml                           # Python project configuration
├── requirements.txt                         # Production dependencies
├── requirements-dev.txt                     # Development dependencies
└── .pre-commit-config.yaml                 # Pre-commit hooks configuration
```

## Development

```bash
# Install development dependencies
pip install -r requirements-dev.txt

# Format and lint
black . && isort . && flake8 .

# Install pre-commit hooks
pre-commit install
```

## 📊 Data Models

The system uses three main DynamoDB tables:

### GenAIProductCatalog
- **PK**: `PRODUCT#{ULID}` - Product identifier
- **Attributes**: name, brand, description, category, price, specifications, reviews
- **Features**: DynamoDB Streams enabled, automatic OpenSearch sync

### GenAIConversations  
- **PK**: User ID - Partition by user
- **SK**: `CONV#{conversationId}` or `CHAT#{conversationId}#MSG#{ULID}`
- **Features**: TTL enabled (90 days), conversation and message storage

### GenAIUserProfiles
- **PK**: `demo-user-{id}` - User identifier  
- **SK**: `PROFILE` or `ORDER#{orderId}` - Profile or order data
- **Features**: User profiles and order history for personalization

## Configuration

Create `.env` file:
```bash
AWS_REGION=us-east-1
AWS_ACCOUNT_ID=your-account-id
OPENSEARCH_MASTER_USER_PASSWORD=your-secure-password
```

Requires AWS permissions for DynamoDB, OpenSearch, IAM, S3, Bedrock, and Lambda.

## 📚 Documentation

- [`DEPLOYMENT.md`](DEPLOYMENT.md) - Deployment guide
- [`scripts/README.md`](scripts/README.md) - Script documentation
- [`nosql-workbench-models/README.md`](nosql-workbench-models/README.md) - Data models and NoSQL Workbench guide
- [`iam-roles-summary.md`](iam-roles-summary.md) - IAM roles and permissions

## Related Projects

- **[Demo Application](https://github.com/amdhing/intelligent-cx-with-dynamodb-demo)** - Frontend application showcasing the intelligent customer experience

## License

MIT License - see [LICENSE](LICENSE) file.

## Reference

Based on [AWS blog post](https://aws.amazon.com/blogs/big-data/build-an-intelligent-customer-experience-with-amazon-dynamodb-and-amazon-opensearch-service/)