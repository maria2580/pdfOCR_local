# -*- coding: utf-8 -*-
"""OneOCR 바인딩 동작 검증: 한국어+영어 텍스트 이미지를 만들어 인식 결과를 확인한다."""
from PIL import Image, ImageDraw, ImageFont
import oneocr

# 테스트 이미지 생성 (흰 배경, 검은 글씨)
img = Image.new("RGB", (900, 300), "white")
draw = ImageDraw.Draw(img)
font = ImageFont.truetype(r"C:\Windows\Fonts\malgun.ttf", 36)
lines = [
    "안녕하세요. OneOCR 인식 테스트입니다.",
    "The quick brown fox jumps over the lazy dog.",
    "숫자 테스트: 12345, 가격은 9,900원입니다.",
]
for i, line in enumerate(lines):
    draw.text((30, 30 + i * 80), line, fill="black", font=font)
img.save("test_image.png")

# OCR 수행
engine = oneocr.OcrEngine()
result = engine.recognize_pil(img)

print("=== 인식된 텍스트 ===")
print(result["text"])
print()
print("=== 줄 단위 상세 ===")
for line in result["lines"]:
    print(f"  {line['text']!r}")
