#!/usr/bin/env python3
"""
Test Neural Search and Vector Search in OpenSearch
"""

import json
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
        # Get OpenSearch stack outputs
        opensearch_stack = cf.describe_stacks(StackName="IntelligentCXOpenSearchStack")
        for output in opensearch_stack["Stacks"][0]["Outputs"]:
            if output["OutputKey"] == "OpenSearchDomainEndpoint":
                # Remove https:// prefix if present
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

        if method.upper() == "GET":
            response = requests.get(url, auth=auth, timeout=30)
        elif method.upper() == "PUT":
            response = requests.put(
                url,
                auth=auth,
                json=json_data,
                headers={"Content-Type": "application/json"},
                timeout=60,
            )
        elif method.upper() == "POST":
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


def test_cluster_health(opensearch_endpoint, admin_user, admin_password):
    """Test basic OpenSearch connectivity"""
    print("🔍 Testing OpenSearch cluster health...")
    health_url = f"https://{opensearch_endpoint}/_cluster/health"
    success, response = make_request("GET", health_url, admin_user, admin_password)
    if success:
        print(f"✅ Cluster health: {response.get('status', 'unknown')}")
        return True
    else:
        print("❌ Cluster health check failed")
        return False


def check_cluster_settings(opensearch_endpoint, admin_user, admin_password):
    """Check ML Commons cluster settings"""
    print("\n🔧 Checking ML Commons cluster settings...")
    settings_url = f"https://{opensearch_endpoint}/_cluster/settings"
    success, response = make_request("GET", settings_url, admin_user, admin_password)
    if success:
        persistent = response.get("persistent", {})
        ml_settings = persistent.get("plugins", {}).get("ml_commons", {})
        print(f"ML Commons settings: {json.dumps(ml_settings, indent=2)}")
        return True
    return False


def get_ml_models(opensearch_endpoint, admin_user, admin_password):
    """Get list of ML models"""
    print("\n🤖 Getting ML models...")
    models_url = f"https://{opensearch_endpoint}/_plugins/_ml/models/_search"
    search_query = {"query": {"match_all": {}}, "size": 10}
    success, response = make_request(
        "POST", models_url, admin_user, admin_password, search_query
    )
    if success:
        hits = response.get("hits", {}).get("hits", [])
        print(f"Found {len(hits)} ML models:")
        models = []
        for hit in hits:
            source = hit["_source"]
            model_id = hit["_id"]
            model_name = source.get("name", "Unknown")
            model_state = source.get("model_state", "Unknown")
            print(f"  - ID: {model_id}")
            print(f"    Name: {model_name}")
            print(f"    State: {model_state}")
            models.append({"id": model_id, "name": model_name, "state": model_state})
        return models
    return []


def check_index_data(opensearch_endpoint, admin_user, admin_password):
    """Check if index has data with embeddings"""
    print("\n📊 Checking index data...")
    search_url = f"https://{opensearch_endpoint}/genai-products/_search"
    search_query = {
        "size": 1,
        "_source": ["name", "brand", "embedding"],
        "query": {"match_all": {}},
    }
    success, response = make_request(
        "POST", search_url, admin_user, admin_password, search_query
    )
    if success:
        hits = response.get("hits", {}).get("hits", [])
        total = response.get("hits", {}).get("total", {}).get("value", 0)
        print(f"Total documents in index: {total}")
        if hits:
            doc = hits[0]["_source"]
            print(f"Sample document:")
            print(f"  Name: {doc.get('name', 'N/A')}")
            print(f"  Brand: {doc.get('brand', 'N/A')}")
            has_embedding = "embedding" in doc
            print(f"  Has embedding: {has_embedding}")
            if has_embedding:
                embedding_length = (
                    len(doc["embedding"])
                    if isinstance(doc["embedding"], list)
                    else "N/A"
                )
                print(f"  Embedding dimensions: {embedding_length}")
            return total > 0, has_embedding
    return False, False


def test_neural_search(opensearch_endpoint, admin_user, admin_password, model_id):
    """Test neural search query"""
    print(f"\n🧠 Testing neural search with model ID: {model_id}")
    search_url = f"https://{opensearch_endpoint}/genai-products/_search"
    neural_query = {
        "size": 3,
        "query": {
            "neural": {
                "embedding": {"query_text": "Samsung TV", "model_id": model_id, "k": 3}
            }
        },
    }
    success, response = make_request(
        "POST", search_url, admin_user, admin_password, neural_query
    )
    if success:
        hits = response.get("hits", {}).get("hits", [])
        print(f"✅ Neural search returned {len(hits)} results:")
        for i, hit in enumerate(hits, 1):
            source = hit["_source"]
            score = hit["_score"]
            print(f"  {i}. {source.get('name', 'N/A')} (score: {score:.4f})")
        return True
    else:
        print("❌ Neural search failed")
        return False


def test_knn_search(opensearch_endpoint, admin_user, admin_password):
    """Test KNN search with sample vector"""
    print(f"\n🔢 Testing KNN search...")
    search_url = f"https://{opensearch_endpoint}/genai-products/_search"

    # First get a sample embedding from existing data
    sample_query = {
        "size": 1,
        "_source": ["name", "embedding"],
        "query": {"exists": {"field": "embedding"}},
    }
    success, response = make_request(
        "POST", search_url, admin_user, admin_password, sample_query
    )
    if not success or not response.get("hits", {}).get("hits"):
        print("❌ No documents with embeddings found for KNN test")
        return False

    sample_doc = response["hits"]["hits"][0]["_source"]
    sample_embedding = sample_doc["embedding"]
    sample_name = sample_doc["name"]

    print(f"Using embedding from: {sample_name}")

    # Test KNN search with the sample embedding
    knn_query = {
        "size": 3,
        "query": {"knn": {"embedding": {"vector": sample_embedding, "k": 3}}},
    }
    success, response = make_request(
        "POST", search_url, admin_user, admin_password, knn_query
    )
    if success:
        hits = response.get("hits", {}).get("hits", [])
        print(f"✅ KNN search returned {len(hits)} results:")
        for i, hit in enumerate(hits, 1):
            source = hit["_source"]
            score = hit["_score"]
            print(f"  {i}. {source.get('name', 'N/A')} (score: {score:.4f})")
        return True
    else:
        print("❌ KNN search failed")
        return False


def main():
    """Main function to test neural search setup"""
    print("🚀 Testing Neural Search Setup...")

    # Get OpenSearch endpoint
    opensearch_endpoint = get_stack_outputs()
    if not opensearch_endpoint:
        print("❌ Failed to get OpenSearch endpoint")
        return False
    print(f"✅ OpenSearch endpoint: {opensearch_endpoint}")

    # Get credentials
    credentials = get_opensearch_credentials()
    if not credentials:
        print("❌ Failed to get credentials")
        return False

    admin_user = credentials["username"]
    admin_password = credentials["password"]

    # Test basic connectivity
    if not test_cluster_health(opensearch_endpoint, admin_user, admin_password):
        return False

    # Check cluster settings
    check_cluster_settings(opensearch_endpoint, admin_user, admin_password)

    # Get ML models
    models = get_ml_models(opensearch_endpoint, admin_user, admin_password)

    # Check index data
    has_data, has_embeddings = check_index_data(
        opensearch_endpoint, admin_user, admin_password
    )
    if not has_data:
        print("❌ No data found in index. Run ingestion first.")
        return False
    if not has_embeddings:
        print("❌ No embeddings found in documents. Check ingestion pipeline.")
        return False

    # Test KNN search (should always work if embeddings exist)
    knn_success = test_knn_search(opensearch_endpoint, admin_user, admin_password)

    # Test neural search if we have models
    neural_success = False
    if models:
        # Try to find a Bedrock model
        bedrock_model = None
        for model in models:
            if "bedrock" in model["name"].lower() or "titan" in model["name"].lower():
                if model["state"] == "DEPLOYED":
                    bedrock_model = model
                    break

        if bedrock_model:
            neural_success = test_neural_search(
                opensearch_endpoint, admin_user, admin_password, bedrock_model["id"]
            )
        else:
            print("⚠️  No deployed Bedrock model found for neural search")
    else:
        print("⚠️  No ML models found")

    # Summary
    print(f"\n📋 Test Summary:")
    print(f"  Cluster Health: ✅")
    print(f"  Index Data: ✅ ({has_data})")
    print(f"  Embeddings: ✅ ({has_embeddings})")
    print(f"  KNN Search: {'✅' if knn_success else '❌'}")
    print(f"  Neural Search: {'✅' if neural_success else '❌'}")

    if knn_success:
        print("\n🎉 Vector search is working! You can use KNN queries.")
    if neural_success:
        print("🎉 Neural search is working! You can use neural queries.")

    return knn_success or neural_success


if __name__ == "__main__":
    main()
