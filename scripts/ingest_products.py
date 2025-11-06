#!/usr/bin/env python3
"""
Product Data Ingestion Script

Loads product data from JSONL file and ingests into DynamoDB table.
Supports validation, dry-run mode, and batch processing for efficient ingestion.
"""

import json
import os
import sys
from datetime import datetime, timezone
from decimal import Decimal

import boto3
from dotenv import load_dotenv

load_dotenv()


def validate_product(product):
    """Validate that product contains all required fields and proper structure."""
    required_fields = [
        "product_id",
        "name",
        "brand",
        "description",
        "category",
        "subcategory",
        "price",
        "tags",
        "specifications",
        "availability",
        "reviews",
    ]

    for field in required_fields:
        if field not in product:
            return False

    # Validate reviews structure
    reviews = product.get("reviews", {})
    return all(
        key in reviews for key in ["average_rating", "total_reviews", "recent_review"]
    )


def transform_product(product):
    """Transform product data into DynamoDB item format."""
    product_id = product["product_id"]

    return {
        "PK": f"PRODUCT#{product_id}",
        "name": product["name"],
        "brand": product["brand"],
        "description": product["description"],
        "category": product["category"],
        "subcategory": product["subcategory"],
        "price": Decimal(str(product["price"])),
        "tags": product["tags"],
        "specifications": product["specifications"],
        "availability": product["availability"],
        "reviews": {
            "average_rating": Decimal(str(product["reviews"]["average_rating"])),
            "total_reviews": product["reviews"]["total_reviews"],
            "recent_review": product["reviews"]["recent_review"],
        },
        "created_at": datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"),
    }


def load_products(filename):
    """Load and parse products from JSONL file."""
    if not os.path.exists(filename):
        raise FileNotFoundError(f"File not found: {filename}")

    products = []
    with open(filename, "r", encoding="utf-8") as f:
        for line_num, line in enumerate(f, 1):
            line = line.strip()
            if not line:
                continue

            try:
                product = json.loads(line)
                products.append(product)
            except json.JSONDecodeError as e:
                print(f"JSON error on line {line_num}: {e}")
                continue

    return products


def ingest_products(products, table_name, aws_region, dry_run=False):
    """Process and ingest products into DynamoDB table."""
    if dry_run:
        print("DRY RUN MODE - No data will be written to DynamoDB")

    if not dry_run:
        dynamodb = boto3.resource("dynamodb", region_name=aws_region)
        table = dynamodb.Table(table_name)

        # Verify table exists and is accessible
        try:
            client = boto3.client("dynamodb", region_name=aws_region)
            response = client.describe_table(TableName=table_name)
            print(f"Table {table_name} status: {response['Table']['TableStatus']}")
        except client.exceptions.ResourceNotFoundException:
            print(f"ERROR: Table {table_name} does not exist. Deploy CDK stack first.")
            return False

    successful = 0
    failed = 0
    batch_size = 5

    print(f"Processing {len(products)} products...")

    for i in range(0, len(products), batch_size):
        batch = products[i : i + batch_size]
        batch_num = (i // batch_size) + 1
        total_batches = (len(products) + batch_size - 1) // batch_size

        print(f"Batch {batch_num}/{total_batches} ({len(batch)} items)")

        if dry_run:
            # Validation mode only
            for product in batch:
                if validate_product(product):
                    try:
                        transform_product(product)
                        successful += 1
                    except Exception as e:
                        print(f"Transform error: {product.get('name', 'Unknown')}: {e}")
                        failed += 1
                else:
                    print(f"Validation failed: {product.get('name', 'Unknown')}")
                    failed += 1
        else:
            # Write to DynamoDB
            try:
                for product in batch:
                    if validate_product(product):
                        try:
                            item = transform_product(product)
                            table.put_item(Item=item)
                            successful += 1
                        except Exception as e:
                            print(f"Write error: {product.get('name', 'Unknown')}: {e}")
                            failed += 1
                    else:
                        print(f"Validation failed: {product.get('name', 'Unknown')}")
                        failed += 1
            except Exception as e:
                print(f"Batch error: {e}")
                failed += len(batch)

    # Summary
    total = successful + failed
    success_rate = (successful / total * 100) if total > 0 else 0

    print(f"\nResults:")
    print(f"  Successful: {successful}")
    print(f"  Failed: {failed}")
    print(f"  Success rate: {success_rate:.1f}%")

    return successful > 0


def main():
    """Main entry point for product ingestion."""
    import argparse

    parser = argparse.ArgumentParser(description="Ingest products into DynamoDB")
    parser.add_argument(
        "--dry-run", action="store_true", help="Validate only, do not write to DynamoDB"
    )
    parser.add_argument(
        "--validate-sample", action="store_true", help="Validate first 10 products only"
    )
    args = parser.parse_args()

    # Load configuration from environment
    aws_region = os.getenv("AWS_REGION", "us-east-1")
    table_name = os.getenv("GENAI_PRODUCT_CATALOG_TABLE_NAME", "GenAIProductCatalog")
    products_file = os.getenv(
        "PRODUCTS_FILE", "data/clean_products_opensearch_ready.jsonl"
    )

    print(f"Configuration:")
    print(f"  Region: {aws_region}")
    print(f"  Table: {table_name}")
    print(f"  File: {products_file}")
    print()

    try:
        products = load_products(products_file)
        print(f"Loaded {len(products)} products")

        if args.validate_sample:
            # Quick validation sample
            sample_size = min(10, len(products))
            valid_count = 0

            for i in range(sample_size):
                product = products[i]
                if validate_product(product):
                    try:
                        transform_product(product)
                        print(f"✅ {product.get('name', 'Unknown')}")
                        valid_count += 1
                    except Exception as e:
                        print(f"❌ {product.get('name', 'Unknown')}: {e}")
                else:
                    print(f"❌ {product.get('name', 'Unknown')}: validation failed")

            print(f"\nSample validation: {valid_count}/{sample_size} valid")
            return valid_count == sample_size

        # Full ingestion or validation
        success = ingest_products(
            products, table_name, aws_region, dry_run=args.dry_run
        )

        mode = "validated" if args.dry_run else "ingested"
        if success:
            print(f"✅ Products {mode} successfully!")
        else:
            print("❌ Ingestion failed!")

        return success

    except Exception as e:
        print(f"ERROR: {e}")
        return False


if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)
