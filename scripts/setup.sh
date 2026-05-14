#!/bin/bash
set -euo pipefail

echo "=== Setting up AWS IaC Framework ==="

# Check prerequisites
command -v node >/dev/null 2>&1 || { echo "Error: Node.js is required. Install from https://nodejs.org"; exit 1; }
command -v npm >/dev/null 2>&1 || { echo "Error: npm is required"; exit 1; }
command -v pulumi >/dev/null 2>&1 || { echo "Error: Pulumi CLI is required. Run: curl -fsSL https://get.pulumi.com | sh"; exit 1; }
command -v aws >/dev/null 2>&1 || { echo "Error: AWS CLI is required. Install from https://aws.amazon.com/cli/"; exit 1; }

echo "✓ All prerequisites met"

# Install dependencies
echo ""
echo "Installing npm dependencies..."
npm install

# Build TypeScript
echo ""
echo "Compiling TypeScript..."
npm run build

# Configure AWS profile check
echo ""
echo "Checking AWS credentials..."
aws sts get-caller-identity --output json || {
  echo "Warning: AWS credentials not configured. Run 'aws configure' first."
}

echo ""
echo "=== Setup Complete ==="
echo ""
echo "Next steps:"
echo "  1. Run: make bootstrap                    # Create S3 backend + DynamoDB lock table"
echo "  2. Run: pulumi login s3://<your-bucket>   # Login to remote state"
echo "  3. Run: pulumi stack init dev             # Initialize dev stack"
echo "  4. Run: make preview STACK=dev            # Preview infrastructure changes"
echo "  5. Run: make up STACK=dev                 # Deploy infrastructure"
echo ""
echo "Configuration files:"
echo "  - Pulumi.dev.yaml      # Dev environment"
echo "  - Pulumi.staging.yaml  # Staging environment"
echo "  - Pulumi.prod.yaml     # Production environment"
echo "  - src/config.ts        # Typed configuration"
