import io
from uuid import uuid4

from PIL import Image, ImageOps

from app.config import settings

MAX_UPLOAD_BYTES = 5 * 1024 * 1024
MAX_SIDE = 1600


def save_photo(data: bytes) -> str:
    """Re-save an uploaded image as a resized JPEG and return its file name."""
    try:
        image = Image.open(io.BytesIO(data))
        image.load()
    except Exception as err:
        raise ValueError("Not a valid image") from err

    # 2. Turn it the right way up, and drop transparency
    image = ImageOps.exif_transpose(image)
    image = image.convert("RGB")

    # 3. Shrink it so the longest side is at most MAX_SIDE
    image.thumbnail((MAX_SIDE, MAX_SIDE))

    # 4. Make a random file name, and make sure the folder exists
    filename = f"{uuid4().hex}.jpg"
    settings.media_dir.mkdir(parents=True, exist_ok=True)

    # 5. Save it as a new JPEG, and return only the name
    image.save(settings.media_dir / filename, "JPEG", quality=85)
    return filename


def delete_photo(filename: str) -> None:
    """Delete a stored photo, without failing if it's already gone."""
    path = settings.media_dir / filename
    path.unlink(missing_ok=True)
