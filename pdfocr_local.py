# -*- coding: utf-8 -*-
"""
pdfOCR_local — PDF를 페이지별 이미지로 변환해 OneOCR(윈도우 캡처 도구 엔진)로
텍스트를 추출하고, PDF와 같은 폴더에 같은 이름의 .txt로 저장한다.

사용법:
    python pdfocr_local.py              # 우클릭 컨텍스트 메뉴 등록 (설치)
    python pdfocr_local.py --uninstall  # 컨텍스트 메뉴 제거
    python pdfocr_local.py <PDF경로>    # 해당 PDF를 OCR해서 txt 저장
"""
import os
import shutil
import sys
import time
import traceback

# 콘솔 코드페이지(cp949 등)에 없는 문자가 출력에 섞여도 죽지 않게 한다
for _stream in (sys.stdout, sys.stderr):
    if _stream is not None:
        try:
            _stream.reconfigure(errors="replace")
        except (AttributeError, OSError):
            pass

MENU_LABEL = "텍스트로 변환(pdfOCR_local)"
MENU_KEY = r"Software\Classes\SystemFileAssociations\.pdf\shell\pdfOCR_local"
RENDER_DPI = 200          # 페이지 렌더링 해상도 (OCR 품질/속도 균형)
MAX_SIDE = 4000           # OCR 입력 이미지 한 변 최대 픽셀 (초과 시 축소)
MIN_SIDE = 50             # OneOCR 엔진이 거부하는 최소 변 길이 (미만이면 확대)
ENGINE_MAX = 10000        # OneOCR 엔진이 거부하는 최대 변 길이
MUTEX_NAME = "Local\\pdfOCR_local_engine"  # 동시 변환 1개로 제한 (다중 선택 대비)
CONFIG_DIR = os.path.join(os.path.expanduser("~"), ".config", "oneocr")
ENGINE_FILES = ("oneocr.dll", "oneocr.onemodel", "onnxruntime.dll")

SCRIPT_PATH = os.path.abspath(__file__)
PROJECT_DIR = os.path.dirname(SCRIPT_PATH)
VENV_PYTHON = os.path.join(PROJECT_DIR, ".venv", "Scripts", "python.exe")


def _copy_engine_file(src, dst_dir):
    """엔진 파일 복사. WindowsApps 원본의 읽기 전용 속성이 따라오지 않게 푼다."""
    import stat
    dst = os.path.join(dst_dir, os.path.basename(src))
    if os.path.isfile(dst):
        os.chmod(dst, stat.S_IWRITE | stat.S_IREAD)
    shutil.copy2(src, dst)
    os.chmod(dst, stat.S_IWRITE | stat.S_IREAD)


def ensure_engine_files():
    """OneOCR 엔진 파일을 ~/.config/oneocr 에 준비한다.

    프로젝트 백업본(oneocr_files) → 윈도우 앱 패키지(캡처 도구/Photos) 순으로
    찾는다. 저장소를 갓 클론한 직후에는 백업본이 없으므로(.gitignore 대상)
    앱 패키지에서 자동으로 가져온다.
    """
    missing = [f for f in ENGINE_FILES if not os.path.isfile(os.path.join(CONFIG_DIR, f))]
    if not missing:
        return
    src_dir = os.path.join(PROJECT_DIR, "oneocr_files")
    if all(os.path.isfile(os.path.join(src_dir, f)) for f in ENGINE_FILES):
        os.makedirs(CONFIG_DIR, exist_ok=True)
        for name in missing:
            _copy_engine_file(os.path.join(src_dir, name), CONFIG_DIR)
        return
    print("OneOCR 엔진 파일이 없어 윈도우 앱 패키지에서 가져옵니다...")
    if not restore_engine_files():
        raise FileNotFoundError(
            "OneOCR 엔진 파일을 찾을 수 없습니다.\n"
            "윈도우 캡처 도구(Snipping Tool)나 Photos 앱이 설치되어 있지 않은 것 같습니다.\n"
            f"캡처 도구 폴더에서 {', '.join(ENGINE_FILES)} 를 {src_dir} 에 직접 복사해 주세요."
        )


def find_appx_engine_sources():
    """윈도우 앱 패키지(캡처 도구, Photos)에서 OneOCR 파일 세트가 있는 폴더를 찾는다.

    패키지 폴더명은 버전이 바뀔 때마다 달라지므로 Get-AppxPackage로 런타임에 해석한다.
    dll과 모델은 빌드가 짝을 이루므로 반드시 같은 패키지에서 세트로 가져와야 한다.
    """
    import subprocess

    sources = []
    for pkg, sub in (("Microsoft.ScreenSketch", "SnippingTool"),
                     ("Microsoft.Windows.Photos", "")):
        try:
            cp = subprocess.run(
                ["powershell", "-NoProfile", "-Command",
                 f"(Get-AppxPackage {pkg}).InstallLocation"],
                capture_output=True, text=True, timeout=30,
                creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
            loc = (cp.stdout or "").strip()
        except (OSError, subprocess.SubprocessError):
            continue
        if not loc:
            continue
        cand = os.path.join(loc, sub) if sub else loc
        if all(os.path.isfile(os.path.join(cand, f)) for f in ENGINE_FILES):
            sources.append(cand)
    return sources


def restore_engine_files():
    """손상·유실된 OneOCR 엔진 파일을 윈도우 앱 패키지에서 다시 복사한다. 성공 시 True."""
    for src_dir in find_appx_engine_sources():
        try:
            os.makedirs(CONFIG_DIR, exist_ok=True)
            for name in ENGINE_FILES:
                _copy_engine_file(os.path.join(src_dir, name), CONFIG_DIR)
        except OSError:
            continue
        # 프로젝트 백업본도 같이 갱신해 둔다 (실패해도 무시)
        try:
            backup_dir = os.path.join(PROJECT_DIR, "oneocr_files")
            os.makedirs(backup_dir, exist_ok=True)
            for name in ENGINE_FILES:
                _copy_engine_file(os.path.join(src_dir, name), backup_dir)
        except OSError:
            pass
        print(f"OneOCR 엔진 파일을 복구했습니다: {src_dir}")
        return True
    return False


def open_unique(path):
    """'name.txt' → 'name (1).txt' → ... 순으로 새 파일을 만들어 (핸들, 경로)를 돌려준다.

    mode 'x'로 생성하므로 존재 확인과 생성 사이의 경쟁 상태가 없다.
    폴더에 쓸 수 없으면 PermissionError/OSError가 그대로 올라간다.
    """
    base, ext = os.path.splitext(path)
    candidate, n = path, 0
    while True:
        try:
            return open(candidate, "x", encoding="utf-8-sig", newline="\r\n"), candidate
        except FileExistsError:
            n += 1
            candidate = f"{base} ({n}){ext}"


def open_output(pdf_path):
    """출력 txt를 PDF 옆에 만들고, 쓰기 불가 폴더면 내 문서 폴더로 대체한다."""
    target = os.path.splitext(pdf_path)[0] + ".txt"
    try:
        return open_unique(target)
    except OSError:
        docs = os.path.join(os.path.expanduser("~"), "Documents")
        fallback = os.path.join(docs, os.path.basename(target))
        print(f"PDF 폴더에 쓸 수 없어 내 문서 폴더에 저장합니다: {docs}")
        return open_unique(fallback)


class OcrSlot:
    """이름 있는 뮤텍스로 OCR 동시 실행을 1개로 제한한다.

    PDF 여러 개를 한꺼번에 우클릭 변환하면 파일 수만큼 프로세스가 뜨는데,
    엔진(DLL+모델 약 110MB)을 전부 동시에 올리지 않도록 차례로 실행한다.
    보유 프로세스가 죽으면 OS가 뮤텍스를 버려진 상태로 넘겨주므로 영구 대기는 없다.
    """

    def __enter__(self):
        import ctypes
        self._k32 = ctypes.WinDLL("kernel32", use_last_error=True)
        self._handle = self._k32.CreateMutexW(None, False, MUTEX_NAME)
        if not self._handle:
            return self  # 뮤텍스 생성 실패 시 제한 없이 진행
        WAIT_OBJECT_0, WAIT_ABANDONED, INFINITE = 0x0, 0x80, 0xFFFFFFFF
        rc = self._k32.WaitForSingleObject(self._handle, 0)
        if rc not in (WAIT_OBJECT_0, WAIT_ABANDONED):
            print("다른 변환 작업이 진행 중입니다. 차례를 기다리는 중...")
            self._k32.WaitForSingleObject(self._handle, INFINITE)
        return self

    def __exit__(self, *exc):
        if self._handle:
            self._k32.ReleaseMutex(self._handle)
            self._k32.CloseHandle(self._handle)
        return False


def prepare_image(img):
    """렌더링된 페이지를 OneOCR 입력 규격(한 변 50~10000px)에 맞춘다.

    맞출 수 없는 극단적 비율이면 (None, 사유)를 돌려준다.
    """
    import math
    from PIL import Image

    w, h = img.size
    if max(w, h) > MAX_SIDE:
        scale = MAX_SIDE / max(w, h)
        w, h = max(round(w * scale), 1), max(round(h * scale), 1)
    if min(w, h) < MIN_SIDE:
        scale = MIN_SIDE / min(w, h)
        w, h = math.ceil(w * scale), math.ceil(h * scale)
        if max(w, h) > ENGINE_MAX:
            return None, "페이지 비율이 극단적이어서 OCR 불가"
    if (w, h) != img.size:
        img = img.resize((w, h), Image.Resampling.LANCZOS)
    # oneocr 1.0.12의 recognize_pil은 BGRA 변환이 무변환(no-op) 버그라
    # 엔진에 R/B가 뒤바뀐 채 전달된다. 미리 R/B를 바꿔 실제 BGRA가 가도록 보정.
    r, g, b = img.split()
    return Image.merge("RGB", (b, g, r)), None


class OneOcrBackend:
    """1순위: 윈도우 캡처 도구의 OneOCR 엔진 (역공학 바인딩)."""

    name = "OneOCR"

    def __init__(self):
        import oneocr
        self.engine = oneocr.OcrEngine()

    def recognize(self, img):
        """(텍스트, 오류) 튜플을 돌려준다. 오류가 None이 아니면 페이지 실패."""
        img, skip_reason = prepare_image(img)
        if img is None:
            return "", skip_reason
        result = self.engine.recognize_pil(img)
        return (result.get("text") or "").strip(), result.get("error")


class RapidOcrBackend:
    """백업: RapidOCR + PP-OCRv5 한국어 인식 모델 (ONNX Runtime, 완전 로컬).

    검출은 기본 ch_PP-OCRv4_det 사용 — 실측에서 multi(v3)·v5 det보다
    한국어 문서를 라인 단위로 훨씬 안정적으로 잡는다.

    실행 장치: DirectML(DX12 GPU — NVIDIA/AMD/인텔 모두 해당)이 가능하고
    문서가 길면 GPU, 아니면 CPU. 이 PC(Iris Xe) 실측: CPU 3.2초/페이지,
    DirectML 1.65초/페이지 — 단 첫 실행 셰이더 컴파일 ~30초 때문에
    약 20페이지부터 GPU가 이득. PDFOCR_RAPIDOCR_DEVICE=cpu|gpu 로 강제 가능.
    """

    DML_MIN_PAGES = 20

    def __init__(self, page_count=None):
        use_dml = self._should_use_dml(page_count)
        try:
            self.engine = self._build(use_dml)
        except Exception:
            if not use_dml:
                raise
            self.engine = self._build(False)  # GPU 초기화 실패 시 CPU로
            use_dml = False
        self.name = f"RapidOCR (PP-OCRv5 korean, {'DirectML GPU' if use_dml else 'CPU'})"

    @staticmethod
    def _build(use_dml):
        from rapidocr import RapidOCR
        from rapidocr.utils.typings import LangRec, OCRVersion
        return RapidOCR(params={
            "Rec.lang_type": LangRec.KOREAN,
            "Rec.ocr_version": OCRVersion.PPOCRV5,
            # 중국어 학습 방향 분류기가 정상 한국어 줄을 180° 회전으로 오판해
            # 인식을 망가뜨리는 것을 실측으로 확인 — 비활성화
            "Global.use_cls": False,
            "Global.log_level": "warning",
            "EngineConfig.onnxruntime.use_dml": use_dml,
        })

    @classmethod
    def _should_use_dml(cls, page_count):
        forced = os.environ.get("PDFOCR_RAPIDOCR_DEVICE", "").lower()
        if forced == "cpu":
            return False
        try:
            import onnxruntime as ort
            available = "DmlExecutionProvider" in ort.get_available_providers()
        except ImportError:
            available = False
        if forced in ("gpu", "dml"):
            return available
        # 자동: DML 가능 + 실제 GPU 존재 + 워밍업 비용을 상쇄할 만큼 긴 문서
        return (available
                and page_count is not None and page_count >= cls.DML_MIN_PAGES
                and cls._has_real_gpu())

    @staticmethod
    def _has_real_gpu():
        """가상/원격 디스플레이 어댑터만 있는 환경(VM, RDP)에서는 DML이 WARP
        소프트웨어 렌더러로 떨어져 CPU보다 느릴 수 있으므로 실제 GPU를 확인한다."""
        import re
        import subprocess
        try:
            cp = subprocess.run(
                ["powershell", "-NoProfile", "-Command",
                 "(Get-CimInstance Win32_VideoController).Name"],
                capture_output=True, text=True, timeout=30,
                creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        except (OSError, subprocess.SubprocessError):
            return False
        fake = re.compile(r"Microsoft Basic|Remote|Virtual|VMware|VBox|Hyper-V", re.I)
        return any(name.strip() and not fake.search(name)
                   for name in (cp.stdout or "").splitlines())

    def recognize(self, img):
        import numpy as np
        w, h = img.size
        if max(w, h) > MAX_SIDE:
            from PIL import Image
            scale = MAX_SIDE / max(w, h)
            img = img.resize((max(round(w * scale), 1), max(round(h * scale), 1)),
                             Image.Resampling.LANCZOS)
        bgr = np.asarray(img)[:, :, ::-1]  # RapidOCR은 cv2 관례(BGR) 입력
        result = self.engine(bgr)
        return "\n".join(result.txts or []).strip(), None


def load_engine(page_count=None):
    """OneOCR → 엔진 파일 자동 복구 후 재시도 → RapidOCR 순으로 폴백한다.

    PDFOCR_FORCE_ENGINE=rapidocr 환경 변수로 백업 엔진을 강제할 수 있다(테스트·비교용).
    page_count는 RapidOCR의 CPU/GPU 자동 선택에 쓰인다.
    """
    if os.environ.get("PDFOCR_FORCE_ENGINE", "").lower() == "rapidocr":
        print("PDFOCR_FORCE_ENGINE=rapidocr — 백업 엔진을 강제 사용합니다.")
        return RapidOcrBackend(page_count)

    try:
        ensure_engine_files()
        return OneOcrBackend()
    except Exception as e:
        print(f"OneOCR 로딩 실패: {e}")

    print("윈도우 앱 패키지에서 엔진 파일 복구를 시도합니다...")
    if restore_engine_files():
        try:
            return OneOcrBackend()
        except Exception as e:
            print(f"복구 후에도 OneOCR 로딩 실패: {e}")

    print("백업 엔진 RapidOCR(PP-OCRv5 한국어)로 전환합니다.")
    return RapidOcrBackend(page_count)


def ocr_pdf(pdf_path):
    import pymupdf
    from PIL import Image

    pdf_path = os.path.abspath(pdf_path)
    if not os.path.isfile(pdf_path):
        raise FileNotFoundError(f"파일이 없습니다: {pdf_path}")

    print(f"PDF 열기: {pdf_path}")
    doc = pymupdf.open(pdf_path)
    if doc.needs_pass:
        raise RuntimeError("암호로 보호된 PDF입니다. 암호 해제 후 다시 시도해 주세요.")
    total = doc.page_count
    if total == 0:
        raise RuntimeError("페이지가 없는 PDF입니다 (파일이 손상되었을 수 있습니다).")

    # OCR 전에 출력 파일부터 확보해, 변환을 다 끝낸 뒤 저장에 실패하는 일이 없게 한다
    out_file, out_path = open_output(pdf_path)

    with out_file, OcrSlot():
        print(f"총 {total}페이지, OCR 엔진 로딩 중...")
        backend = load_engine(total)
        print(f"사용 엔진: {backend.name}")
        out_file.write(f"[OCR 엔진: {backend.name}]\n\n")

        zoom = RENDER_DPI / 72.0
        matrix = pymupdf.Matrix(zoom, zoom)
        t0 = time.time()
        failed = 0
        for i, page in enumerate(doc, start=1):
            pix = page.get_pixmap(matrix=matrix, colorspace=pymupdf.csRGB, alpha=False)
            img = Image.frombytes("RGB", (pix.width, pix.height), pix.samples)
            text, error = backend.recognize(img)
            if error:
                failed += 1
                text = f"[OCR 실패: {error}]"
                print(f"  [{i}/{total}] 실패: {error}")
            else:
                print(f"  [{i}/{total}] 완료 ({len(text)}자)")
            if i > 1:
                out_file.write("\n\n")
            out_file.write(f"===== 페이지 {i} / {total} =====\n{text}")
            out_file.flush()
        doc.close()

    elapsed = time.time() - t0
    print(f"\n저장 완료: {out_path}  ({elapsed:.1f}초)")
    if failed:
        print(f"주의: {failed}개 페이지는 OCR에 실패했습니다 (본문에 표시됨).")
    return out_path


def install():
    """HKCU에 .pdf 우클릭 메뉴를 등록한다 (관리자 권한 불필요)."""
    import winreg

    if not os.path.isfile(VENV_PYTHON):
        raise FileNotFoundError(f"venv 파이썬이 없습니다: {VENV_PYTHON}")
    ensure_engine_files()

    command = f'"{VENV_PYTHON}" "{SCRIPT_PATH}" "%1"'
    with winreg.CreateKey(winreg.HKEY_CURRENT_USER, MENU_KEY) as key:
        winreg.SetValueEx(key, None, 0, winreg.REG_SZ, MENU_LABEL)
        winreg.SetValueEx(key, "Icon", 0, winreg.REG_SZ, "imageres.dll,-102")
        # 기본(Document) 모델은 16개 이상 다중 선택 시 메뉴를 숨긴다 → 한도를 ~100개로
        winreg.SetValueEx(key, "MultiSelectModel", 0, winreg.REG_SZ, "Player")
    with winreg.CreateKey(winreg.HKEY_CURRENT_USER, MENU_KEY + r"\command") as key:
        winreg.SetValueEx(key, None, 0, winreg.REG_SZ, command)

    print("우클릭 컨텍스트 메뉴 등록 완료!")
    print(f'  메뉴 이름: {MENU_LABEL}')
    print(f"  실행 명령: {command}")
    print("\nPDF 파일을 우클릭하면 메뉴가 보입니다.")
    print("(윈도우 11에서는 [추가 옵션 표시]를 누르면 나타납니다)")
    print("제거하려면:  python pdfocr_local.py --uninstall")


def uninstall():
    import winreg

    try:
        winreg.DeleteKey(winreg.HKEY_CURRENT_USER, MENU_KEY + r"\command")
        winreg.DeleteKey(winreg.HKEY_CURRENT_USER, MENU_KEY)
        print("컨텍스트 메뉴를 제거했습니다.")
    except FileNotFoundError:
        print("등록된 컨텍스트 메뉴가 없습니다.")


def main():
    args = sys.argv[1:]
    try:
        if not args:
            install()
        elif args[0] == "--uninstall":
            uninstall()
        else:
            ocr_pdf(args[0])
            time.sleep(3)  # 창이 바로 닫히지 않게 결과를 잠시 보여준다
    except Exception:
        traceback.print_exc()
        if sys.stdin is not None and sys.stdin.isatty():
            print("\n오류가 발생했습니다. Enter를 누르면 닫힙니다.")
            try:
                input()
            except EOFError:
                pass
        sys.exit(1)


if __name__ == "__main__":
    main()
