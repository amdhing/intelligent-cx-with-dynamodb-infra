#!/usr/bin/env python3
"""
User Profile Data Ingestion Script for GenAI User Profiles
Creates demo user profiles and order history for Erin T and Azam B.
"""

import json
import os
from decimal import Decimal

import boto3
from dotenv import load_dotenv

load_dotenv()


def load_product_details():
    """Load first few products with full details from clean_products_opensearch_ready.jsonl"""
    products = []
    products_file = os.getenv(
        "PRODUCTS_FILE", "data/clean_products_opensearch_ready.jsonl"
    )
    with open(products_file, "r") as f:
        for i, line in enumerate(f):
            if i >= 15:  # Load first 15 products for variety
                break
            product = json.loads(line.strip())
            # Extract key product details for order items
            product_item = {
                "product_id": product["product_id"],
                "name": product["name"],
                "brand": product["brand"],
                "category": product["category"],
                "subcategory": product["subcategory"],
                "price": Decimal(
                    str(product["price"])
                ),  # Convert to Decimal for DynamoDB
            }
            products.append(product_item)
    return products


def calculate_order_total(items):
    """Calculate the total price for a list of items"""
    return sum(item["price"] for item in items)


def create_demo_data():
    """Create demo user profiles with order items from actual products"""
    products = load_product_details()

    # Define orders with full product objects as items
    erin_orders = [
        {
            "order_id": "ORDER#01JYZ9X87XV18RFKXZQ6XD43RQ",
            "status": "processing",
            "items": [products[0], products[1]],  # Full product objects
            "order_date": "2024-06-25T14:30:00",
            "tracking_number": "TRK123456789",
            "shipping_address": "123 Old Street, Anytown, ST 12345",
            "estimated_delivery": "2024-07-02",
        },
        {
            "order_id": "ORDER#01JYZ9X8B8QKNPBNC9AJ0WF0Y0",
            "status": "shipped",
            "items": [products[2], products[3], products[4]],
            "order_date": "2024-06-20T09:15:00",
            "tracking_number": "TRK987654321",
            "shipping_address": "123 Old Street, Anytown, ST 12345",
            "estimated_delivery": "2024-06-28",
        },
        {
            "order_id": "ORDER#01JYZ9X8EG7QY8NYGXR1NEPCYF",
            "status": "delivered",
            "items": [products[0]],
            "order_date": "2024-06-10T16:45:00",
            "tracking_number": "TRK456789123",
            "shipping_address": "123 Old Street, Anytown, ST 12345",
            "estimated_delivery": "2024-06-15",
        },
        {
            "order_id": "ORDER#01JYZ9X8HPDEEFZB82W76AQNJT",
            "status": "delivered",
            "items": [products[5], products[6]],
            "order_date": "2024-05-15T11:20:00",
            "tracking_number": "TRK789123456",
            "shipping_address": "123 Old Street, Anytown, ST 12345",
            "estimated_delivery": "2024-05-22",
        },
    ]

    azam_orders = [
        {
            "order_id": "ORDER#01JYZ9X9A1B2C3D4E5F6G7H8I9J0",
            "status": "processing",
            "items": [products[7], products[8], products[9]],
            "order_date": "2024-06-28T10:00:00",
            "tracking_number": "TRK555666777",
            "shipping_address": "456 Tech Avenue, Silicon Valley, CA 94105",
            "estimated_delivery": "2024-07-05",
        },
        {
            "order_id": "ORDER#01JYZ9X9B2C3D4E5F6G7H8I9J0K1",
            "status": "shipped",
            "items": [products[3], products[4]],
            "order_date": "2024-06-22T15:30:00",
            "tracking_number": "TRK888999000",
            "shipping_address": "456 Tech Avenue, Silicon Valley, CA 94105",
            "estimated_delivery": "2024-06-30",
        },
        {
            "order_id": "ORDER#01JYZ9X9C3D4E5F6G7H8I9J0K1L2",
            "status": "delivered",
            "items": [products[1], products[2]],
            "order_date": "2024-06-15T12:45:00",
            "tracking_number": "TRK111222333",
            "shipping_address": "456 Tech Avenue, Silicon Valley, CA 94105",
            "estimated_delivery": "2024-06-20",
        },
    ]

    # Calculate accurate totals based on actual product prices
    for order in erin_orders:
        order["total"] = calculate_order_total(order["items"])

    for order in azam_orders:
        order["total"] = calculate_order_total(order["items"])

    return [
        {
            "computer_id": "demo-user-12345",
            "profile": {
                "name": "Erin T",
                "email": "erin.t@email.com",
                "address": "123 Old Street, Anytown, ST 12345",
                "phone": "+1-555-0123",
                "address_updated": "2023-01-15T10:30:00",
            },
            "orders": erin_orders,
        },
        {
            "computer_id": "demo-user-67890",
            "profile": {
                "name": "Azam B",
                "email": "azam.b@email.com",
                "address": "456 Tech Avenue, Silicon Valley, CA 94105",
                "phone": "+1-555-0456",
                "address_updated": "2024-05-20T14:15:00",
            },
            "orders": azam_orders,
        },
    ]


def ingest_profiles(dry_run=False):
    """Ingest user profiles into DynamoDB"""
    table_name = os.getenv("GENAI_USER_PROFILES_TABLE_NAME", "GenAIUserProfiles")
    aws_region = os.getenv("AWS_REGION", "us-east-1")

    if dry_run:
        print("DRY RUN - No data written to DynamoDB")
        print("\nData structure preview:")
        demo_data = create_demo_data()

        for user_data in demo_data:
            computer_id = user_data["computer_id"]
            profile = user_data["profile"]
            orders = user_data["orders"]

            print(f"\n=== {profile['name']} Profile ===")
            profile_item = {"PK": computer_id, "SK": "PROFILE", **profile}
            print(f"Profile: {json.dumps(profile_item, indent=2, default=str)}")

            print(f"\n=== {profile['name']} Orders ===")
            for order in orders:
                order_item = {"PK": computer_id, "SK": order["order_id"], **order}
                print(
                    f"Order {order['order_id']}: ${order['total']} ({len(order['items'])} items)"
                )
                print(f"Items: {json.dumps(order['items'], indent=2, default=str)}")
                print("---")

        return True

    # Check if table exists before proceeding
    try:
        dynamodb = boto3.resource("dynamodb", region_name=aws_region)
        table = dynamodb.Table(table_name)
        table.load()  # This will raise an exception if table doesn't exist
    except Exception as e:
        print(f"❌ Cannot access DynamoDB table '{table_name}': {e}")
        print("💡 Make sure to deploy the CDK stack first: cdk deploy")
        return False

    demo_data = create_demo_data()

    for user_data in demo_data:
        computer_id = user_data["computer_id"]
        profile = user_data["profile"]
        orders = user_data["orders"]

        print(f"Creating profile for {profile['name']}")

        # Insert profile
        table.put_item(Item={"PK": computer_id, "SK": "PROFILE", **profile})

        # Insert orders
        for order in orders:
            table.put_item(Item={"PK": computer_id, "SK": order["order_id"], **order})
            print(
                f"   Order {order['order_id']}: ${order['total']} ({len(order['items'])} items)"
            )

        print(f"✅ Created {len(orders)} orders for {profile['name']}")

    return True


if __name__ == "__main__":
    import sys

    dry_run = "--dry-run" in sys.argv

    print("👥 User Profile Data Ingestion")
    print("Creating profiles for Erin T and Azam B")

    try:
        success = ingest_profiles(dry_run)
        if success:
            print("✅ User profiles created successfully!")
        else:
            print("❌ Failed to create user profiles")
            sys.exit(1)
    except Exception as e:
        print(f"ERROR: {e}")
        sys.exit(1)
