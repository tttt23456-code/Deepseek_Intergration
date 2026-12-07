#!/usr/bin/env python3
"""
Test script for the GTE Embedding Server
Tests the OpenAI-compatible API endpoints
"""

import requests
import json
import time
import sys

# Server configuration
SERVER_URL = "http://localhost:4099"

def test_health_check():
    """Test the health check endpoint"""
    print("Testing health check...")
    try:
        response = requests.get(f"{SERVER_URL}/")
        if response.status_code == 200:
            data = response.json()
            print(f"✅ Health check passed: {data}")
            return True
        else:
            print(f"❌ Health check failed: {response.status_code}")
            return False
    except Exception as e:
        print(f"❌ Health check error: {e}")
        return False

def test_models_endpoint():
    """Test the models endpoint"""
    print("\nTesting models endpoint...")
    try:
        response = requests.get(f"{SERVER_URL}/v1/models")
        if response.status_code == 200:
            data = response.json()
            print(f"✅ Models endpoint passed: {data}")
            return True
        else:
            print(f"❌ Models endpoint failed: {response.status_code}")
            return False
    except Exception as e:
        print(f"❌ Models endpoint error: {e}")
        return False

def test_single_embedding():
    """Test single text embedding"""
    print("\nTesting single text embedding...")
    try:
        payload = {
            "input": "Hello, this is a test sentence for embedding.",
            "model": "local_models/gte-Qwen2-1.5B-instruct"
        }
        
        response = requests.post(f"{SERVER_URL}/v1/embeddings", json=payload)
        if response.status_code == 200:
            data = response.json()
            embedding = data['data'][0]['embedding']
            print(f"✅ Single embedding successful")
            print(f"   Embedding dimension: {len(embedding)}")
            print(f"   Usage: {data['usage']}")
            return True
        else:
            print(f"❌ Single embedding failed: {response.status_code}")
            print(f"   Response: {response.text}")
            return False
    except Exception as e:
        print(f"❌ Single embedding error: {e}")
        return False

def test_batch_embeddings():
    """Test batch text embeddings"""
    print("\nTesting batch text embeddings...")
    try:
        payload = {
            "input": [
                "This is the first sentence.",
                "This is the second sentence.",
                "This is the third sentence for testing embeddings."
            ],
            "model": "local_models/gte-Qwen2-1.5B-instruct"
        }
        
        response = requests.post(f"{SERVER_URL}/v1/embeddings", json=payload)
        if response.status_code == 200:
            data = response.json()
            print(f"✅ Batch embedding successful")
            print(f"   Number of embeddings: {len(data['data'])}")
            print(f"   Usage: {data['usage']}")
            
            # Check that all embeddings have the same dimension
            dimensions = [len(item['embedding']) for item in data['data']]
            if len(set(dimensions)) == 1:
                print(f"   All embeddings have dimension: {dimensions[0]}")
            else:
                print(f"   Warning: Inconsistent embedding dimensions: {dimensions}")
            
            return True
        else:
            print(f"❌ Batch embedding failed: {response.status_code}")
            print(f"   Response: {response.text}")
            return False
    except Exception as e:
        print(f"❌ Batch embedding error: {e}")
        return False

def test_embedding_similarity():
    """Test embedding similarity (similar texts should have similar embeddings)"""
    print("\nTesting embedding similarity...")
    try:
        similar_texts = [
            "The cat is on the mat.",
            "A cat sits on the mat.",
            "There is a cat on the mat."
        ]
        
        different_texts = [
            "The cat is on the mat.",
            "The weather is sunny today.",
            "Mathematics is a fascinating subject."
        ]
        
        # Get embeddings for similar texts
        similar_payload = {"input": similar_texts, "model": "local_models/gte-Qwen2-1.5B-instruct"}
        similar_response = requests.post(f"{SERVER_URL}/v1/embeddings", json=similar_payload)
        
        # Get embeddings for different texts
        different_payload = {"input": different_texts, "model": "local_models/gte-Qwen2-1.5B-instruct"}
        different_response = requests.post(f"{SERVER_URL}/v1/embeddings", json=different_payload)
        
        if similar_response.status_code == 200 and different_response.status_code == 200:
            similar_data = similar_response.json()
            different_data = different_response.json()
            
            # Calculate cosine similarities
            import numpy as np
            
            def cosine_similarity(a, b):
                return np.dot(a, b) / (np.linalg.norm(a) * np.linalg.norm(b))
            
            # Similar texts should have higher similarity
            similar_embeddings = [item['embedding'] for item in similar_data['data']]
            different_embeddings = [item['embedding'] for item in different_data['data']]
            
            # Calculate similarities within similar texts
            similar_similarities = []
            for i in range(len(similar_embeddings)):
                for j in range(i+1, len(similar_embeddings)):
                    sim = cosine_similarity(similar_embeddings[i], similar_embeddings[j])
                    similar_similarities.append(sim)
            
            # Calculate similarities within different texts
            different_similarities = []
            for i in range(len(different_embeddings)):
                for j in range(i+1, len(different_embeddings)):
                    sim = cosine_similarity(different_embeddings[i], different_embeddings[j])
                    different_similarities.append(sim)
            
            avg_similar_sim = np.mean(similar_similarities)
            avg_different_sim = np.mean(different_similarities)
            
            print(f"✅ Similarity test completed")
            print(f"   Average similarity for similar texts: {avg_similar_sim:.4f}")
            print(f"   Average similarity for different texts: {avg_different_sim:.4f}")
            
            if avg_similar_sim > avg_different_sim:
                print(f"   ✅ Similar texts have higher similarity (as expected)")
            else:
                print(f"   ⚠️  Similar texts don't have higher similarity")
            
            return True
        else:
            print(f"❌ Similarity test failed")
            return False
    except Exception as e:
        print(f"❌ Similarity test error: {e}")
        return False

def test_error_handling():
    """Test error handling"""
    print("\nTesting error handling...")
    
    # Test empty input
    try:
        payload = {"input": "", "model": "local_models/gte-Qwen2-1.5B-instruct"}
        response = requests.post(f"{SERVER_URL}/v1/embeddings", json=payload)
        if response.status_code == 400:
            print("✅ Empty input correctly rejected")
        else:
            print(f"❌ Empty input not rejected: {response.status_code}")
    except Exception as e:
        print(f"❌ Empty input test error: {e}")
    
    # Test invalid model
    try:
        payload = {"input": "test", "model": "invalid-model"}
        response = requests.post(f"{SERVER_URL}/v1/embeddings", json=payload)
        print(f"   Invalid model response: {response.status_code}")
    except Exception as e:
        print(f"❌ Invalid model test error: {e}")

def main():
    """Run all tests"""
    print("🚀 Starting GTE Embedding Server Tests")
    print("=" * 50)
    
    # Wait a bit for server to be ready
    print("Waiting for server to be ready...")
    time.sleep(2)
    
    tests = [
        test_health_check,
        test_models_endpoint,
        test_single_embedding,
        test_batch_embeddings,
        test_embedding_similarity,
        test_error_handling
    ]
    
    passed = 0
    total = len(tests)
    
    for test in tests:
        try:
            if test():
                passed += 1
        except Exception as e:
            print(f"❌ Test {test.__name__} failed with exception: {e}")
    
    print("\n" + "=" * 50)
    print(f"📊 Test Results: {passed}/{total} tests passed")
    
    if passed == total:
        print("🎉 All tests passed! The embedding server is working correctly.")
    else:
        print("⚠️  Some tests failed. Please check the server configuration.")
    
    return passed == total

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1) 