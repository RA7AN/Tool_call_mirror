import os
import requests
from dotenv import load_dotenv
import json
from datetime import datetime

def check_together_models():
    # Load environment variables
    load_dotenv(override=True)
    
    # Get API key
    api_key = os.getenv("TOGETHER_API_KEY")
    if not api_key:
        print("❌ No Together API key found in environment variables")
        print("Please make sure TOGETHER_API_KEY is set in your .env file")
        return
    
    print(f"✅ Found Together API key: {api_key[:8]}...{api_key[-4:]}")
    
    # API endpoints
    models_url = "https://api.together.xyz/v1/models"
    completions_url = "https://api.together.xyz/v1/completions"
    
    # Headers
    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json"
    }
    
    try:
        # First check available models
        print("\nChecking available models...")
        response = requests.get(models_url, headers=headers)
        
        if response.status_code == 200:
            models = response.json()
            
            # Save results to file
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = f"together_models_{timestamp}.json"
            
            with open(filename, 'w') as f:
                json.dump(models, f, indent=2)
            
            print(f"✅ Successfully retrieved models list. Saved to {filename}")
            
            # Print available models
            print("\nAvailable Models:")
            print("-" * 50)
            for model in models:
                name = model.get("name", "Unknown")
                context_length = model.get("context_length", "Unknown")
                print(f"• {name} (Context: {context_length})")
            
            # Try to test the specific model
            print("\nTesting Qwen2.5-VL model access...")
            test_payload = {
                "model": "together/Qwen2.5-VL-72B-Instruct",
                "prompt": "Hello, how are you?",
                "max_tokens": 10
            }
            
            test_response = requests.post(completions_url, headers=headers, json=test_payload)
            
            if test_response.status_code == 200:
                print("✅ Successfully accessed Qwen2.5-VL model")
            else:
                print(f"❌ Error accessing Qwen2.5-VL model: {test_response.status_code}")
                print(f"Response: {test_response.text}")
                
                # Try alternative model ID format
                print("\nTrying alternative model ID format...")
                test_payload["model"] = "Qwen2.5-VL-72B-Instruct"
                test_response = requests.post(completions_url, headers=headers, json=test_payload)
                
                if test_response.status_code == 200:
                    print("✅ Successfully accessed Qwen2.5-VL model with alternative ID format")
                else:
                    print(f"❌ Error with alternative format: {test_response.status_code}")
                    print(f"Response: {test_response.text}")
            
        else:
            print(f"❌ Error fetching models list: {response.status_code}")
            print(f"Response: {response.text}")
            
    except Exception as e:
        print(f"❌ Error occurred: {str(e)}")

if __name__ == "__main__":
    check_together_models() 