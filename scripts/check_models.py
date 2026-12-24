"""Day 0. Confirm the local models answer: Ollama LLM (Hindi, Maithili, tool calling) and local SAM.

Prereqs: `ollama serve` running and `ollama pull $LLM_MODEL`. Results go into DECISIONS.md.
Usage:
    python scripts/check_models.py                      # LLM checks only
    python scripts/check_models.py data/samples/x.jpg   # + vision (Grounding DINO boxes -> SAM masks)
"""

import os
import sys
import time

from dotenv import load_dotenv
from openai import OpenAI

load_dotenv()

client = OpenAI(
    api_key=os.getenv("LLM_API_KEY", "ollama"),
    base_url=os.getenv("LLM_BASE_URL", "http://localhost:11434/v1"),
)
LLM = os.getenv("LLM_MODEL", "qwen2.5:14b")
EDGE_LLM = os.getenv("EDGE_LLM_MODEL", "qwen2.5:7b")

PROMPTS = {
    "hindi": "बाढ़ में सबसे नज़दीकी सुरक्षित जगह कैसे ढूँढें? दो वाक्यों में बताइए।",
    "maithili": "बाढ़ मे सबसँ लग सुरक्षित जगह कोना ताकब? दू वाक्य मे कहू।",
}

TOOL = {
    "type": "function",
    "function": {
        "name": "find_safe_route",
        "description": "Find the nearest reachable shelter avoiding flooded roads.",
        "parameters": {
            "type": "object",
            "properties": {"lat": {"type": "number"}, "lon": {"type": "number"}},
            "required": ["lat", "lon"],
        },
    },
}


def chat(label: str, model: str, **kwargs) -> None:
    t0 = time.time()
    try:
        r = client.chat.completions.create(model=model, **kwargs)
        msg = r.choices[0].message
        print(f"[OK] {label} [{model}] ({time.time() - t0:.1f}s)")
        print("     text:", (msg.content or "")[:300])
        if getattr(msg, "tool_calls", None):
            print("     tool_calls:", [(t.function.name, t.function.arguments) for t in msg.tool_calls])
    except Exception as e:  # report and continue so every check runs
        print(f"[FAIL] {label} [{model}]: {e}", file=sys.stderr)


for lang, text in PROMPTS.items():
    chat(f"llm {lang}", LLM, messages=[{"role": "user", "content": text}])

chat(
    "llm tool calling",
    LLM,
    messages=[{"role": "user", "content": "I am at 26.05, 86.25. Where is a safe place?"}],
    tools=[TOOL],
)
chat("edge llm hindi", EDGE_LLM, messages=[{"role": "user", "content": PROMPTS["hindi"]}])


# Vision: text prompt -> boxes (Grounding DINO) -> masks (SAM), all local via transformers.
CONCEPTS = ["water", "person", "cow", "roof"]


def check_vision(path: str) -> None:
    try:
        import torch
        from PIL import Image
        from transformers import (
            AutoModelForZeroShotObjectDetection,
            AutoProcessor,
            SamModel,
            SamProcessor,
        )
    except ImportError as e:
        print(f"[FAIL] vision deps missing ({e}); pip install -r requirements-vision.txt", file=sys.stderr)
        return

    device = os.getenv("VISION_DEVICE") or ("mps" if torch.backends.mps.is_available() else "cpu")
    det_id = os.getenv("VISION_DETECTOR_MODEL", "IDEA-Research/grounding-dino-tiny")
    seg_id = os.getenv("VISION_SEGMENTER_MODEL", "facebook/sam-vit-base")
    image = Image.open(path).convert("RGB")

    t0 = time.time()
    det_proc = AutoProcessor.from_pretrained(det_id)
    det = AutoModelForZeroShotObjectDetection.from_pretrained(det_id).to(device)
    seg_proc = SamProcessor.from_pretrained(seg_id)
    seg = SamModel.from_pretrained(seg_id).to(device)
    print(f"[OK] vision models loaded on {device} ({time.time() - t0:.1f}s)")

    for concept in CONCEPTS:  # one concept per pass keeps labels unambiguous
        t0 = time.time()
        try:
            inputs = det_proc(images=image, text=f"{concept}.", return_tensors="pt").to(device)
            with torch.no_grad():
                out = det(**inputs)
            res = det_proc.post_process_grounded_object_detection(
                out, inputs.input_ids, threshold=0.3, text_threshold=0.25,
                target_sizes=[image.size[::-1]],
            )[0]
            boxes = res["boxes"].cpu().tolist()
            scores = [round(s, 2) for s in res["scores"].cpu().tolist()]
            if not boxes:
                print(f"[OK] vision {concept} ({time.time() - t0:.1f}s): 0 objects")
                continue
            s_in = seg_proc(image, input_boxes=[boxes], return_tensors="pt")
            s_in = {k: (v.float() if v.is_floating_point() else v).to(device) for k, v in s_in.items()}
            with torch.no_grad():
                s_out = seg(**s_in, multimask_output=False)
            masks = seg_proc.image_processor.post_process_masks(
                s_out.pred_masks.cpu(), s_in["original_sizes"].cpu(), s_in["reshaped_input_sizes"].cpu()
            )[0]
            areas = [round(float(m.float().mean()), 3) for m in masks[:, 0]]
            print(f"[OK] vision {concept} ({time.time() - t0:.1f}s): {len(boxes)} objects, "
                  f"box conf {scores[:5]}, mask area frac {areas[:5]}")
        except Exception as e:
            print(f"[FAIL] vision {concept}: {e}", file=sys.stderr)


if len(sys.argv) > 1:
    check_vision(sys.argv[1])
else:
    print("[SKIP] vision: pass a flood photo, e.g. python scripts/check_models.py data/samples/flood.jpg")
