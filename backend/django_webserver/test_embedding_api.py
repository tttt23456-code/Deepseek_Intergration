import requests
import json

# API base URL
BASE_URL = "http://localhost:4098"

def test_health_check():
    """Test the health check endpoint"""
    print("Testing health check...")
    response = requests.get(f"{BASE_URL}/health")
    print(f"Status: {response.status_code}")
    print(f"Response: {response.json()}")
    print()

def test_embed_single_text():
    """Test embedding a single text"""
    print("Testing single text embedding...")
    
    # Test data
    data = {
        "text": "This is a sample text for embedding.",
        "embedding_type": "documents"
    }
    
    response = requests.post(f"{BASE_URL}/embed_single", json=data)
    print(f"Status: {response.status_code}")
    
    if response.status_code == 200:
        result = response.json()
        print(f"Embedding dimension: {result['embedding_dimension']}")
        print(f"First 5 values: {result['embedding'][:5]}")
    else:
        print(f"Error: {response.json()}")
    print()

def test_embed_multiple_texts():
    """Test embedding multiple texts"""
    print("Testing multiple texts embedding...")
    
    # Test data
    data = {
        "texts": [
            "This is the first text for embedding.",
            "This is the second text for embedding.",
            "This is the third text for embedding."
        ],
        "embedding_type": "documents"
    }
    
    response = requests.post(f"{BASE_URL}/embed", json=data)
    print(f"Status: {response.status_code}")
    
    if response.status_code == 200:
        result = response.json()
        print(f"Text count: {result['text_count']}")
        print(f"Embedding dimension: {result['embedding_dimension']}")
        print(f"Number of embeddings: {len(result['embeddings'])}")
        print(f"First embedding first 5 values: {result['embeddings'][0][:5]}")
    else:
        print(f"Error: {response.json()}")
    print()

def test_query_embedding():
    """Test query embedding"""
    print("Testing query embedding...")
    
    # Test data
    data = {
        "texts": [
            "What is machine learning?",
            "How does deep learning work?",
            "Explain artificial intelligence"
        ],
        "embedding_type": "query"
    }
    
    response = requests.post(f"{BASE_URL}/embed", json=data)
    print(f"Status: {response.status_code}")
    
    if response.status_code == 200:
        result = response.json()
        print(f"Query count: {result['text_count']}")
        print(f"Embedding dimension: {result['embedding_dimension']}")
        print(f"Number of embeddings: {len(result['embeddings'])}")
        print(f"First query embedding first 5 values: {result['embeddings'][0][:5]}")
    else:
        print(f"Error: {response.json()}")
    print()

def test_config():
    """Test configuration endpoints"""
    print("Testing configuration...")
    
    # Get current config
    response = requests.get(f"{BASE_URL}/config")
    print(f"Get config status: {response.status_code}")
    if response.status_code == 200:
        print(f"Current config: {response.json()}")
    print()

def test_error_cases():
    """Test error cases"""
    print("Testing error cases...")
    
    # Test with no data
    response = requests.post(f"{BASE_URL}/embed", json={})
    print(f"No data status: {response.status_code}")
    print(f"Error: {response.json()}")
    
    # Test with empty texts
    response = requests.post(f"{BASE_URL}/embed", json={"texts": []})
    print(f"Empty texts status: {response.status_code}")
    print(f"Error: {response.json()}")
    
    # Test with invalid text type
    response = requests.post(f"{BASE_URL}/embed", json={"texts": [123, "valid text"]})
    print(f"Invalid text type status: {response.status_code}")
    print(f"Error: {response.json()}")
    print()

if __name__ == "__main__":
    print("Testing Embedding API")
    print("=" * 50)
    
    try:
        # Run all tests
        test_health_check()
        test_embed_single_text()
        test_embed_multiple_texts()
        test_query_embedding()
        test_config()
        test_error_cases()
        
        print("All tests completed!")
        
    except requests.exceptions.ConnectionError:
        print("Error: Could not connect to the API. Make sure the Flask server is running on localhost:5000")
    except Exception as e:
        print(f"Error during testing: {e}") 