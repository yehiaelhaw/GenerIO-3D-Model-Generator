EMAIL = ""
PASSWORD = ""

import os
import cv2
import time
import base64
import random
import requests
import uvicorn
from datetime import datetime
from fastapi import FastAPI
from PIL import Image
import numpy as np

# === CONFIGURATION ===
SEED = -1  # random.randint(0, 2**31 - 1)
URL = "https://test-api.generio.ai"

CREDENTIALS = {"email": EMAIL, "password": PASSWORD}
auth_res = requests.post(f"{URL}/users/authentication", json=CREDENTIALS)
TOKEN = auth_res.json()['token']

HEADERS = {
    "Authorization": f"Bearer {TOKEN}",
    "Content-Type": "application/json",
    "x-execution-mode": "automatic"
}

app = FastAPI()
# =====================


# === UTILITY FUNCTIONS ===

def add_timestamp_to_filename(filepath: str) -> str:
    base, ext = os.path.splitext(filepath)
    return f"{base}_{datetime.now().strftime("%Y%m%d_%H%M%S")}{ext}"

def wait_for_model_file(model_id: str, timeout: int = 180, interval: int = 5) -> str:
    elapsed = 0
    while elapsed < timeout:
        try:
            res = requests.get(f"{URL}/assets/{model_id}/files/default", headers=HEADERS)
            res.raise_for_status()
            file_data = res.json()['files']['default']['data']
            if file_data and file_data.startswith("data:"):
                return file_data.split(",")[1]
        except Exception:
            pass
        print(f"[WAIT] Model '{model_id}' is still generating... ({elapsed}/{timeout}s)")
        time.sleep(interval)
        elapsed += interval

    raise TimeoutError(f"[ERROR] Timeout while waiting for model '{model_id}'")

def save_base64_file(encoded_data: str, filepath: str) -> str:
    filepath_with_timestamp = add_timestamp_to_filename(filepath)
    with open(filepath_with_timestamp, "wb") as f:
        f.write(base64.b64decode(encoded_data))
    return filepath_with_timestamp

def image_to_sketch(image_path: str) -> str:
    image = cv2.imread(image_path)
    if image is None:
        raise FileNotFoundError(f"Image not found at path: {image_path}")

    gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
    blurred = cv2.GaussianBlur(gray, (5, 5), 0)
    edges = cv2.Canny(blurred, threshold1=30, threshold2=100)
    sketch = cv2.bitwise_not(edges)

    output_path = os.path.splitext(image_path)[0] + "_sketch.png"
    output_path_with_timestamp = add_timestamp_to_filename(output_path)
    cv2.imwrite(output_path_with_timestamp, sketch)
    return output_path_with_timestamp

def remove_white_border(image_path: str, save_path: str = None) -> Image.Image:
    image = Image.open(image_path).convert("RGBA")
    data = np.array(image)

    r, g, b, a = data[:, :, 0], data[:, :, 1], data[:, :, 2], data[:, :, 3]
    white_mask = (r >= 250) & (g >= 250) & (b >= 250) & (a >= 250)

    non_white_mask = ~white_mask

    coords = np.argwhere(non_white_mask)
    if coords.size == 0:
        raise ValueError("Image appears to be completely white.")

    top_left = coords.min(axis=0)
    bottom_right = coords.max(axis=0) + 1

    cropped_data = data[top_left[0]:bottom_right[0], top_left[1]:bottom_right[1]]
    cropped_image = Image.fromarray(cropped_data, "RGBA")

    if save_path:
        cropped_image.save(save_path)

    return cropped_image
# ==========================


# === PAYLOAD BUILDER FUNCTIONS ===

def build_prompt_payload(prompt: str) -> dict:
    return {
        "app": "3DModelApp",
        "prompt_positive": prompt,
        "seeds": [SEED],
        "quality": "high",
        "keep_ratio": 0.95,
        "geometry_adherence": 7.5,
        "material_adherence": 3,
        "material_active": True,
        "additional": {}
    }

def build_sketch_model_payload(asset_id: str) -> dict:
    return {
        "app": "sketch",
        "assets": [{
            "id": asset_id,
            "file_key": "default",
            "seeds": [SEED]
        }],
        "quality": "high",
        "keep_ratio": 0.95,
        "geometry_adherence": 7.5,
        "material_adherence": 3,
        "material_active": True,
        "additional": {}
    }

def build_sketch_upload_payload(encoded_data: str) -> dict:
    return {
        "app": "sketch",
        "file_key": "default",
        "file_data": f"data:image/png;base64,{encoded_data}",
        "file_details": {},
        "file_process": {
            "mode": "limit",
            "resolution": 1024
        },
        "additional": {},
        "shared": 0
    }

def build_sketch_prompt_payload(prompt: str) -> dict:
    return {
        "app": "sketch",
        "prompt_positive": prompt,
        "seeds": [SEED],
        "resolution": 128,
        "alpha": {"active": False, "fill": {"active": False, "margin": 10}},
        "diffusion": {
            "adherence": 2,
            "denoising": 1,
            "model": "generio-v1-sfw",
            "steps": 6
        },
        "style": "basic",
        "additional": {}
    }
# ==========================


# === CORE MODEL GENERATION FUNCTION ===

def generate_model(endpoint: str, payload: dict, filename_hint: str) -> dict:
    res = requests.post(f"{URL}/{endpoint}", json=payload, headers=HEADERS)
    model_id = res.json()['assets'][0]['id']
    base64_data = wait_for_model_file(model_id)
    file_path = save_base64_file(base64_data, f"{filename_hint}.glb")
    return {"status": "success", "model_id": model_id, "file": file_path}
# ==========================


# === API ROUTES ===

@app.post("/model-from-prompt")
def model_from_prompt(prompt: str):
    payload = build_prompt_payload(prompt)
    return generate_model("models/from-prompt", payload, prompt)

@app.post("/model-from-sketch")
def model_from_sketch(sketch_path: str):
    with open(sketch_path, "rb") as f:
        encoded_data = base64.b64encode(f.read()).decode("utf-8")

    upload_payload = build_sketch_upload_payload(encoded_data)
    upload_res = requests.post(f"{URL}/assets", json=upload_payload, headers=HEADERS)
    asset_id = upload_res.json()['assets'][0]['id']

    model_payload = build_sketch_model_payload(asset_id)
    return generate_model("models/from-assets", model_payload, sketch_path)

@app.post("/sketch-from-prompt")
def sketch_from_prompt(prompt: str):
    image_payload = build_sketch_prompt_payload(prompt)
    res = requests.post(f"{URL}/images/from-prompt", json=image_payload, headers=HEADERS)
    image_id = res.json()['assets'][0]['id']
    base64_data = wait_for_model_file(image_id)

    image_path = save_base64_file(base64_data, f"{prompt}.png")
    clean_image = remove_white_border(image_path)
    image_path = add_timestamp_to_filename(image_path.replace(".png", "_cleaned.png"))
    clean_image.save(image_path)

    sketch_path = image_to_sketch(image_path)
    return {"status": "success", "image_id": image_id, "image_path": image_path, "sketch_path": sketch_path}

@app.post("/model-from-image")
def model_from_image(image_path: str):
    sketch_path = image_to_sketch(f"{image_path}.png")
    response = model_from_sketch(sketch_path)
    return {
        "status": "success",
        "sketch_path": sketch_path,
        "model_id": response["model_id"],
        "file": response["file"]
    }
# ==========================


if __name__ == "__main__":
    uvicorn.run("generio:app", host="127.0.0.1", port=8080, reload=True)