#!/usr/bin/env python3
"""
Clear Product Data Script for GenAI Product Catalog

Scans and deletes all existing products from the GenAIProductCatalog DynamoDB table.
Uses batch operations for efficient deletion.
"""

import os
import sys
import time


import boto3
from dotenv import load_dotenv

load_dotenv()


def scan_all_products(table):
    """Scan all products from DynamoDB table"""
    print("Scanning all products from DynamoDB...")

    products = []
    scan_kwargs = {}

    while True:
        response = table.scan(**scan_kwargs)
        products.extend(response.get("Items", []))

        # Check if there are more items to scan
        if "LastEvaluatedKey" not in response:
            break

        scan_kwargs["ExclusiveStartKey"] = response["LastEvaluatedKey"]
        print(f"Scanned {len(products)} products so far...")

    print(f"Total products found: {len(products)}")
    return products


def delete_products_batch(table, products, dry_run=False):
    """Delete products using batch operations"""
    if dry_run:
        print("DRY RUN MODE - No data will be deleted from DynamoDB")
        return len(products)

    if not products:
        print("No products to delete")
        return 0

    print(f"Deleting {len(products)} products using batch operations...")

    batch_size = 25  # DynamoDB batch_writer limit
    deleted_count = 0
    failed_count = 0

    # Process in batches
    for i in range(0, len(products), batch_size):
        batch = products[i : i + batch_size]
        batch_num = (i // batch_size) + 1
        total_batches = (len(products) + batch_size - 1) // batch_size

        print(f"Processing batch {batch_num}/{total_batches} ({len(batch)} items)")

        try:
            with table.batch_writer() as batch_writer:
                for product in batch:
                    # Extract the primary key for deletion
                    pk = product["PK"]

                    try:
                        batch_writer.delete_item(Key={"PK": pk})
                        deleted_count += 1
                    except Exception as e:
                        print(f"Failed to delete product {pk}: {e}")
                        failed_count += 1

            # Small delay between batches to avoid throttling
            if batch_num < total_batches:
                time.sleep(0.5)

        except Exception as e:
            print(f"Batch deletion error: {e}")
            failed_count += len(batch)

    print(f"Deletion complete:")
    print(f"  Successfully deleted: {deleted_count}")
    print(f"  Failed deletions: {failed_count}")

    return deleted_count


def verify_table_empty(table):
    """Verify that the table is empty after deletion"""
    print("Verifying table is empty...")

    response = table.scan(Limit=1)
    item_count = response.get("Count", 0)

    if item_count == 0:
        print("✅ Table is empty - ready for clean data ingestion")
        return True
    else:
        print(f"❌ Table still contains {item_count} items")
        return False


def get_table_info(table_name, aws_region):
    """Get table information and verify it exists"""
    try:
        client = boto3.client("dynamodb", region_name=aws_region)
        response = client.describe_table(TableName=table_name)

        table_status = response["Table"]["TableStatus"]
        item_count = response["Table"]["ItemCount"]

        print(f"Table Information:")
        print(f"  Name: {table_name}")
        print(f"  Status: {table_status}")
        print(f"  Approximate Item Count: {item_count}")
        print()

        if table_status != "ACTIVE":
            print(f"WARNING: Table status is {table_status}, not ACTIVE")
            return False

        return True

    except client.exceptions.ResourceNotFoundException:
        print(f"ERROR: Table {table_name} does not exist")
        return False
    except Exception as e:
        print(f"ERROR: Failed to get table info: {e}")
        return False


def main():
    """Main function"""
    import argparse

    parser = argparse.ArgumentParser(
        description="Clear all products from DynamoDB table"
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Scan and count products only, do not delete",
    )
    parser.add_argument(
        "--confirm",
        action="store_true",
        help="Confirm deletion without interactive prompt",
    )
    args = parser.parse_args()

    # Configuration
    aws_region = os.getenv("AWS_REGION", "us-east-1")
    table_name = os.getenv("GENAI_PRODUCT_CATALOG_TABLE_NAME", "GenAIProductCatalog")

    print(f"Configuration:")
    print(f"  Region: {aws_region}")
    print(f"  Table: {table_name}")
    print(f"  Dry Run: {args.dry_run}")
    print()

    try:
        # Verify table exists and get info
        if not get_table_info(table_name, aws_region):
            return False

        # Initialize DynamoDB
        dynamodb = boto3.resource("dynamodb", region_name=aws_region)
        table = dynamodb.Table(table_name)

        # Scan all products
        products = scan_all_products(table)

        if not products:
            print("✅ Table is already empty")
            return True

        # Confirm deletion if not dry run and not auto-confirmed
        if not args.dry_run and not args.confirm:
            print(
                f"\n⚠️  WARNING: This will delete ALL {len(products)} products from {table_name}"
            )
            print("This action cannot be undone!")

            response = (
                input("Are you sure you want to proceed? (yes/no): ").strip().lower()
            )
            if response not in ["yes", "y"]:
                print("Operation cancelled")
                return False

        # Delete products
        deleted_count = delete_products_batch(table, products, dry_run=args.dry_run)

        if not args.dry_run:
            # Verify table is empty
            if verify_table_empty(table):
                print(
                    f"✅ Successfully cleared {deleted_count} products from {table_name}"
                )
                return True
            else:
                print("❌ Table clearing verification failed")
                return False
        else:
            print(
                f"✅ Dry run complete - found {len(products)} products that would be deleted"
            )
            return True

    except Exception as e:
        print(f"ERROR: {e}")
        return False


if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)
