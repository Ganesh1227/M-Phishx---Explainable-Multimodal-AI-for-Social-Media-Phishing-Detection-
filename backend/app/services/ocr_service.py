from PIL import Image, ImageEnhance, ImageFilter
import pytesseract
pytesseract.pytesseract.tesseract_cmd = (
    r"C:\Program Files\Tesseract-OCR\tesseract.exe"
)

def extract_text_from_image(image_path: str) -> str:
    image = Image.open(image_path)

    # Improve image for OCR
    image = image.convert("L")
    image = image.resize(
        (image.width * 2, image.height * 2)
    )

    image = ImageEnhance.Contrast(image).enhance(2)
    image = image.filter(ImageFilter.SHARPEN)

    text = pytesseract.image_to_string(image)

    return text.strip()