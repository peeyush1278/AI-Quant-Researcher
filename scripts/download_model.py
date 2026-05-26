import os
import requests
from tqdm import tqdm
from loguru import logger

def download_model():
    """
    Downloads the Phi-3-mini GGUF model from Hugging Face.
    Size: ~2.3 GB
    """
    model_url = "https://huggingface.co/microsoft/Phi-3-mini-4k-instruct-gguf/resolve/main/Phi-3-mini-4k-instruct-q4.gguf"
    save_path = "./models/phi-3-mini-4k-instruct-q4.gguf"
    
    if os.path.exists(save_path):
        logger.info(f"Model already exists at {save_path}")
        return

    logger.info("Downloading Phi-3-mini (2.3GB). This may take a few minutes...")
    
    response = requests.get(model_url, stream=True)
    total_size = int(response.headers.get('content-length', 0))
    
    os.makedirs("./models", exist_ok=True)
    
    with open(save_path, "wb") as f, tqdm(
        desc=save_path,
        total=total_size,
        unit='iB',
        unit_scale=True,
        unit_divisor=1024,
    ) as bar:
        for data in response.iter_content(chunk_size=1024):
            size = f.write(data)
            bar.update(size)

    logger.info("Download complete!")

if __name__ == "__main__":
    download_model()
