#!/bin/bash

# GTE Embedding Server Startup Script
# This script starts the GTE-Qwen-1.5B-instruct embedding server on port 4099

echo "🚀 Starting GTE Embedding Server..."
echo "Model: BAAI/gte-qwen-1.5B-instruct"
echo "Port: 4099"
echo "OpenAI-compatible API"
echo ""

# Check if Python is available
if ! command -v python3 &> /dev/null; then
    echo "❌ Python3 is not installed or not in PATH"
    exit 1
fi

# Check if required packages are installed
echo "📦 Checking dependencies..."
python3 -c "import torch, transformers, fastapi, uvicorn" 2>/dev/null
if [ $? -ne 0 ]; then
    echo "❌ Missing required packages. Please install:"
    echo "   pip install torch transformers fastapi uvicorn"
    exit 1
fi

# Check if CUDA is available
python3 -c "import torch; print('CUDA available:', torch.cuda.is_available())"

echo ""
echo "🔧 Starting server..."
echo "   - Host: 0.0.0.0"
echo "   - Port: 4099"
echo "   - Model: gte-qwen-1.5B-instruct"
echo ""
echo "📖 API Documentation will be available at:"
echo "   - http://localhost:4099/docs"
echo ""
echo "🧪 Test the server with:"
echo "   vllm serve and with the following options: --port 4099 --trust-remote-code --task embed"
echo ""

# Start the server
#python3 vllm_embedding_server.py --host 0.0.0.0 --port 4099
vllm serve ./local_models/gte-Qwen2-1.5B-instruct  --port 4099 --trust-remote-code --task embed --max_num_batched_tokens 32768
