# pdfOCR_local

마이크로소프트의 **OneOCR**(윈도우 11 캡처 도구의 텍스트 추출 엔진)은 한글·영어
모두에서 강건한 인식 성능을 보여줍니다. 이 성능을 PDF 자료의 텍스트 추출에도
활용하고자 만든 도구입니다.

파일 탐색기에서 **PDF 또는 이미지 파일**(jpg·png·bmp·tif·gif·webp)을 우클릭하면 두
가지 변환 메뉴가 나타납니다. 각 페이지를 이미지로 다뤄 OCR 처리한 뒤 같은 폴더에
저장하며, 인터넷 연결 없이 완전히 로컬에서 동작합니다.

## 세 가지 출력 모드 (우클릭 메뉴)

| 메뉴 | 대상 | 출력 | 용도 |
|---|---|---|---|
| **텍스트로 변환(pdfOCR_local)** | PDF·이미지 | `이름.txt` | 인식된 텍스트 + QR 내용 추출 |
| **검색 가능한 PDF로 변환(pdfOCR_local)** | PDF·이미지 | `이름_OCR.pdf` | 원본 이미지 위에 투명 텍스트(OCR+QR)를 얹어 **드래그·복사·Ctrl+F 검색**이 되는 PDF |
| **이미지로 변환(pdfOCR_local)** | PDF | `이름_images\` 폴더 | 각 페이지를 이미지 파일로 추출 (OCR 안 함 → 빠름) |

PDF는 페이지별로, 이미지는 파일 단위(다중 프레임 TIFF는 프레임별)로 처리합니다.
이미지를 검색 가능한 PDF로 변환하면 그 이미지를 페이지로 하는 1장짜리 PDF가 됩니다.

### 이미지로 변환

PDF 각 페이지를 `<이름>_images\<이름>_p001.png` 형식으로 저장합니다(페이지 수만큼
파일이 생기므로 폴더로 모읍니다. 폴더가 이미 있으면 `_images (1)`로 회피).
OCR 엔진을 올리지 않아 5페이지 약 2초로 빠릅니다.

```powershell
# 기본: PNG 200 DPI. 환경 변수로 형식·해상도 변경
$env:PDFOCR_IMAGE_FORMAT="jpg"   # png(기본) | jpg
$env:PDFOCR_IMAGE_DPI="300"      # 50~600 (기본 200)
```

실측 참고(5페이지): PNG 200 DPI = 12.4MB, JPG 300 DPI = 3.8MB. 보관·재활용 목적이면
JPG 300이 크기 대비 품질이 좋고, 무손실이 필요하면 PNG를 쓰세요.

### QR 검출

각 페이지에서 QR 코드를 함께 검출·디코딩합니다(페이지당 개수 제한 없음).
- **txt**: 페이지 섹션 끝에 `[QR 1] <내용>`, `[QR 2] …` 줄로 추가
- **검색 가능한 PDF**: 디코딩 내용을 **QR 위치에 투명 텍스트로** 삽입 → QR 위를 드래그/검색하면 내용이 나옴

QR 엔진은 [zxing-cpp](https://pypi.org/project/zxing-cpp/)를 씁니다. 실측에서 OpenCV의
QR 검출기는 실문서의 작은 QR을 전혀 못 잡았지만(0개), zxing-cpp는 200 DPI에서도
잘 잡았습니다. zxing은 해상도에 강건해 DPI를 올려도 인식률은 거의 같습니다.
다만 색 띠 배경에 박힌 아주 작은/조밀한 QR은 놓칠 수 있습니다(검출기 한계 —
해상도 문제 아님). QR 검출은 OCR 엔진과 무관하게 동작하며, zxing이 없거나 실패해도
OCR 본체에는 영향을 주지 않습니다.

검색 가능한 PDF는 윈도우 캡처 도구에서 인식된 글자 위로 드래그가 되는 것과 같은
원리입니다 — 보이는 모습은 원본 그대로지만, 단어 위치에 정확히 겹친 투명 텍스트
레이어 덕분에 선택·검색이 됩니다. OneOCR이 주는 **단어 단위 좌표**를 그대로 활용하며,
백업 엔진 RapidOCR도 줄 단위 좌표를 제공해 동일하게 동작합니다.

## 동작 방식

1. PDF·이미지 우클릭 → 두 메뉴 중 하나 클릭
   (윈도우 11에서는 `추가 옵션 표시`를 누르면 보입니다)
2. PDF는 각 페이지를 200 DPI로 렌더링(PyMuPDF), 이미지는 그대로 → OCR로 인식
3. 원본과 같은 폴더에 저장 (이미 있으면 `이름 (1).txt`, `이름_OCR (1).pdf` … 자동 회피)

검색 가능한 PDF는 페이지를 이미지로 다시 깐 위에 텍스트를 얹는 "샌드위치" 방식이라,
원본 페이지가 회전돼 있어도 정렬이 정확합니다(이미 텍스트가 있는 디지털 PDF에
쓰면 이미지로 변환되니, 스캔본·이미지 PDF에 사용하세요).

투명 텍스트는 **줄(line) 단위**로 심습니다. OneOCR은 한글을 음절 단위 단어로
쪼개 반환하는데(`하나은행`→`하 나 은 행`), 그 단어 박스를 따로 심으면 PDF에서
복사·검색할 때 글자마다 공백이 끼어듭니다. OneOCR이 함께 주는 줄 텍스트는 올바른
띄어쓰기를 담고 있어, 줄 단위로 심으면 `번호 주식회사 하나은행`처럼 깨끗하게
추출됩니다.

## 구성 요소

| 경로 | 설명 |
|---|---|
| `pdfocr_local.py` | 메인 프로그램 (설치/제거/OCR 실행) |
| `.venv\` | uv로 만든 Python 3.12 가상환경 (oneocr, pymupdf, pillow, rapidocr, onnxruntime) |
| `oneocr_files\` | 캡처 도구에서 복사한 엔진 파일 (oneocr.dll, oneocr.onemodel, onnxruntime.dll) |
| `requirements.txt` | venv 재구성용 패키지 목록 |
| `%USERPROFILE%\.config\oneocr\` | oneocr 파이썬 바인딩이 엔진을 로드하는 실제 위치 |

## 처음 설치 (클론 직후)

```powershell
git clone https://github.com/maria2580/pdfOCR_local.git
cd pdfOCR_local

# 반드시 Python 3.12 — rapidocr가 3.13+ 미지원 (3.12가 없으면 uv가 자동 다운로드)
uv venv --python 3.12 .venv
uv pip install -r requirements.txt

# 설치: 우클릭 메뉴 등록 + OneOCR 엔진 파일을 캡처 도구에서 자동 복사
.venv\Scripts\python.exe pdfocr_local.py
```

OneOCR 엔진 파일(~114MB)은 저장소에 포함되지 않으며, 첫 실행 시 이 PC의
캡처 도구(Snipping Tool) 또는 Photos 앱 패키지에서 자동으로 가져옵니다.

## 명령어

```powershell
# 설치 (우클릭 메뉴 등록, 관리자 권한 불필요 - HKCU 사용)
.venv\Scripts\python.exe pdfocr_local.py

# 제거
.venv\Scripts\python.exe pdfocr_local.py --uninstall

# 수동 실행
.venv\Scripts\python.exe pdfocr_local.py --txt "문서.pdf"   # 텍스트(.txt)
.venv\Scripts\python.exe pdfocr_local.py --pdf "문서.pdf"   # 검색 가능한 PDF(_OCR.pdf)
.venv\Scripts\python.exe pdfocr_local.py --img "문서.pdf"   # 페이지별 이미지(_images 폴더)
```

## 엔진 폴백 체인 (3단계)

OCR 엔진은 다음 순서로 자동 폴백합니다. 어떤 엔진이 사용됐는지 결과 txt 첫 줄에
`[OCR 엔진: …]` 으로 기록됩니다.

1. **OneOCR** — 기본 엔진. `~\.config\oneocr`의 파일로 로딩.
2. **엔진 파일 자동 복구** — OneOCR 로딩 실패 시(파일 손상·유실) 캡처 도구 또는
   Photos 앱 패키지에서 엔진 파일 세트를 자동으로 다시 복사하고 재시도합니다.
   (패키지 경로는 `Get-AppxPackage`로 런타임 해석, dll+모델은 같은 패키지에서 세트로 복사)
3. **RapidOCR (PP-OCRv5 korean)** — 진짜 백업 엔진. ONNX Runtime 기반 완전 로컬,
   PaddleOCR의 한국어 PP-OCRv5 인식 모델 사용. OneOCR보다 느리고(페이지당 ~3초)
   정확도가 약간 낮지만 OneOCR 없이도 동작합니다.

테스트·품질 비교용으로 백업 엔진을 강제할 수 있습니다:

```powershell
$env:PDFOCR_FORCE_ENGINE="rapidocr"; .venv\Scripts\python.exe pdfocr_local.py "문서.pdf"
```

RapidOCR 세부 설정(실측 기반): 검출은 기본 ch_PP-OCRv4 모델(multi·v5 det보다 한국어
문서에서 안정적), 방향 분류기(cls)는 비활성화(중국어 학습 모델이 정상 한국어 줄을
180° 회전으로 오판해 인식을 망가뜨림). 모델(~30MB)은 `.venv\Lib\site-packages\rapidocr\models\`
에 캐시되어 있어 오프라인에서도 동작합니다 — **venv를 새로 만들면 첫 실행 시 1회
인터넷 연결이 필요합니다.**

### RapidOCR의 CPU/GPU 자동 선택

onnxruntime-directml 빌드를 사용하므로 DX12를 지원하는 **모든 벤더의 GPU**
(NVIDIA·AMD·인텔 내장 그래픽 포함)에서 DirectML 가속이 가능합니다.
이 PC(i5-1335U + Iris Xe) 실측: CPU 3.2초/페이지, DirectML 1.65초/페이지(1.9배).
단 DirectML은 첫 실행 셰이더 컴파일에 ~30초가 들어 짧은 문서엔 손해라,
**20페이지 이상 + 실제 GPU 존재 시에만 자동으로 GPU를 사용**하고 그 외엔 CPU를
사용합니다(VM·원격 데스크톱의 가상 어댑터는 제외, GPU 초기화 실패 시 CPU로 폴백).
사용된 장치는 엔진 이름에 표시됩니다: `RapidOCR (PP-OCRv5 korean, DirectML GPU)`.

```powershell
# 강제 지정 (자동 선택 무시)
$env:PDFOCR_RAPIDOCR_DEVICE="gpu"   # 또는 "cpu"
```

참고: 1순위 엔진 OneOCR은 자체 내장 onnxruntime을 쓰는 폐쇄 구조라 실행 장치를
바꿀 수 없으며(CPU 고정), CPU에서도 페이지당 ~0.5초로 가장 빠릅니다.

## 동작 세부 사항

- **다중 선택**: PDF를 여러 개 선택해 변환하면 파일마다 창이 뜨지만,
  뮤텍스로 한 번에 하나씩 차례로 처리합니다(엔진 동시 로딩 방지). 최대 약 100개까지 메뉴가 표시됩니다.
- **저장 위치 대체**: PDF가 있는 폴더에 쓸 수 없으면(읽기 전용 공유 폴더, Program Files 등)
  자동으로 `내 문서` 폴더에 저장합니다. OCR 시작 전에 출력 파일을 먼저 확보하므로
  변환을 다 끝낸 뒤 저장에 실패하는 일이 없습니다.
- **페이지 규격 보정**: OneOCR 엔진은 한 변이 50px 미만 또는 10000px 초과인 이미지를
  거부합니다. 너무 작은 페이지는 자동 확대하고, 보정 불가능한 극단적 비율 페이지는
  본문에 `[OCR 실패: …]` 마커로 표시합니다.
- **색상 보정**: oneocr 1.0.12 바인딩의 BGRA 변환 버그(무변환)를 호출 측에서 R/B 사전
  스왑으로 보정합니다. 색상 텍스트(붉은 도장 등) 인식률에 영향을 주는 버그이므로,
  **oneocr 패키지를 업그레이드할 경우** 이 보정(`prepare_image`)이 여전히 필요한지 확인하세요.

## 참고

- OCR 엔진: Microsoft OneOCR (캡처 도구 텍스트 추출과 동일한 비공개 딥러닝 모델,
  ONNX Runtime 기반). 파이썬 바인딩은 커뮤니티 역공학 패키지 [oneocr](https://pypi.org/project/oneocr/) 사용.
- 한국어·영어 혼합 문서 인식 검증 완료.
- 암호화된 PDF는 지원하지 않습니다(암호 해제 후 사용).
- 캡처 도구 업데이트로 엔진 파일이 바뀌어도 이 폴더의 복사본으로 계속 동작합니다.
