from flask import Flask, render_template, request
import os
import cv2
import numpy as np

app = Flask(__name__)
UPLOAD_FOLDER = 'static/images'
app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER
os.makedirs(UPLOAD_FOLDER, exist_ok=True)

face_cascade = cv2.CascadeClassifier(
    cv2.data.haarcascades + 'haarcascade_frontalface_default.xml'
)

@app.route("/", methods=["GET", "POST"])
def home():
    if request.method == "POST":

        file = request.files.get("image")
        image_data = request.form.get("image_data")
        occasion = request.form.get("occasion", "daily")
        skin_type = request.form.get("skin_type", "normal")

        # -------- INPUT --------
        if file and file.filename != "":
            filepath = os.path.join(app.config['UPLOAD_FOLDER'], file.filename)
            file.save(filepath)

        elif image_data:
            import base64, uuid
            image_data = image_data.split(",")[1]
            image_bytes = base64.b64decode(image_data)

            filename = f"capture_{uuid.uuid4().hex}.jpg"
            filepath = os.path.join(app.config['UPLOAD_FOLDER'], filename)

            with open(filepath, "wb") as f:
                f.write(image_bytes)
        else:
            return "No image uploaded"

        img = cv2.imread(filepath)
        if img is None:
            return "Error loading image"

        # -------- FACE --------
        gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
        faces = face_cascade.detectMultiScale(gray, 1.3, 5)

        if len(faces) == 0:
            return "No face detected"

        (x, y, w, h) = faces[0]
        face = img[y:y+h, x:x+w]

        # -------- COLOR --------
        h_f, w_f, _ = face.shape
        center = face[int(h_f*0.3):int(h_f*0.7), int(w_f*0.3):int(w_f*0.7)]

        lab = cv2.cvtColor(center, cv2.COLOR_BGR2LAB)
        L, A, B = cv2.split(lab)

        brightness = np.mean(L)

        # -------- TONE --------
        if brightness > 210:
            tone = "Very Fair"
        elif brightness > 185:
            tone = "Fair"
        elif brightness > 160:
            tone = "Light"
        elif brightness > 135:
            tone = "Light Medium"
        elif brightness > 110:
            tone = "Medium"
        elif brightness > 85:
            tone = "Medium Deep"
        elif brightness > 60:
            tone = "Dusky"
        else:
            tone = "Deep"

        # -------- UNDERTONE --------
        if np.mean(B) > np.mean(A):
            undertone = "Warm"
        elif np.mean(A) > np.mean(B):
            undertone = "Cool"
        else:
            undertone = "Neutral"

        # -------- MULTI-SHADE DATABASE --------
        makeup = {
            tone_name: {
                "Warm": {
                    "foundation": [
                        {"name": f"{tone_name} Golden", "color": "#d4a373"},
                        {"name": f"{tone_name} Honey", "color": "#c68642"}
                    ],
                    "lipstick": [
                        {"name": "Coral", "color": "#ff7f50"},
                        {"name": "Peach Nude", "color": "#ff9966"}
                    ],
                    "blush": [
                        {"name": "Peach", "color": "#ff9966"},
                        {"name": "Apricot", "color": "#fbceb1"}
                    ],
                    "eyeshadow": [
                        {"name": "Warm Brown", "color": "#8b5a2b"},
                        {"name": "Copper", "color": "#b87333"}
                    ],
                    "eyeliner": [
                        {"name": "Brown Liner", "color": "#5a3d2b"}
                    ],
                    "highlighter": [
                        {"name": "Golden Glow", "color": "#ffd700"}
                    ],
                    "bronzer": [
                        {"name": "Sun Bronze", "color": "#cd7f32"}
                    ],
                    "compact": [
                        {"name": "Warm Powder", "color": "#e0ac69"}
                    ]
                },

                "Cool": {
                    "foundation": [
                        {"name": f"{tone_name} Cool Beige", "color": "#d2a679"},
                        {"name": f"{tone_name} Ivory Cool", "color": "#f3c6b1"}
                    ],
                    "lipstick": [
                        {"name": "Berry Pink", "color": "#cc3366"},
                        {"name": "Rose", "color": "#ff6699"}
                    ],
                    "blush": [
                        {"name": "Rose", "color": "#ff6699"},
                        {"name": "Cool Pink", "color": "#ffc0cb"}
                    ],
                    "eyeshadow": [
                        {"name": "Plum", "color": "#800080"},
                        {"name": "Cool Taupe", "color": "#483c32"}
                    ],
                    "eyeliner": [
                        {"name": "Black Liner", "color": "#000000"}
                    ],
                    "highlighter": [
                        {"name": "Icy Glow", "color": "#e0ffff"}
                    ],
                    "bronzer": [
                        {"name": "Soft Contour", "color": "#a9746e"}
                    ],
                    "compact": [
                        {"name": "Cool Powder", "color": "#d2a679"}
                    ]
                },

                "Neutral": {
                    "foundation": [
                        {"name": f"{tone_name} Natural", "color": "#c68642"},
                        {"name": f"{tone_name} Beige", "color": "#d2a679"}
                    ],
                    "lipstick": [
                        {"name": "Mauve", "color": "#b784a7"},
                        {"name": "Nude Pink", "color": "#d2917a"}
                    ],
                    "blush": [
                        {"name": "Soft Coral", "color": "#ff9966"},
                        {"name": "Dusty Rose", "color": "#d2917a"}
                    ],
                    "eyeshadow": [
                        {"name": "Taupe", "color": "#483c32"},
                        {"name": "Soft Brown", "color": "#8b4513"}
                    ],
                    "eyeliner": [
                        {"name": "Dark Brown", "color": "#3d2b1f"}
                    ],
                    "highlighter": [
                        {"name": "Champagne Glow", "color": "#f7e7ce"}
                    ],
                    "bronzer": [
                        {"name": "Neutral Bronze", "color": "#b08d57"}
                    ],
                    "compact": [
                        {"name": "Natural Powder", "color": "#c68642"}
                    ]
                }
            }

            for tone_name in [
                "Very Fair",
                "Fair",
                "Light",
                "Light Medium",
                "Medium",
                "Medium Deep",
                "Dusky",
                "Deep"
            ]
        }

        rec = makeup[tone][undertone]
        # -------- OCCASION --------
        if occasion == "party":
            rec["lipstick"].append({"name": "Bold Red", "color": "#ff0000"})
        elif occasion == "wedding":
            rec["lipstick"].append({"name": "Deep Maroon", "color": "#800000"})

        # -------- SKIN TYPE --------
        if skin_type == "oily":
            rec["foundation"].append({"name": "Matte Finish", "color": "#cccccc"})
        elif skin_type == "dry":
            rec["foundation"].append({"name": "Hydrating Finish", "color": "#eeeeee"})

        return render_template(
            "index.html",
            tone=tone,
            undertone=undertone,
            products=rec,
            image_path=os.path.basename(filepath)
        )

    return render_template("index.html")


if __name__ == "__main__":
    app.run(debug=True)