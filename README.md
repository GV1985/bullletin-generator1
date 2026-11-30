# CGWB Ground Water Level Bulletin Generator (Offline)

An offline Python + Streamlit application to automate the generation of **Central Ground Water Board (CGWB) Ground Water Level Bulletins** from Section 5.0 onwards, while cleanly integrating Sections 1.0–4.0 (Aquifer setup, NHNS station tables, and IMD rainfall data).

## Features
- **Dynamic Column Selection:** Select any State, Latitude, Longitude, Depth to Water Level (DTWL), Annual Fluctuation, and Decadal Fluctuation columns directly from your Excel/CSV file.
- **Optional Spatial Interpolation:** Choose between **IDW (Inverse Distance Weighting)**, **Ordinary Kriging**, **Linear TIN**, **Nearest Neighbor**, or **Station Points Only**, with optional India/State boundary clipping and Hilly/No-Data shapefile masking.
- **Customizable Charts & Colors:** Switch between Vertical/Horizontal or Clustered/Stacked bar diagrams and customize every color hex code.
- **Automated Word Report (`.docx`):** Computes exact station counts, percentages, and dominant rise/fall states to populate Sections 5.0, 6.0 (Summary), and 7.0 (Recommendations).

## Installation & Offline Usage

```bash
git clone https://github.com/your-username/cgwb-bulletin-generator.git
cd cgwb-bulletin-generator
pip install -r requirements.txt
streamlit run app.py
```

## GitHub Setup Commands

```bash
git init
git add .
git commit -m "Initial commit: Offline CGWB Ground Water Level Bulletin Generator"
git branch -M main
git remote add origin https://github.com/<your-username>/cgwb-bulletin-generator.git
git push -u origin main
```
