#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import os
import re
import requests
from flask import Flask, render_template, request

app = Flask(__name__)

VK_API_VERSION = "5.199"
VK_TOKEN = os.getenv("VK_SERVICE_TOKEN")  # сервисный ключ
VK_API_URL = "https://api.vk.com/method/"

# ---------- утилиты ----------

def parse_vk_url(url: str):
    """
    Возвращает:
    type: video | post | clip | unknown
    owner_id, item_id
    """
    url = url.strip()

    # video
    m = re.search(r'video(-?\d+)_(\d+)', url)
    if m:
        return {"type": "video", "owner_id": m.group(1), "item_id": m.group(2)}

    # clip
    m = re.search(r'clip(-?\d+)_(\d+)', url)
    if m:
        return {"type": "clip", "owner_id": m.group(1), "item_id": m.group(2)}

    # wall post
    m = re.search(r'wall(-?\d+)_(\d+)', url)
    if m:
        return {"type": "post", "owner_id": m.group(1), "item_id": m.group(2)}

    return {"type": "unknown"}

# ---------- VK ----------

def vk_api(method: str, params: dict):
    params.update({
        "access_token": VK_TOKEN,
        "v": VK_API_VERSION
    })
    r = requests.get(VK_API_URL + method, params=params, timeout=20)
    r.raise_for_status()
    return r.json()

def fetch_video_views(owner_id, video_id):
    data = vk_api("video.get", {
        "owner_id": owner_id,
        "videos": f"{owner_id}_{video_id}"
    })

    items = data.get("response", {}).get("items", [])
    if not items:
        return None

    return items[0].get("views")

# ---------- Flask ----------

@app.route("/", methods=["GET", "POST"])
def index():
    result = None
    error = None

    if request.method == "POST":
        url = request.form.get("url", "").strip()
        parsed = parse_vk_url(url)

        if parsed["type"] == "video":
            try:
                views = fetch_video_views(parsed["owner_id"], parsed["item_id"])
                if views is None:
                    error = "VK API не возвращает просмотры для этого видео"
                else:
                    result = f"{views:,}".replace(",", " ")
            except Exception:
                error = "Ошибка запроса к VK API"

        elif parsed["type"] == "post":
            error = "VK не предоставляет количество просмотров постов через API"

        elif parsed["type"] == "clip":
            error = "VK не предоставляет просмотры клипов для внешних сервисов"

        else:
            error = "Не удалось распознать ссылку VK"

    return render_template("index.html", result=result, error=error)

if __name__ == "__main__":
    app.run(debug=True)
