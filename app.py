import numpy as np
import streamlit as st
import requests
import os
import base64
from streamlit_drawable_canvas import st_canvas
from PIL import Image
from datetime import datetime

# --- CONFIG ---
BACKEND_URL = "http://127.0.0.1:8080"
st.set_page_config(page_title="3D Model Generator", layout="wide")
st.title("🧱 Generio 3D Model Generator")

# --- Helper Functions ---
def display_3d_model(file_path: str):
    with open(file_path, "rb") as f:
        glb_bytes = f.read()
    glb_b64 = base64.b64encode(glb_bytes).decode()
    glb_uri = f"data:model/gltf-binary;base64,{glb_b64}"

    st.components.v1.html(f"""
        <script type="module" src="https://unpkg.com/@google/model-viewer/dist/model-viewer.min.js"></script>
        <model-viewer 
            src="{glb_uri}"
            alt="3D model"
            auto-rotate 
            camera-controls 
            style="width: 100%; height: 500px;">
        </model-viewer>
    """, height=500)

def generate_model_from_backend(endpoint: str, params: dict):
    try:
        response = requests.post(f"{BACKEND_URL}/{endpoint}", params=params)
        response.raise_for_status()
        return response.json()
    except requests.RequestException as e:
        st.error(f"Request failed: {e}")
        return None

def save_canvas_image(canvas_data, name_prefix="sketch"):
    filename = f"{name_prefix}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.png"
    img = Image.fromarray(canvas_data.astype("uint8"), mode="RGBA")
    img.save(filename)
    return filename

def display_and_download_file(file_path: str, label: str = "3D Model"):
    if os.path.exists(file_path):
        st.success(f"{label} ready!")
        display_3d_model(file_path)
        with open(file_path, "rb") as f:
            st.download_button(f"Download {label} (.glb) file", f, file_name=os.path.basename(file_path))
    else:
        st.error(f"{label} generation failed or file not found.")

def get_drawing_controls(default_width=3):
    stroke_width = st.sidebar.slider("Stroke width", 1, 50, default_width)
    stroke_color = st.sidebar.color_picker("Stroke color", "#000000")
    drawing_mode = st.sidebar.selectbox("Drawing tool", ("freedraw", "line", "rect", "circle", "transform", "polygon"))
    return stroke_width, stroke_color, drawing_mode

# --- PAGE SELECTOR ---
page = st.radio("Choose Mode", [
    "🎨 Generate Model from Prompt",
    "✍️ Generate Model from Sketch",
    "🖼️ Generate Sketch from Prompt",
    "️📷 Generate Model from Image (with sketch refinement)"
], horizontal=True)

# --- PAGE LOGIC ---
if page == "🎨 Generate Model from Prompt":
    st.header("🎨 Generate Model from Prompt")
    prompt = st.text_input("Enter your prompt", placeholder="e.g., A futuristic car")

    if st.button("Generate 3D Model from Prompt"):
        if not prompt:
            st.warning("Please enter a prompt.")
        else:
            with st.spinner("Generating 3D model..."):
                result = generate_model_from_backend("model-from-prompt", {"prompt": prompt})
                if result:
                    display_and_download_file(result["file"])

elif page == "✍️ Generate Model from Sketch":
    st.header("✍️ Generate Model from Sketch")
    stroke_width, stroke_color, drawing_mode = get_drawing_controls()

    canvas_result = st_canvas(
        fill_color="rgba(255, 255, 255, 0)",
        stroke_width=stroke_width,
        stroke_color=stroke_color,
        background_color="#ffffff",
        update_streamlit=True,
        height=400,
        width=600,
        drawing_mode=drawing_mode,
        key="canvas",
    )

    if st.button("🎯 Generate 3D Model from Sketch"):
        if canvas_result.image_data is not None:
            with st.spinner("Saving sketch and sending to backend..."):
                sketch_path = save_canvas_image(canvas_result.image_data)
                result = generate_model_from_backend("model-from-sketch", {"sketch_path": sketch_path})
                if result:
                    display_and_download_file(result["file"])
        else:
            st.warning("Please draw something on the canvas.")

elif page == "🖼️ Generate Sketch from Prompt":
    st.header("🖼️ Generate Sketch from Prompt")
    prompt = st.text_input("Enter a prompt to generate a sketch", placeholder="e.g., A medieval sword")

    if st.button("🖼️ Generate Sketch from Prompt"):
        if not prompt:
            st.warning("Please enter a prompt.")
        else:
            with st.spinner("Generating sketch..."):
                result = generate_model_from_backend("sketch-from-prompt", {"prompt": prompt})
                if result:
                    sketch_path = result["sketch_path"]
                    if os.path.exists(sketch_path):
                        st.success("Sketch generated successfully!")
                        st.image(sketch_path, caption="Generated Sketch", width=1000)
                        with open(sketch_path, "rb") as f:
                            st.download_button("Download Sketch", f, file_name=os.path.basename(sketch_path))
                    else:
                        st.error("Sketch generation failed or file not found.")

elif page == "️📷 Generate Model from Image (with sketch refinement)":
    st.title("️📷 Generate Model from Image (with sketch refinement)")
    stroke_width, stroke_color, drawing_mode = get_drawing_controls(default_width=3)

    uploaded_file = st.file_uploader("Upload an image", type=["png"])

    # Initialize session state
    if "sketch_path" not in st.session_state:
        st.session_state.sketch_path = None
    if "model_path" not in st.session_state:
        st.session_state.model_path = None

    # Upload and generate initial model & sketch
    if uploaded_file is not None:
        image_id = datetime.now().strftime('%Y%m%d_%H%M%S')
        uploaded_path = f"uploaded_{image_id}.png"
        with open(uploaded_path, "wb") as f:
            f.write(uploaded_file.read())

        st.image(uploaded_path, caption="Uploaded Image", width=500)

        if st.button("Generate 3D Model from Image"):
            with st.spinner("Generating model from image..."):
                result = generate_model_from_backend("model-from-image", {"image_path": uploaded_path.replace(".png", "")})
                if result:
                    st.session_state.sketch_path = result.get("sketch_path")
                    st.session_state.model_path = result.get("file")
                    st.success("Model and sketch generated!")

    # Show annotation canvas if sketch exists
    if st.session_state.sketch_path and os.path.exists(st.session_state.sketch_path):
        sketch_image = Image.open(st.session_state.sketch_path).convert("RGBA")

        canvas_result = st_canvas(
            fill_color="rgba(255, 0, 0, 0.3)",
            stroke_width=stroke_width,
            stroke_color=stroke_color,
            background_image=sketch_image,
            update_streamlit=True,
            height=sketch_image.height,
            width=sketch_image.width,
            drawing_mode=drawing_mode,
            key="canvas"
        )

        if canvas_result.image_data is not None:
            if st.button("🎯 Generate 3D Model from Annotated Sketch"):
                annotation = Image.fromarray(canvas_result.image_data.astype(np.uint8)).convert("RGBA")
                combined = Image.alpha_composite(sketch_image, annotation)
                annotated_name = f"annotated_sketch_{datetime.now().strftime('%Y%m%d_%H%M%S')}.png"
                combined.save(annotated_name)

                with st.spinner("Sending annotated sketch to backend..."):
                    result = generate_model_from_backend("model-from-sketch", {"sketch_path": annotated_name})
                    if result:
                        st.session_state.model_path = result.get("file")
                        st.success("3D model generated from annotation!")

    # Show generated 3D model if available
    if st.session_state.model_path and os.path.exists(st.session_state.model_path):
        st.subheader("Generated 3D Model")
        display_and_download_file(st.session_state.model_path)