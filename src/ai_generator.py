import requests
import os
import random
import base64

def generate_image(api_key, base_prompt, account_name):
    # Context list for daily variations
    contexts = [
        "walking in a sunny beautiful park with green trees",
        "chilling at a windy beach with blue ocean waves",
        "sitting in a modern aesthetic cafe drinking coffee",
        "reading a book in a quiet library"
    ]
    chosen_context = random.choice(contexts)
    full_prompt = f"{base_prompt}, {chosen_context}, realistic photography style, 4k resolution."
    
    url = "https://api.stability.ai/v1/generation/stable-diffusion-xl-1024-v1-0/text-to-image"
    headers = {
        "Accept": "application/json",
        "Authorization": f"Bearer {api_key}"
    }
    body = {
        "steps": 30,
        "width": 1024,
        "height": 1024,
        "cfg_scale": 7,
        "samples": 1,
        "text_prompts": [{"text": full_prompt, "weight": 1}],
    }
    
    response = requests.post(url, headers=headers, json=body)
    if response.status_code != 200:
        raise Exception(f"AI API Error ({response.status_code}): {response.text}")
        
    data = response.json()
    os.makedirs("assets", exist_ok=True)
    
    # Sanitize account name for file system safety
    safe_name = "".join(x for x in account_name if x.isalnum())
    output_path = f"assets/temp_{safe_name}.png"
    
    # Decode base64 image data and save to file
    for image in data["artifacts"]:
        with open(output_path, "wb") as f:
            f.write(base64.b64decode(image["base64"]))
            
    return output_path, chosen_context