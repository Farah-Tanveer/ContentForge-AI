import base64
import unittest
import sys
from ocr import recognize


class Screenshots(unittest.TestCase):
    def test_invalid(self):
        with self.assertRaises(ValueError):
            recognize("bad.png","YWJj")

    @unittest.skipUnless(sys.platform == "win32","Windows OCR")
    def test_screenshot(self):
        import io
        from PIL import Image, ImageDraw, ImageFont
        image = Image.new("RGB",(640,130),"white")
        ImageDraw.Draw(image).text((32,30),"Ocean evidence",fill="black",font=ImageFont.truetype("arial.ttf",52))
        buf = io.BytesIO()
        image.save(buf,format="PNG")
        result = recognize("example.png",base64.b64encode(buf.getvalue()).decode())
        self.assertIn("ocean evidence",result["text"].lower())
