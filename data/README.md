# Data Directory

This directory contains sample data files for the Intelligent CX Infrastructure project.

## Files

- **`generated_products.jsonl`** - Sample product catalog data in JSON Lines format

## Data Format

### generated_products.jsonl

Each line contains a JSON object representing a product with the following structure:

```json
{
  "name": "Product Name",
  "brand": "Brand Name", 
  "description": "Product description",
  "category": "Main Category",
  "subcategory": "Sub Category",
  "price": 99.99,
  "tags": ["tag1", "tag2"],
  "specifications": {
    "key": "value"
  },
  "availability": {
    "in_stock": true,
    "quantity": 100
  },
  "reviews": {
    "average_rating": 4.5,
    "total_reviews": 150,
    "recent_review": "Great product!"
  }
}
```

## Usage

The data files are automatically used by the ingestion scripts:

```bash
# Load product data
python scripts/ingest_products.py

# Validate data format
python scripts/ingest_products.py --validate-sample
```

## Adding New Data

To add new sample data:

1. Create or modify JSONL files in this directory
2. Update the `.env` file if using different filenames
3. Run the appropriate ingestion script

## Data Generation

The sample data was generated using AI to create realistic product information for demonstration purposes. All data is synthetic and for testing only.