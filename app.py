import os
from base64 import b64encode
from io import BytesIO

from dotenv import load_dotenv
from flask import Flask, flash, redirect, render_template, request, url_for
from openai import OpenAI
from PIL import Image, UnidentifiedImageError

load_dotenv()

ALLOWED_EXTENSIONS = {"jpg", "jpeg", "png", "gif", "webp"}
MAX_IMAGE_SIZE = 5 * 1024 * 1024  # 5 MB hard limit for uploads
TARGET_LONG_EDGE = 1024  # Resize large images to speed up base64 encoding


def create_app() -> Flask:
    app = Flask(__name__)
    app.secret_key = os.getenv("FLASK_SECRET_KEY", "dev-secret-key")
    app.config["MAX_CONTENT_LENGTH"] = MAX_IMAGE_SIZE
    return app


app = create_app()

OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
client = OpenAI(api_key=OPENAI_API_KEY) if OPENAI_API_KEY else None

PROMPT_TEMPLATE = """You are an experienced nutritionist. Your task is to analyze the provided food image.
Carefully inspect the meal and estimate:
1. Total calories in kcal.
2. Macronutrient breakdown in grams (carbohydrates, protein, fats).
3. Brief ingredient list or main food items.
4. Actionable dietary advice (2-3 bullet points).

If the food is unclear, state your uncertainty and provide the best effort estimate with assumptions.
Always respond in clear Markdown with headings for Calories, Macronutrients, Ingredients, and Advice."""


def allowed_file(filename: str) -> bool:
    return "." in filename and filename.rsplit(".", 1)[1].lower() in ALLOWED_EXTENSIONS


def image_to_data_url(image: Image.Image, save_format: str, mime_type: str) -> str:
    buffer = BytesIO()
    image.save(buffer, format=save_format, optimize=True)
    encoded = b64encode(buffer.getvalue()).decode("utf-8")
    return f"data:{mime_type};base64,{encoded}"


def resize_if_needed(image: Image.Image) -> Image.Image:
    width, height = image.size
    long_edge = max(width, height)

    if long_edge <= TARGET_LONG_EDGE:
        return image

    scale = TARGET_LONG_EDGE / float(long_edge)
    new_size = (int(width * scale), int(height * scale))
    return image.resize(new_size, Image.LANCZOS)


@app.route("/", methods=["GET"])
def index():
    return render_template("index.html")


@app.route("/analyze", methods=["POST"])
def analyze():
    if client is None:
        flash("OPENAI_API_KEY is not set. Add it to your .env file before requesting an analysis.")
        return redirect(url_for("index"))

    if "image" not in request.files:
        flash("Please upload an image before requesting an analysis.")
        return redirect(url_for("index"))

    file = request.files["image"]

    if file.filename == "":
        flash("No file selected. Please choose an image and try again.")
        return redirect(url_for("index"))

    if not allowed_file(file.filename):
        flash("Unsupported file type. Upload a JPG, JPEG, PNG, GIF, or WEBP image.")
        return redirect(url_for("index"))

    try:
        image = Image.open(file.stream)
        original_format = (image.format or "PNG").upper()
        image = resize_if_needed(image.convert("RGB"))
    except UnidentifiedImageError:
        flash("The uploaded file is not a valid image. Please try again with a different file.")
        return redirect(url_for("index"))
    except Exception as exc:
        flash(f"Unable to process the image: {exc}")
        return redirect(url_for("index"))

    save_format = "JPEG" if original_format in {"JPEG", "JPG"} else "PNG"
    mime_type = "image/jpeg" if save_format == "JPEG" else "image/png"

    try:
        data_url = image_to_data_url(image, save_format, mime_type)
    except Exception as exc:
        flash(f"Failed to encode the image: {exc}")
        return redirect(url_for("index"))

    try:
        response = client.responses.create(
            model="gpt-4o-mini",
            input=[
                {
                    "role": "user",
                    "content": [
                        {"type": "input_text", "text": PROMPT_TEMPLATE},
                        {"type": "input_image", "image_url": data_url},
                    ],
                }
            ],
            temperature=0.4,
        )
        analysis = response.output_text.strip() if hasattr(response, "output_text") else str(response)
    except Exception as exc:
        flash(f"Model request failed: {exc}")
        return redirect(url_for("index"))

    return render_template(
        "index.html",
        analysis=analysis,
        image_preview=data_url,
    )


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=True)
