#!/usr/bin/env python3
"""
Simplified script to set up OpenSearch Bedrock connector using HTTP basic auth consistently
"""

import json
import os
import time

import boto3
import requests
from dotenv import load_dotenv
from requests_aws4auth import AWS4Auth

# Load environment variables
load_dotenv()

# Configuration - Get from deployed infrastructure
AOS_REGION = os.getenv("AWS_REGION", "us-east-1")
AOS_INDEX_NAME = "genai-products"
BEDROCK_REGION = os.getenv("BEDROCK_REGION", "us-east-1")


def get_stack_outputs():
    """Get role ARNs and OpenSearch endpoint from CloudFormation stack outputs"""
    cf = boto3.client("cloudformation", region_name=AOS_REGION)

    outputs = {}

    try:
        # Get core stack outputs
        core_stack = cf.describe_stacks(StackName="IntelligentCXCoreStack")
        for output in core_stack["Stacks"][0]["Outputs"]:
            if output["OutputKey"] == "BedrockRoleArn":
                outputs["bedrock_role"] = output["OutputValue"]
            elif output["OutputKey"] == "LambdaRoleArn":
                outputs["lambda_role"] = output["OutputValue"]
            elif output["OutputKey"] == "PipelineRoleArn":
                outputs["pipeline_role"] = output["OutputValue"]

        # Get OpenSearch stack outputs
        opensearch_stack = cf.describe_stacks(StackName="IntelligentCXOpenSearchStack")
        for output in opensearch_stack["Stacks"][0]["Outputs"]:
            if output["OutputKey"] == "OpenSearchDomainEndpoint":
                # Remove https:// prefix if present
                endpoint = output["OutputValue"].replace("https://", "")
                outputs["opensearch_endpoint"] = endpoint

        return outputs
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


def get_aws_auth():
    """Get AWS IAM authentication for API calls"""
    credentials = boto3.Session().get_credentials()
    aws_auth = AWS4Auth(
        credentials.access_key,
        credentials.secret_key,
        AOS_REGION,
        "es",
        session_token=credentials.token,
    )
    return aws_auth


def make_request(
    method, url, admin_user, admin_password, json_data=None, use_iam_auth=False
):
    """Make HTTP request with consistent error handling"""
    try:
        # Choose authentication method
        if use_iam_auth:
            auth = get_aws_auth()
        else:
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
        elif method.upper() == "DELETE":
            response = requests.delete(url, auth=auth, timeout=30)
        else:
            raise ValueError(f"Unsupported method: {method}")

        auth_type = "IAM" if use_iam_auth else "Basic"
        print(f"{method} {url} ({auth_type} auth) - Status: {response.status_code}")

        if response.status_code in [200, 201]:
            try:
                return True, response.json()
            except:
                return True, response.text
        else:
            print(f"Request failed - Status: {response.status_code}")
            print(f"Response: {response.text}")
            try:
                error_data = response.json()
                print(f"Error details: {json.dumps(error_data, indent=2)}")
            except:
                pass
            return False, response.text

    except Exception as e:
        print(f"Request exception: {e}")
        return False, str(e)


def get_current_iam_user():
    """Get the current IAM user ARN"""
    try:
        sts = boto3.client("sts", region_name=AOS_REGION)
        identity = sts.get_caller_identity()
        return identity["Arn"]
    except Exception as e:
        print(f"Error getting current IAM user: {e}")
        return None


def main():
    """Main function to set up the Bedrock connector"""
    print("🚀 Starting OpenSearch Bedrock connector setup...")

    # Get current IAM user
    print("👤 Getting current IAM user...")
    current_user_arn = get_current_iam_user()
    if not current_user_arn:
        print("❌ Failed to get current IAM user")
        return False
    print(f"✅ Current IAM user: {current_user_arn}")

    # Get stack outputs (role ARNs and OpenSearch endpoint)
    print("\n📋 Getting outputs from CloudFormation stacks...")
    stack_outputs = get_stack_outputs()
    if not stack_outputs or "opensearch_endpoint" not in stack_outputs:
        print("❌ Failed to get required stack outputs")
        return False

    # Extract values
    AOS_HOST = stack_outputs["opensearch_endpoint"]
    role_arns = {k: v for k, v in stack_outputs.items() if k.endswith("_role")}

    print("✅ Got stack outputs:")
    print(f"  OpenSearch endpoint: {AOS_HOST}")
    for role_name, role_arn in role_arns.items():
        print(f"  {role_name}: {role_arn}")

    # Get credentials
    print("\n🔐 Getting OpenSearch credentials...")
    credentials = get_opensearch_credentials()
    if not credentials:
        print("❌ Failed to get credentials")
        return False

    admin_user = credentials["username"]
    admin_password = credentials["password"]
    print(f"✅ Got credentials for user: {admin_user}")

    # Test connectivity with username/password auth first
    print(f"\n🔍 Testing OpenSearch connectivity with username/password auth...")
    health_url = f"https://{AOS_HOST}/_cluster/health"
    success, response = make_request(
        "GET", health_url, admin_user, admin_password, use_iam_auth=False
    )
    if not success:
        print("❌ OpenSearch connectivity test failed")
        return False
    print(
        f"✅ OpenSearch connectivity test passed - Cluster status: {response.get('status', 'unknown')}"
    )

    # Attach roles to admin user for all_access (including your IAM user for dashboard access)
    print(f"\n👤 Attaching IAM roles to admin user (all_access)...")
    role_mapping_url = (
        f"https://{AOS_HOST}/_plugins/_security/api/rolesmapping/all_access"
    )
    role_mapping_payload = {
        "hosts": [],
        "users": [admin_user],  # Admin user for username/password auth
        "backend_roles": [
            role_arns["lambda_role"],
            role_arns["pipeline_role"],
            current_user_arn,  # Your IAM user for dashboard access
        ],
    }

    success, response = make_request(
        "PUT", role_mapping_url, admin_user, admin_password, role_mapping_payload
    )
    if not success:
        print("❌ Failed to attach roles to admin user (all_access)")
        return False
    print("✅ Successfully attached roles to admin user (all_access)")

    # Also attach to ml_full_access for ML operations
    print(f"\n🤖 Attaching admin user to ml_full_access role...")
    ml_role_mapping_url = (
        f"https://{AOS_HOST}/_plugins/_security/api/rolesmapping/ml_full_access"
    )
    ml_role_mapping_payload = {
        "hosts": [],
        "users": [admin_user, current_user_arn],  # Include both admin user and IAM user
        "backend_roles": [],
    }

    success, response = make_request(
        "PUT", ml_role_mapping_url, admin_user, admin_password, ml_role_mapping_payload
    )
    if not success:
        print("❌ Failed to attach admin user to ml_full_access")
        return False
    print("✅ Successfully attached admin user to ml_full_access")

    # Test IAM auth now that permissions are set up
    print(f"\n🔍 Testing OpenSearch connectivity with IAM auth after role mapping...")
    success, response = make_request(
        "GET", health_url, admin_user, admin_password, use_iam_auth=True
    )
    if success:
        print(
            f"✅ IAM auth test passed - Cluster status: {response.get('status', 'unknown')}"
        )
    else:
        print("⚠️  IAM auth test failed, but continuing with username/password auth")

    # Map current IAM user to ml_full_access role for ML operations
    print(f"\n🤖 Mapping current IAM user to ml_full_access role...")
    iam_ml_mapping_payload = {
        "hosts": [],
        "users": [current_user_arn],  # Map the current IAM user
        "backend_roles": [],
    }

    success, response = make_request(
        "PUT", ml_role_mapping_url, admin_user, admin_password, iam_ml_mapping_payload
    )
    if not success:
        print("❌ Failed to map IAM user to ml_full_access")
        return False
    print("✅ Successfully mapped IAM user to ml_full_access")

    # Create Bedrock connector
    print(f"\n🔗 Creating Bedrock connector...")
    connector_url = f"https://{AOS_HOST}/_plugins/_ml/connectors/_create"
    connector_payload = {
        "name": "Bedrock Titan V2 embeddings",
        "description": "Connector for Amazon Bedrock Titan V2 embeddings model",
        "version": 1,
        "protocol": "aws_sigv4",
        "credential": {"roleArn": role_arns["bedrock_role"]},
        "parameters": {"region": BEDROCK_REGION, "service_name": "bedrock"},
        "actions": [
            {
                "action_type": "predict",
                "method": "POST",
                "headers": {
                    "content-type": "application/json",
                    "x-amz-content-sha256": "required",
                },
                "url": f"https://bedrock-runtime.{BEDROCK_REGION}.amazonaws.com/model/amazon.titan-embed-text-v2:0/invoke",
                "request_body": '{ "inputText": "${parameters.inputText}", "dimensions": 1024, "normalize": true }',
                "pre_process_function": '\n    StringBuilder builder = new StringBuilder();\n    builder.append("\\"");\n    String first = params.text_docs[0];\n    builder.append(first);\n    builder.append("\\"");\n    def parameters = "{" +"\\"inputText\\":" + builder + ", \\"dimensions\\": 1024, \\"normalize\\": true}";\n    return  "{" +"\\"parameters\\":" + parameters + "}";',
                "post_process_function": '\n      def name = "sentence_embedding";\n      def dataType = "FLOAT32";\n      if (params.embedding == null || params.embedding.length == 0) {\n        return params.message;\n      }\n      def shape = [params.embedding.length];\n      def json = "{" +\n                 "\\"name\\":\\"" + name + "\\"," +\n                 "\\"data_type\\":\\"" + dataType + "\\"," +\n                 "\\"shape\\":" + shape + "," +\n                 "\\"data\\":" + params.embedding +\n                 "}";\n      return json;\n    ',
            }
        ],
    }

    success, response = make_request(
        "POST",
        connector_url,
        admin_user,
        admin_password,
        connector_payload,
        use_iam_auth=True,
    )
    if not success:
        print("❌ Failed to create Bedrock connector")
        return False

    connector_id = response["connector_id"]
    print(f"✅ Created Bedrock connector: {connector_id}")

    # Register model
    print(f"\n📝 Registering Bedrock model...")
    model_url = f"https://{AOS_HOST}/_plugins/_ml/models/_register"
    model_payload = {
        "name": "Bedrock Titan V2 embeddings model",
        "function_name": "remote",
        "description": "Amazon Bedrock Titan V2 embeddings model for vector search",
        "connector_id": connector_id,
    }

    success, response = make_request(
        "POST", model_url, admin_user, admin_password, model_payload, use_iam_auth=True
    )
    if not success:
        print("❌ Failed to register Bedrock model")
        return False

    model_id = response["model_id"]
    print(f"✅ Registered model: {model_id}")

    # Deploy model
    print(f"\n🚀 Deploying model...")
    deploy_url = f"https://{AOS_HOST}/_plugins/_ml/models/{model_id}/_deploy"
    success, response = make_request(
        "POST", deploy_url, admin_user, admin_password, use_iam_auth=True
    )
    if not success:
        print("❌ Failed to deploy model")
        return False

    deploy_status = response.get("status", "unknown")
    print(f"✅ Model deployed with status: {deploy_status}")

    # Skip direct Bedrock connection test - will test via ingestion pipeline
    print(f"\n⏭️  Skipping direct Bedrock test - will test via ingestion pipeline...")

    # Create ingestion pipeline
    print(f"\n⚙️  Creating ingestion pipeline...")
    pipeline_url = (
        f"https://{AOS_HOST}/_ingest/pipeline/bedrock-embeddings-ingest-pipeline"
    )
    pipeline_payload = {
        "description": "Ingestion pipeline - Extract embeddings using Amazon Bedrock Titan V2",
        "processors": [
            {
                "text_embedding": {
                    "model_id": model_id,
                    "field_map": {"description": "embedding"},
                }
            }
        ],
    }

    success, response = make_request(
        "PUT",
        pipeline_url,
        admin_user,
        admin_password,
        pipeline_payload,
        use_iam_auth=False,
    )
    if not success:
        print("❌ Failed to create ingestion pipeline")
        return False
    print("✅ Created ingestion pipeline")

    # Update existing index with pipeline
    print(f"\n📊 Updating index settings with pipeline...")
    index_url = f"https://{AOS_HOST}/{AOS_INDEX_NAME}"
    settings_url = f"https://{AOS_HOST}/{AOS_INDEX_NAME}/_settings"

    settings_payload = {
        "index": {"default_pipeline": "bedrock-embeddings-ingest-pipeline"}
    }

    success, response = make_request(
        "PUT",
        settings_url,
        admin_user,
        admin_password,
        settings_payload,
        use_iam_auth=False,
    )
    if success:
        print(f"✅ Updated index settings with pipeline: {AOS_INDEX_NAME}")
    else:
        print(f"⚠️  Could not update index settings, but continuing...")

    # Create test document
    print(f"\n📄 Creating test document...")
    doc_url = f"https://{AOS_HOST}/{AOS_INDEX_NAME}/_doc/test-product-1"
    doc_payload = {
        "PK": "PRODUCT#test-001",
        "name": "Test Smart TV",
        "brand": "TestBrand",
        "description": "This is a high-quality 4K smart TV with excellent picture quality and smart features for streaming",
        "category": "Electronics",
        "subcategory": "Televisions",
        "price": 599.99,
        "tags": ["4K", "Smart TV", "HDR"],
        "specifications": {"Screen Size": "55 inches", "Resolution": "3840 x 2160"},
        "availability": "in_stock",
        "reviews": {
            "average_rating": 4.5,
            "total_reviews": 128,
            "recent_review": "Great picture quality",
        },
        "created_at": "2024-11-04T12:30:00Z",
    }

    success, response = make_request(
        "PUT", doc_url, admin_user, admin_password, doc_payload, use_iam_auth=False
    )
    if not success:
        print("❌ Failed to create test document")
        return False
    print("✅ Created test document")

    # Wait and check if embedding was generated
    print("⏳ Waiting for embedding generation...")
    time.sleep(10)

    success, response = make_request(
        "GET", doc_url, admin_user, admin_password, use_iam_auth=False
    )
    if success and "embedding" in response.get("_source", {}):
        embedding_dims = len(response["_source"]["embedding"])
        print(f"🎉 Embedding automatically generated! Dimensions: {embedding_dims}")
    else:
        print("⚠️  Document created but no embedding found yet")

    print(f"\n🎉 OpenSearch Bedrock connector setup completed successfully!")
    print(f"\nSummary:")
    print(f"  - Connector ID: {connector_id}")
    print(f"  - Model ID: {model_id}")
    print(f"  - Index: {AOS_INDEX_NAME}")
    print(f"  - Pipeline: bedrock-embeddings-ingest-pipeline")

    return True


if __name__ == "__main__":
    main()
