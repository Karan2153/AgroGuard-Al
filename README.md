# AgroGuard AI v2.2 Pro 🌿

**Crop Disease Detection, Severity Analysis & Smart Recommendation System**  
*First-Year B.Tech — Engineering Design and Innovation (EDI) Project | Computer Engineering (Software Engineering), CSSE - B / Group 1*  
*Vishwakarma Institute of Technology (VIT), Pune*

---

## Overview
**AgroGuard AI** is a lightweight, offline-capable decision-support web application designed for farmers and agronomy students. Using classical computer vision (**OpenCV HSV colour segmentation** and contour analysis), it isolates a crop leaf from the background, quantifies infected tissue (necrosis, chlorosis, and powdery mildew), classifies the severity zone, and generates an actionable treatment and spray dosage plan.

---

## Key Features
- **Live Leaf Scanner:** Upload a photo or use a live camera to segment leaves, detect lesions, and compute **Infection Severity (%)**, **Healthy Tissue (%)**, and a **Confidence Score**.
- **Diagnostic Visual Pipeline:** Displays the original leaf, background-removed leaf mask, multi-colour lesion overlay, and bounding-box detection view.
- **Multi-Image Field Batch Analysis:** Evaluates up to 4 field leaf samples together to calculate an overall **Field Health Score** and outbreak advisory.
- **Acre / Guntha Dosage Calculator:** Computes exact water volume, 15 L spray tank counts, and organic/chemical product quantities tailored to farm area and severity.
- **Bilingual & Voice Support:** Instant **English + Marathi (मराठी)** translation and a built-in browser voice reader for hands-free report playback.
- **Crop Disease Encyclopedia:** Searchable knowledge base covering 16 crop conditions across Tomato, Potato, Pepper/Chilli, Grape, Corn/Maize, and Apple.
- **Downloadable & Shareable Reports:** Export diagnosis reports in `.html`, `.txt`, or `.csv` formats, or share directly via WhatsApp, Telegram, SMS, and Email.

---

## Project Structure
    AgroGuard-AI/
    ├── app.py                  # Main Streamlit application entry point
    ├── requirements.txt        # Python dependencies for deployment
    ├── README.md               # Project documentation
    ├── slides/                 # Optional sample leaf images for scanner banner
    ├── core/
    │   ├── __init__.py
    │   ├── config.py           # HSV thresholds, colour codes, and constants
    │   ├── diseases.py         # Crop disease knowledge base and treatment rules
    │   ├── vision.py           # OpenCV leaf isolation, symptom detection & quality gate
    │   ├── diagnosis.py        # Severity zone classification and treatment planner
    │   └── reports.py          # Plotly gauges, HTML/TXT report builders & session history
    └── ui/
        ├── __init__.py
        ├── styles.py           # Custom CSS theme, hero banner & Marathi translator
        ├── components.py       # Voice reader, share bar, dosage calculator & carousel
        └── views.py            # Scanner, Field Batch, Encyclopedia, History & About tabs

---

## Tech Stack
- **Language:** Python 3
- **Web Framework:** Streamlit
- **Computer Vision & Image Processing:** OpenCV (`opencv-python-headless`), NumPy, Pillow
- **Data & Visualisation:** Pandas, Plotly

---

## Run Locally
1. Clone the repository:
       git clone https://github.com/Karan2153/AgroGuard-AI.git
       cd AgroGuard-AI
2. Install dependencies:
       pip install -r requirements.txt
3. Launch the app:
       python -m streamlit run app.py

---

## Disclaimer
*AgroGuard AI is an educational and screening decision-support tool, not a replacement for professional agronomic diagnosis. Always follow product label instructions and consult a local agriculture extension officer before applying chemical treatments.*
