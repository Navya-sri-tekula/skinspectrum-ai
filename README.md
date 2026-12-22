# 💄 SkinSpectrum AI

SkinSpectrum AI is a computer vision-based makeup recommendation web application that analyzes a user's skin tone and undertone from uploaded images or live camera capture and provides personalized makeup suggestions.

---

## 🚀 Features

- 🎯 Skin tone detection using OpenCV
- 🎨 Undertone classification (Warm, Cool, Neutral)
- 💄 Personalized makeup recommendations
- 🧴 Skin-type based suggestions
- 🎉 Occasion-based recommendations
- 📸 Image upload + camera capture
- 🌈 Interactive shade preview
- 🖥 Modern responsive UI

---

## 🛠 Tech Stack

- Python
- Flask
- OpenCV
- NumPy
- HTML
- CSS
- JavaScript

---

## 📂 Project Structure

``` id="sucpl0"
SkinSpectrumAI/
│
├── static/
│   └── images/
│
├── templates/
│   └── index.html
│
├── app.py
├── README.md
└── requirements.txt


## Deploy on Render

This repository includes a `render.yaml` Blueprint for a Python web service.

1. Sign in to [Render](https://render.com/) and connect your GitHub account.
2. Choose **New → Blueprint** and select this repository.
3. Review the service settings and click **Apply**.
4. After the first deploy, open the generated `onrender.com` URL and test image upload and camera capture.

Render's default filesystem is ephemeral. Uploaded preview images are temporary and may be cleared when the service restarts or redeploys. The app does not store user accounts or permanent image records.

The skin-tone and undertone labels are heuristic estimates based on OpenCV color measurements; they are not medical assessments and can vary with lighting and camera settings.
