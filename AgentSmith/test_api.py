import os
from dotenv import load_dotenv
import googlemaps

# Load environment variables
load_dotenv()

# Get API key
api_key = os.getenv("GOOGLE_PLACES_API_KEY")
print(f"API Key present: {bool(api_key)}")
print(f"API Key length: {len(api_key) if api_key else 0}")

if api_key:
    try:
        # Initialize client
        gmaps = googlemaps.Client(key=api_key)
        
        # Test basic search
        result = gmaps.places(query="restaurants in Boston")
        
        if result.get('results'):
            print(f"✅ API working! Found {len(result['results'])} results")
            print(f"First result: {result['results'][0]['name']}")
        else:
            print("❌ No results returned")
            
    except Exception as e:
        print(f"❌ Error: {e}")
else:
    print("❌ No API key found in environment")