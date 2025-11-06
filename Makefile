# Intelligent CX Infrastructure Makefile

.PHONY: help setup deploy configure ingest test clean

help: ## Show this help message
	@echo "Intelligent CX Infrastructure Commands:"
	@echo ""
	@grep -E '^[a-zA-Z_-]+:.*?## .*$' $(MAKEFILE_LIST) | sort | awk 'BEGIN {FS = ":.*?## "}; {printf "  \033[36m%-20s\033[0m %s\n", $$1, $$2}'

setup: ## Setup environment and install dependencies
	@echo "🔧 Setting up environment..."
	pyenv activate intelligent-cx-ddb-infra
	pip install -r requirements.txt

validate: ## Validate deployment setup
	@echo "🔍 Validating setup..."
	python scripts/deploy.py --validate-only

deploy: ## Deploy CDK infrastructure
	@echo "🚀 Deploying infrastructure..."
	python scripts/deploy.py

deploy-auto: ## Deploy with auto-approval (no prompts)
	@echo "🚀 Deploying infrastructure (auto-approve)..."
	python scripts/deploy.py --auto-approve

configure: ## Configure Bedrock connector and OpenSearch
	@echo "⚙️ Configuring Bedrock connector..."
	python scripts/setup_bedrock_connector_simple.py

outputs: ## Show stack outputs
	@echo "📋 Getting stack outputs..."
	python scripts/get_stack_outputs.py

demo-config: ## Export demo configuration
	@echo "📋 Exporting demo configuration..."
	python scripts/get_stack_outputs.py --demo-config

ingest: ## Load sample data (products + profiles)
	@echo "📥 Loading sample data..."
	python scripts/ingest_products.py
	python scripts/ingest_user_profiles.py

ingest-products: ## Load product data only
	@echo "📥 Loading product data..."
	python scripts/ingest_products.py

ingest-profiles: ## Load user profiles only
	@echo "📥 Loading user profiles..."
	python scripts/ingest_user_profiles.py

validate-data: ## Validate sample data format
	@echo "🔍 Validating data format..."
	python scripts/ingest_products.py --validate-sample

test-pipeline: ## Test DynamoDB to OpenSearch pipeline
	@echo "🧪 Testing pipeline..."
	python scripts/test_ddb_to_opensearch.py

synth: ## Synthesize CDK template
	@echo "🔨 Synthesizing CDK template..."
	cdk synth

destroy: ## Destroy the infrastructure
	@echo "💥 Destroying infrastructure..."
	cdk destroy

clean: ## Clean generated files and cache
	@echo "🧹 Cleaning generated files..."
	rm -f cdk-outputs.json demo-config.json stack-outputs.json
	rm -rf cdk.out/ scripts/__pycache__/

status: ## Show deployment status
	@echo "📊 Checking deployment status..."
	@aws cloudformation list-stacks --region us-east-1 --stack-status-filter CREATE_COMPLETE UPDATE_COMPLETE --query 'StackSummaries[?contains(StackName, `IntelligentCX`)].{Name:StackName,Status:StackStatus}' --output table

full-setup: setup deploy configure ingest ## Complete setup: deploy, configure, and load data

.DEFAULT_GOAL := help