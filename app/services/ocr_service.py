from pathlib import Path
import json
import uuid
import subprocess
import shutil
from datetime import datetime
from docx import Document

def parse_system_results(txt_path: Path):
    if not txt_path.exists():
        raise FileNotFoundError(f"Missing results: {txt_path}")

    files = []
    all_lines = []
    with txt_path.open("r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            if "\t" not in line:
                continue
            filename, js = line.split("\t", 1)
            items = json.loads(js)

            text_lines = []
            for item in items:
                t = (item.get("transcription") or "").strip()
                if t:
                    text_lines.append(t)
                    all_lines.append(t)

            files.append({"filename": filename, "items": items, "text_lines": text_lines})

    return {"files": files, "all_text_lines": all_lines}


def make_docx(lines, out_path: Path):
    doc = Document()
    for t in lines:
        doc.add_paragraph(t)
    doc.save(out_path)


def run_ocr_job(
    file_bytes: bytes,
    filename: str,
    base_jobs: Path,
    python_path: str,
    predict_script: str,
    det_dir: str,
    rec_dir: str,
    dict_path: str,
    vis_font: str,
    use_gpu: bool = False,
):
    if not filename.lower().endswith((".png", ".jpg", ".jpeg", ".webp")):
        raise ValueError("Upload an image (png/jpg/webp).")

    job_id = str(uuid.uuid4())
    job_dir = base_jobs / job_id
    in_dir = job_dir / "input"
    out_dir = job_dir / "inference_results"
    in_dir.mkdir(parents=True, exist_ok=True)
    out_dir.mkdir(parents=True, exist_ok=True)

    input_path = in_dir / "input.png"
    input_path.write_bytes(file_bytes)

    cmd = [
        python_path, predict_script,
        "--det_model_dir", det_dir,
        "--rec_model_dir", rec_dir,
        "--rec_char_dict_path", dict_path,
        "--image_dir", str(input_path),
        "--use_gpu", "True" if use_gpu else "False",
        "--draw_img_save_dir", str(out_dir),
        "--vis_font_path", vis_font,
    ]

    proc = subprocess.run(cmd, capture_output=True, text=True)
    if proc.returncode != 0:
        raise RuntimeError(f"OCR failed.\nSTDERR:\n{proc.stderr[-2000:]}\nSTDOUT:\n{proc.stdout[-2000:]}")

    results_txt = out_dir / "system_results.txt"
    parsed = parse_system_results(results_txt)

    drawn = None
    for p in out_dir.glob("*.png"):
        if p.name != "input.png":
            drawn = p.name
            break

    docx_path = job_dir / "output.docx"
    make_docx(parsed["all_text_lines"], docx_path)

    # Automatically save a copy to the 'doc' folder for local storage access
    doc_storage = Path("doc")
    doc_storage.mkdir(exist_ok=True)
    
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    # Remove extension from original filename and clean it
    base_name = Path(filename).stem
    local_save_path = doc_storage / f"{base_name}_{timestamp}.docx"
    shutil.copy(docx_path, local_save_path)

    return {
        "job_id": job_id,
        "text": "\n".join(parsed["all_text_lines"]),
        "lines": parsed["all_text_lines"],
        "has_image": drawn is not None,
        "image_url": f"/api/v1/ocr/result/{job_id}/image" if drawn else None,
        "docx_url": f"/api/v1/ocr/result/{job_id}/docx",
        "local_doc_path": str(local_save_path),
        "raw": parsed,
    }
