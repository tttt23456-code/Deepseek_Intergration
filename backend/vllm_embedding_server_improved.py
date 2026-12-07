#!/usr/bin/env python3
"""
vLLM Embedding Server for GTE-Qwen-1.5B-instruct
Serves embeddings via OpenAI-compatible API on port 4099
Improved version with proper embedding extraction
"""

import asyncio
import json
import logging
import os
import sys
from typing import List, Dict, Any, Optional, Union
import uvicorn
from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
import numpy as np
import torch
from transformers import AutoTokenizer, AutoModel
from sentence_transformers import SentenceTransformer
import requests

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Pydantic models for OpenAI-compatible API
class EmbeddingRequest(BaseModel):
    input: Union[str, List[str]] = Field(..., description="Input text(s) to embed")
    model: str = Field(default="gte-qwen-1.5b-instruct", description="Model name")
    encoding_format: Optional[str] = Field(default="float", description="Encoding format")
    dimensions: Optional[int] = Field(default=None, description="Dimensions for embedding")
    user: Optional[str] = Field(default=None, description="User identifier")

class EmbeddingResponse(BaseModel):
    object: str = "list"
    data: List[Dict[str, Any]]
    model: str
    usage: Dict[str, int]

class EmbeddingData(BaseModel):
    object: str = "embedding"
    embedding: List[float]
    index: int

class Usage(BaseModel):
    prompt_tokens: int
    total_tokens: int

class ErrorResponse(BaseModel):
    error: Dict[str, Any]

class GTEEmbeddingServer:
    def __init__(self, model_name: str = "local_models/gte-qwen-1.5B-instruct"):
        self.model_name = model_name
        self.model = None
        self.tokenizer = None
        self.embedding_dim = None
        self.device = "cuda" if torch.cuda.is_available() else "cpu"
        
    async def initialize(self):
        """Initialize the GTE model for embeddings"""
        try:
            logger.info(f"Initializing GTE model: {self.model_name}")
            logger.info(f"Using device: {self.device}")
            
            # Load the model and tokenizer
            self.tokenizer = AutoTokenizer.from_pretrained(self.model_name, trust_remote_code=True)
            self.model = AutoModel.from_pretrained(
                self.model_name, 
                trust_remote_code=True,
                torch_dtype=torch.float16 if self.device == "cuda" else torch.float32
            )
            
            # Move model to device
            self.model = self.model.to(self.device)
            self.model.eval()
            
            # Get embedding dimension
            self.embedding_dim = self.model.config.hidden_size
            
            logger.info(f"Model initialized successfully. Embedding dimension: {self.embedding_dim}")
            
        except Exception as e:
            logger.error(f"Failed to initialize model: {e}")
            raise
    
    def _mean_pooling(self, model_output, attention_mask):
        """Mean pooling for sentence embeddings"""
        token_embeddings = model_output[0]
        input_mask_expanded = attention_mask.unsqueeze(-1).expand(token_embeddings.size()).float()
        return torch.sum(token_embeddings * input_mask_expanded, 1) / torch.clamp(input_mask_expanded.sum(1), min=1e-9)
    
    async def get_embeddings(self, texts: List[str]) -> List[List[float]]:
        """Generate embeddings for a list of texts"""
        try:
            embeddings = []
            
            # Process texts in batches for efficiency
            batch_size = 32
            for i in range(0, len(texts), batch_size):
                batch_texts = texts[i:i + batch_size]
                
                # Tokenize the batch
                encoded_input = self.tokenizer(
                    batch_texts,
                    padding=True,
                    truncation=True,
                    max_length=512,
                    return_tensors='pt'
                )
                
                # Move to device
                encoded_input = {k: v.to(self.device) for k, v in encoded_input.items()}
                
                # Generate embeddings
                with torch.no_grad():
                    model_output = self.model(**encoded_input)
                
                # Apply mean pooling
                batch_embeddings = self._mean_pooling(model_output, encoded_input['attention_mask'])
                
                # Normalize embeddings
                batch_embeddings = torch.nn.functional.normalize(batch_embeddings, p=2, dim=1)
                
                # Convert to list
                batch_embeddings_list = batch_embeddings.cpu().numpy().tolist()
                embeddings.extend(batch_embeddings_list)
            
            return embeddings
            
        except Exception as e:
            logger.error(f"Error generating embeddings: {e}")
            raise
    
    def count_tokens(self, text: str) -> int:
        """Count tokens in text"""
        try:
            tokens = self.tokenizer.encode(text)
            return len(tokens)
        except Exception as e:
            logger.error(f"Error counting tokens: {e}")
            return len(text.split())  # Fallback to word count

# Initialize the server
embedding_server = GTEEmbeddingServer()

# Create FastAPI app
app = FastAPI(
    title="GTE Embedding Server",
    description="OpenAI-compatible embedding server using GTE-Qwen-1.5B-instruct",
    version="1.0.0"
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.on_event("startup")
async def startup_event():
    """Initialize the embedding server on startup"""
    await embedding_server.initialize()

@app.get("/")
async def root():
    """Health check endpoint"""
    return {
        "status": "healthy",
        "model": embedding_server.model_name,
        "embedding_dim": embedding_server.embedding_dim,
        "device": embedding_server.device
    }

@app.get("/v1/models")
async def list_models():
    """List available models (OpenAI-compatible)"""
    return {
        "object": "list",
        "data": [
            {
                "id": "gte-qwen-1.5b-instruct",
                "object": "model",
                "created": 1704067200,
                "owned_by": "gte",
                "permission": [],
                "root": "gte-qwen-1.5b-instruct",
                "parent": None
            }
        ]
    }

@app.post("/v1/embeddings", response_model=EmbeddingResponse)
async def create_embeddings(request: EmbeddingRequest):
    """Create embeddings (OpenAI-compatible endpoint)"""
    try:
        # Validate input
        if isinstance(request.input, str):
            texts = [request.input]
        elif isinstance(request.input, list):
            texts = request.input
        else:
            raise HTTPException(status_code=400, detail="Invalid input format")
        
        if not texts:
            raise HTTPException(status_code=400, detail="Empty input")
        
        # Generate embeddings
        embeddings = await embedding_server.get_embeddings(texts)
        
        # Count tokens
        total_tokens = sum(embedding_server.count_tokens(text) for text in texts)
        
        # Format response
        data = []
        for i, (text, embedding) in enumerate(zip(texts, embeddings)):
            data.append({
                "object": "embedding",
                "embedding": embedding,
                "index": i
            })
        
        response = EmbeddingResponse(
            object="list",
            data=data,
            model=request.model,
            usage={
                "prompt_tokens": total_tokens,
                "total_tokens": total_tokens
            }
        )
        
        return response
        
    except Exception as e:
        logger.error(f"Error in create_embeddings: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/health")
async def health_check():
    """Health check endpoint"""
    return {
        "status": "healthy",
        "model": embedding_server.model_name,
        "embedding_dim": embedding_server.embedding_dim,
        "device": embedding_server.device
    }

@app.get("/docs")
async def get_docs():
    """Get API documentation"""
    return {
        "message": "OpenAI-compatible embedding API",
        "endpoints": {
            "POST /v1/embeddings": "Create embeddings",
            "GET /v1/models": "List available models",
            "GET /health": "Health check",
            "GET /docs": "This documentation"
        },
        "example_request": {
            "input": "Hello, world!",
            "model": "gte-qwen-1.5b-instruct"
        }
    }

def main():
    """Main function to run the server"""
    import argparse
    
    parser = argparse.ArgumentParser(description="GTE Embedding Server")
    parser.add_argument("--host", default="0.0.0.0", help="Host to bind to")
    parser.add_argument("--port", type=int, default=4099, help="Port to bind to")
    parser.add_argument("--model", default="BAAI/gte-qwen-1.5B-instruct", help="Model name")
    parser.add_argument("--reload", action="store_true", help="Enable auto-reload")
    
    args = parser.parse_args()
    
    # Update model name if provided
    embedding_server.model_name = args.model
    
    logger.info(f"Starting GTE Embedding Server on {args.host}:{args.port}")
    logger.info(f"Model: {args.model}")
    
    uvicorn.run(
        "vllm_embedding_server_improved:app",
        host=args.host,
        port=args.port,
        reload=args.reload,
        log_level="info"
    )

if __name__ == "__main__":
    main() 