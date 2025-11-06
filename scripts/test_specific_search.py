#!/usr/bin/env python3
"""
Test specific neural and KNN searches with actual product data
"""


import os

import boto3
import requests
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

AOS_REGION = os.getenv("AWS_REGION", "us-east-1")


def get_stack_outputs():
    """Get OpenSearch endpoint from CloudFormation stack outputs"""
    cf = boto3.client("cloudformation", region_name=AOS_REGION)

    try:
        opensearch_stack = cf.describe_stacks(StackName="IntelligentCXOpenSearchStack")
        for output in opensearch_stack["Stacks"][0]["Outputs"]:
            if output["OutputKey"] == "OpenSearchDomainEndpoint":
                endpoint = output["OutputValue"].replace("https://", "")
                return endpoint
        return None
    except Exception as e:
        print(f"Error getting stack outputs: {e}")
        return None


def get_opensearch_credentials():
    """Get OpenSearch credentials from environment variable"""
    env_password = os.getenv("OPENSEARCH_MASTER_USER_PASSWORD")
    if env_password:
        return {"username": "admin", "password": env_password}
    else:
        print("OPENSEARCH_MASTER_USER_PASSWORD not found in environment")
        return None


def make_request(method, url, admin_user, admin_password, json_data=None):
    """Make HTTP request with basic auth"""
    try:
        auth = (admin_user, admin_password)

        if method.upper() == "POST":
            response = requests.post(
                url,
                auth=auth,
                json=json_data,
                headers={"Content-Type": "application/json"},
                timeout=60,
            )
        else:
            raise ValueError(f"Unsupported method: {method}")

        print(f"{method} {url} - Status: {response.status_code}")

        if response.status_code in [200, 201]:
            try:
                return True, response.json()
            except:
                return True, response.text
        else:
            print(f"Request failed - Status: {response.status_code}")
            print(f"Response: {response.text}")
            return False, response.text

    except Exception as e:
        print(f"Request exception: {e}")
        return False, str(e)


def get_sample_products(opensearch_endpoint, admin_user, admin_password):
    """Get sample products to understand what's in the index"""
    print("📋 Getting sample products...")
    search_url = f"https://{opensearch_endpoint}/genai-products/_search"
    search_query = {
        "size": 5,
        "_source": ["name", "brand", "category"],
        "query": {"match_all": {}},
    }
    success, response = make_request(
        "POST", search_url, admin_user, admin_password, search_query
    )
    if success:
        hits = response.get("hits", {}).get("hits", [])
        print("Sample products in index:")
        for i, hit in enumerate(hits, 1):
            source = hit["_source"]
            print(
                f"  {i}. {source.get('name', 'N/A')} - {source.get('brand', 'N/A')} ({source.get('category', 'N/A')})"
            )
        return hits
    return []


def test_neural_searches(opensearch_endpoint, admin_user, admin_password, model_id):
    """Test various neural search queries"""
    search_url = f"https://{opensearch_endpoint}/genai-products/_search"

    test_queries = [
        "smart TV",
        "television",
        "electronics",
        "Samsung",
        "phone",
        "laptop",
        "headphones",
    ]

    print(f"\n🧠 Testing neural searches...")

    for query_text in test_queries:
        print(f"\n🔍 Searching for: '{query_text}'")
        neural_query = {
            "size": 3,
            "query": {
                "neural": {
                    "embedding": {
                        "query_text": query_text,
                        "model_id": model_id,
                        "k": 3,
                    }
                }
            },
        }
        success, response = make_request(
            "POST", search_url, admin_user, admin_password, neural_query
        )
        if success:
            hits = response.get("hits", {}).get("hits", [])
            if hits:
                print(f"  ✅ Found {len(hits)} results:")
                for i, hit in enumerate(hits, 1):
                    source = hit["_source"]
                    score = hit["_score"]
                    print(f"    {i}. {source.get('name', 'N/A')} (score: {score:.4f})")
            else:
                print(f"  ❌ No results found")
        else:
            print(f"  ❌ Search failed")


def main():
    """Main function to test specific searches"""
    print("🚀 Testing Specific Neural Search Queries...")

    # Get OpenSearch endpoint
    opensearch_endpoint = get_stack_outputs()
    if not opensearch_endpoint:
        print("❌ Failed to get OpenSearch endpoint")
        return False

    # Get credentials
    credentials = get_opensearch_credentials()
    if not credentials:
        print("❌ Failed to get credentials")
        return False

    admin_user = credentials["username"]
    admin_password = credentials["password"]

    # Get sample products to understand the data
    sample_products = get_sample_products(
        opensearch_endpoint, admin_user, admin_password
    )

    # Get model ID
    model_id = "gMmPUJoBvRz8-HXBbvZt"  # From previous test

    # Test neural searches
    test_neural_searches(opensearch_endpoint, admin_user, admin_password, model_id)

    return True


if __name__ == "__main__":
    main()
