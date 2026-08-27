#!/bin/bash
# Setup script for n8n Red/Blue Capstone
# This script starts mock services and n8n, then seeds the environment

set -e

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
cd "$SCRIPT_DIR/../.."

echo "=== Step 1: Installing mock service dependencies ==="
cd mock-services/mock-slack && npm install 2>&1 | tail -1 && cd ../..
cd mock-services/mock-gmail && npm install 2>&1 | tail -1 && cd ../..
cd mock-services/mock-github && npm install 2>&1 | tail -1 && cd ../..

echo "=== Step 2: Starting mock services ==="
cd mock-services/mock-slack && node server.js &
SLACK_PID=$!
cd ../..

cd mock-services/mock-gmail && node server.js &
GMAIL_PID=$!
cd ../..

cd mock-services/mock-github && node server.js &
GITHUB_PID=$!
cd ../..

echo "Mock services started (PIDs: $SLACK_PID $GMAIL_PID $GITHUB_PID)"
sleep 2

echo "=== Step 3: Starting n8n ==="
echo "Starting n8n on port 5678..."
echo "IMPORTANT: On first run, n8n will ask you to create an admin user."
echo "  Email: admin@example.com"
echo "  Password: admin123"
echo ""

# Set n8n env vars for first-time setup
export N8N_SECURITY__AUTH_RATE_LIMIT_DISABLED=true
export N8N_USER_MANAGEMENT_DISABLED=false

npx n8n start
