import base64, binascii, os, uuid
from pathlib import Path

import cv2
import numpy as np
from flask import Flask, render_template, request
from werkzeug.utils import secure_filename

app = Flask(__name__)
UPLOAD_DIR = Path(__file__).resolve().parent / "static" / "images"
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
app.config["MAX_CONTENT_LENGTH"] = 8 * 1024 * 1024
ALLOWED = {"jpg", "jpeg", "png", "webp"}
cascade = cv2.CascadeClassifier(cv2.data.haarcascades + "haarcascade_frontalface_default.xml")

def load_image():
    upload = request.files.get("image")
    if upload and upload.filename:
        name = secure_filename(upload.filename)
        if not name or "." not in name or name.rsplit(".", 1)[1].lower() not in ALLOWED:
            raise ValueError("Please upload a JPG, PNG, or WEBP image.")
        raw = upload.read()
    else:
        data = (request.form.get("image_data") or "").strip()
        try:
            header, encoded = data.split(",", 1)
            if not header.startswith("data:image/") or ";base64" not in header:
                raise ValueError
            raw = base64.b64decode(encoded, validate=True)
        except (ValueError, binascii.Error):
            raise ValueError("Choose an image or capture a new photo with your camera.")
    if not raw:
        raise ValueError("The selected image is empty.")
    if len(raw) > app.config["MAX_CONTENT_LENGTH"]:
        raise ValueError("Image is too large. Maximum size is 8 MB.")
    image = cv2.imdecode(np.frombuffer(raw, np.uint8), cv2.IMREAD_COLOR)
    if image is None:
        raise ValueError("The image is invalid or unsupported. Try another photo.")
    filename = uuid.uuid4().hex + ".jpg"
    if not cv2.imwrite(str(UPLOAD_DIR / filename), image):
        raise ValueError("Could not save the image. Please try again.")
    return image, filename

def analyze(image):
    if cascade.empty():
        raise RuntimeError("OpenCV face detector is unavailable.")
    gray = cv2.equalizeHist(cv2.cvtColor(image, cv2.COLOR_BGR2GRAY))
    faces = cascade.detectMultiScale(gray, 1.1, 5, minSize=(70, 70))
    if len(faces) == 0:
        raise ValueError("No face detected. Use a clear, front-facing photo in natural light.")
    x, y, w, h = max(faces, key=lambda f: f[2] * f[3])
    face = image[y:y+h, x:x+w]
    fh, fw = face.shape[:2]
    region = face[int(fh*.32):int(fh*.72), int(fw*.25):int(fw*.75)]
    if region.size == 0:
        raise ValueError("Could not analyze the face. Please try another image.")
    lab = cv2.cvtColor(region, cv2.COLOR_BGR2LAB)
    light = float(np.median(lab[:,:,0]))
    a, b = float(np.median(lab[:,:,1])), float(np.median(lab[:,:,2]))
    limits = [(205,"Very Fair"),(185,"Fair"),(165,"Light"),(145,"Light Medium"),(125,"Medium"),(105,"Medium Deep"),(85,"Dusky")]
    tone = next((label for threshold,label in limits if light >= threshold), "Deep")
    delta = b-a
    undertone = "Warm" if delta > 5 else "Cool" if delta < -5 else "Neutral"
    return tone, undertone

def make_recommendations(tone, undertone, occasion, skin_type):
    palettes = {
      "Warm": {"foundation":[("Golden","#d4a373"),("Honey","#c68642")],"lipstick":[("Coral","#ff7f50"),("Peach Nude","#ff9966")],"blush":[("Peach","#ff9966"),("Apricot","#fbceb1")],"eyeshadow":[("Warm Brown","#8b5a2b"),("Copper","#b87333")],"eyeliner":[("Brown Liner","#5a3d2b")],"highlighter":[("Golden Glow","#ffd700")],"bronzer":[("Sun Bronze","#cd7f32")],"compact":[("Warm Powder","#e0ac69")]},
      "Cool": {"foundation":[("Cool Beige","#d2a679"),("Ivory Cool","#f3c6b1")],"lipstick":[("Berry Pink","#cc3366"),("Rose","#ff6699")],"blush":[("Rose","#ff6699"),("Cool Pink","#ffc0cb")],"eyeshadow":[("Plum","#800080"),("Cool Taupe","#483c32")],"eyeliner":[("Black Liner","#000000")],"highlighter":[("Icy Glow","#e0ffff")],"bronzer":[("Soft Contour","#a9746e")],"compact":[("Cool Powder","#d2a679")]},
      "Neutral": {"foundation":[("Natural Beige","#c68642"),("Soft Beige","#d2a679")],"lipstick":[("Mauve","#b784a7"),("Nude Pink","#d2917a")],"blush":[("Soft Coral","#ff9966"),("Dusty Rose","#d2917a")],"eyeshadow":[("Taupe","#483c32"),("Soft Brown","#8b4513")],"eyeliner":[("Dark Brown","#3d2b1f")],"highlighter":[("Champagne Glow","#f7e7ce")],"bronzer":[("Neutral Bronze","#b08d57")],"compact":[("Natural Powder","#c68642")]}
    }
    result = {k:[{"name": (tone+" "+n if k=="foundation" else n), "color":c} for n,c in vals] for k,vals in palettes[undertone].items()}
    if occasion == "party": result["lipstick"].append({"name":"Bold Red","color":"#ff0000"})
    if occasion == "wedding": result["lipstick"].append({"name":"Deep Maroon","color":"#800000"})
    if skin_type == "oily": result["foundation"].append({"name":"Matte Finish option","color":"#cccccc"})
    if skin_type == "dry": result["foundation"].append({"name":"Hydrating Finish option","color":"#eeeeee"})
    return result

@app.errorhandler(413)
def too_large(_):
    return render_template("index.html", tone=None, error="Image is too large. Maximum size is 8 MB."), 413

@app.route("/", methods=["GET","POST"])
def home():
    if request.method == "GET":
        return render_template("index.html", tone=None, error=None)
    filename = None
    try:
        occasion = request.form.get("occasion", "daily")
        skin_type = request.form.get("skin_type", "normal")
        if occasion not in {"daily", "party", "wedding"}:
            raise ValueError("Please select a valid occasion.")
        if skin_type not in {"normal", "oily", "dry"}:
            raise ValueError("Please select a valid skin type.")
        image, filename = load_image()
        tone, undertone = analyze(image)
        products = make_recommendations(tone, undertone, occasion, skin_type)
        return render_template("index.html", tone=tone, undertone=undertone, products=products, image_path=filename, error=None)
    except ValueError as exc:
        if filename:
            (UPLOAD_DIR / filename).unlink(missing_ok=True)
        return render_template("index.html", tone=None, error=str(exc)), 400
    except Exception:
        if filename:
            (UPLOAD_DIR / filename).unlink(missing_ok=True)
        app.logger.exception("SkinSpectrum analysis error")
        return render_template("index.html", tone=None, error="Analysis failed unexpectedly. Please try again."), 500

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT",5000)), debug=False)
