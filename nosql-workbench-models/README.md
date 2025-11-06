# NoSQL Workbench Data Models

This directory contains [Amazon DynamoDB NoSQL Workbench](https://docs.aws.amazon.com/amazondynamodb/latest/developerguide/workbench.html) data models for the Intelligent Customer Experience system.

## What is NoSQL Workbench?

Amazon DynamoDB NoSQL Workbench is a visual tool that helps you design, create, query, and manage DynamoDB tables. It provides a visual representation of your data model and helps you understand access patterns.

**Download**: [NoSQL Workbench for Amazon DynamoDB](https://docs.aws.amazon.com/amazondynamodb/latest/developerguide/workbench.settingup.html)

## Data Models

### 1. GenAI Product Catalog

**File**: [`GenAIProductCatalog.json`](GenAIProductCatalog.json)

Stores product information with vector embeddings for semantic search.

![Product Catalog Model](product_catalog.png)

**Key Attributes**:
- **PK**: `PRODUCT#{ULID}` - Unique product identifier
- **name**: Product name
- **brand**: Brand name  
- **description**: Detailed product description
- **category**: Main product category
- **subcategory**: Specific subcategory
- **price**: Product price
- **specifications**: Technical specifications (Map)
- **reviews**: Review data with ratings
- **embedding**: 1024-dimensional vector for semantic search
- **created_at**: ISO timestamp

**Access Patterns**:
- Get product by ID
- Query products by category
- Vector similarity search via OpenSearch

### 2. GenAI Conversations

**File**: [`GenAIConversations.json`](GenAIConversations.json)

Manages user conversations and chat messages with TTL for automatic cleanup.

![Conversations Model](conversations.png)

**Key Structure**:
- **PK**: User ID (e.g., "user123")
- **SK**: Sort key with two patterns:
  - `CONV#{conversationId}` - Conversation metadata
  - `CHAT#{conversationId}#MSG#{ULID}` - Individual messages

**Conversation Metadata**:
- **username**: User's display name
- **title**: Conversation title
- **description**: Conversation description
- **created_at**: Unix timestamp
- **expires_at**: TTL timestamp (90 days)

**Message Attributes**:
- **message**: Message content
- **sender**: "User" or "Bot"
- **sentiment**: Optional sentiment analysis
- **created_at**: Unix timestamp
- **expires_at**: TTL timestamp (90 days)

**Access Patterns**:
- Get all conversations for a user
- Get all messages in a conversation
- Automatic cleanup after 90 days

### 3. GenAI User Profiles

**File**: [`GenAIUserProfiles.json`](GenAIUserProfiles.json)

Stores user profile information and order history for personalization.

![User Profiles and Order History Model](profiles_order_history.png)

**Key Structure**:
- **PK**: `demo-user-{id}` - User identifier
- **SK**: Sort key with two patterns:
  - `PROFILE` - User profile data
  - `ORDER#{orderId}` - Order history

**Profile Attributes** (SK = "PROFILE"):
- **name**: User's full name
- **email**: Email address
- **address**: Shipping address
- **phone**: Phone number
- **address_updated**: Last address update timestamp

**Order Attributes** (SK starts with "ORDER#"):
- **status**: Order status ("processing", "shipped", "delivered")
- **total**: Order total amount (matches sum of item prices)
- **items**: Array of product objects with full details
- **order_date**: ISO timestamp
- **tracking_number**: Shipping tracking number
- **shipping_address**: Delivery address
- **estimated_delivery**: Expected delivery date

**Access Patterns**:
- Get user profile
- Get user's order history
- Query orders by status
- Personalization based on purchase history

## Complete Model

**File**: [`IntelligentCX-Complete-Model.json`](IntelligentCX-Complete-Model.json)

Contains all three data models in a single file for easy import into NoSQL Workbench.

## Using the Models

### Import into NoSQL Workbench

1. Download and install [NoSQL Workbench](https://docs.aws.amazon.com/amazondynamodb/latest/developerguide/workbench.settingup.html)
2. Open NoSQL Workbench
3. Click "Import data model"
4. Select one of the JSON files from this directory
5. Explore the data model visually

### Deploy to AWS

The models are automatically deployed when you run the CDK infrastructure:

```bash
python scripts/deploy.py
```

### Load Sample Data

After deployment, load sample data using the provided scripts:

```bash
python scripts/ingest_products.py
python scripts/ingest_user_profiles.py
```

## Data Model Design Principles

### Single Table Design
Each table uses DynamoDB single-table design patterns with composite primary keys (PK + SK) to support multiple access patterns efficiently.

### TTL (Time To Live)
The conversations table uses TTL to automatically clean up old messages after 90 days, reducing storage costs.

### Vector Embeddings
Product descriptions are automatically converted to 1024-dimensional vectors using Amazon Bedrock Titan embeddings for semantic search.

### Consistent Pricing
Order totals accurately reflect the sum of individual item prices to avoid confusion in AI-powered recommendations.

## Related Documentation

- [DynamoDB Best Practices](https://docs.aws.amazon.com/amazondynamodb/latest/developerguide/best-practices.html)
- [NoSQL Workbench User Guide](https://docs.aws.amazon.com/amazondynamodb/latest/developerguide/workbench.html)
- [Single Table Design](https://docs.aws.amazon.com/amazondynamodb/latest/developerguide/bp-modeling-nosql-B.html)