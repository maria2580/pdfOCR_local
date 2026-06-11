# -*- coding: utf-8 -*-
"""텍스트 레이어 없는 이미지 기반(스캔본 스타일) 테스트 PDF 생성."""
import io
import pymupdf
from PIL import Image, ImageDraw, ImageFont

font_big = ImageFont.truetype(r"C:\Windows\Fonts\malgun.ttf", 44)
font = ImageFont.truetype(r"C:\Windows\Fonts\malgun.ttf", 30)

pages = [
    ["제1장 OCR 테스트 문서", "", "이 문서는 pdfOCR_local 프로그램의",
     "동작을 검증하기 위한 스캔본 스타일 PDF입니다.",
     "텍스트 레이어가 없어 OCR로만 읽을 수 있습니다."],
    ["제2장 영문 및 숫자", "", "Local OCR with OneOCR engine.",
     "Invoice No. 2026-0611, Total: $1,234.56",
     "전화번호: 02-1234-5678"],
    ["제3장 마지막 페이지", "", "세 번째 페이지까지 정상적으로",
     "인식되면 테스트는 성공입니다."],
]

doc = pymupdf.open()
for lines in pages:
    img = Image.new("RGB", (1240, 1754), "white")  # A4 150dpi
    draw = ImageDraw.Draw(img)
    y = 120
    for j, line in enumerate(lines):
        draw.text((100, y), line, fill="black", font=font_big if j == 0 else font)
        y += 90 if j == 0 else 60
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    page = doc.new_page(width=595, height=842)
    page.insert_image(page.rect, stream=buf.getvalue())
doc.save(r"C:\Users\user\pdfOCR_local\테스트 문서.pdf")
doc.close()
print("created")
