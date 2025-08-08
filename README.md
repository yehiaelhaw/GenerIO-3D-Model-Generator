# 🧱 Generio 3D Model Generator

This is a full-stack AI-powered 3D model generator that allows you to generate `.glb` 3D models from **text prompts**, **sketches**, **prompt-generated sketches**, and **uploaded images with sketch refinement**. It uses **Streamlit** for the frontend and **FastAPI** for the backend, connecting to the [Generio API](https://generio.ai/) to create models.

---

## ✨ Features

- 🎨 Generate 3D models from natural language prompts
- ✍️ Create models based on your hand-drawn sketches
- 🖼️ Auto-generate sketches from prompts, which you can then edit
- 📷 Upload real images and refine generated sketches before generating the final model
- 🔁 Live preview and download of `.glb` files
- 🖌️ Interactive drawing canvas (via `streamlit-drawable-canvas`)

---

## 🛠️ Tech Stack

- **Frontend**: Streamlit
- **Backend**: FastAPI
- **Model Provider**: [Generio](https://generio.ai/)

---

## 🚀 Getting Started

### 1. Set Up Virtual Environment and Dependencies

#### Create a Virtual Environment

```bash
  py -m venv .pyenv
```

#### Activate the Environment

- On **Windows**:
  ```bash
  .pyenv\Scripts\activate
  ```

- On **Unix or macOS**:
  ```bash
  source .pyenv/bin/activate
  ```

#### Install Dependencies

```bash
  pip install -r requirements.txt
```

---

### 2. Set your Generio API credentials

#### Open `generio.py` and replace *the first two lines* with your own Generio login credentials:

```bash
  EMAIL = "your-email@example.com"
  PASSWORD = "your-secure-password"
```
> ⚠️ These credentials are required to authenticate with the Generio API. Without them, 3D model generation will not work.

---

### 3. Run the Application

#### Start the Backend

```bash
  uvicorn generio:app --host 127.0.0.1 --port 8080 --reload
```

This will start the FastAPI backend at:  
http://127.0.0.1:8080

#### Start the Frontend

In a separate terminal:

```bash
  .pyenv\Scripts\activate
```
```bash
  streamlit run app.py
```

This will launch the frontend UI in your browser.

---

## 📂 Project Structure

```
.
├── app.py             # Streamlit frontend
├── generio.py         # FastAPI backend with Generio API integration
├── README.md          # You're reading it!
└── requirements.txt   # Python dependencies
```

---

## 🧠 Example Use Cases

- Rapid prototyping of 3D assets for games or design
- Educational demos for prompt-to-3D workflows
- Artistic experiments from sketches and concept art
- Model generation based on modified or annotated sketches
