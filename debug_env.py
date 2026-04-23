from dotenv import load_dotenv
import os
load_dotenv()
key = os.getenv("OPENAI_API_KEY")
if key:
    print(f"Key loaded successfully: {key[:10]}...")
else:
    print("Key NOT loaded.")
