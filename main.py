from __future__ import annotations

import base64
import json
import os
import re
import sys
import urllib.error
import urllib.request
from dataclasses import dataclass
from typing import Any

GROQ_URL = "https://api.groq.com/openai/v1/chat/completions"
GITHUB_API = "https://api.github.com"
MODEL = os.getenv("GROQ_MODEL", "llama-3.3-70b-versatile")
TIMEOUT = 90

@dataclass(frozen=True)
class Agent:
    name: str
    role: str
    instruction: str

AGENTS = [
    Agent("Atlas", "Architect", "Plan the system architecture and split the work into clear components."),
    Agent("Pixel", "Frontend Lead", "Design the user interface and its interaction flow."),
    Agent("Nexus", "Backend Lead", "Design backend logic, APIs, and application structure."),
    Agent("Schema", "Database Expert", "Plan data models, persistence, and validation."),
    Agent("Aura", "UI/UX Designer", "Improve usability, accessibility, and visual consistency."),
    Agent("Shield", "Security Specialist", "Identify security risks and propose safe mitigations."),
    Agent("Deploy", "DevOps Engineer", "Plan configuration, startup, deployment, and environment setup."),
    Agent("BugHunter", "QA Tester", "Find edge cases and define practical tests."),
    Agent("Turbo", "Optimizer", "Improve performance and reduce unnecessary complexity."),
    Agent("Scribe", "Documenter", "Make setup and usage instructions clear."),
    Agent("Retro", "Compatibility Engineer", "Consider backward compatibility and maintainability."),
    Agent("Chief", "Project Manager", "Combine the team's work into one coherent, complete deliverable."),
]

def request_json(url: str, payload: dict[str, Any], headers: dict[str, str]) -> dict[str, Any]:
    data = json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(url, data=data, headers=headers, method="POST")
    try:
        with urllib.request.urlopen(req, timeout=TIMEOUT) as response:
            return json.loads(response.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        detail = exc.read().decode("utf-8", errors="replace")
        raise RuntimeError(f"HTTP {exc.code}: {detail[:1200]}") from exc
    except urllib.error.URLError as exc:
        raise RuntimeError(f"Network error: {exc.reason}") from exc

def ask_groq(api_key: str, system_prompt: str, user_prompt: str) -> str:
    result = request_json(
        GROQ_URL,
        {"model": MODEL, "temperature": 0.25,
         "messages": [{"role": "system", "content": system_prompt},
                      {"role": "user", "content": user_prompt}]},
        {"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"},
    )
    try:
        return result["choices"][0]["message"]["content"].strip()
    except (KeyError, IndexError, TypeError) as exc:
        raise RuntimeError("Groq returned an unexpected response.") from exc

def run_team(api_key: str, goal: str) -> str:
    notes: list[str] = []
    for agent in AGENTS[:-1]:
        print(f"\n[{agent.name} / {agent.role}] çalışıyor...")
        context = "\n\n".join(notes[-5:]) or "Henüz ekip notu yok."
        answer = ask_groq(
            api_key,
            f"You are {agent.name}, the {agent.role} in a software engineering team. "
            f"{agent.instruction} Be concrete and concise. Do not claim you executed code "
            "or changed GitHub.",
            f"PROJECT GOAL:\n{goal}\n\nRECENT TEAM NOTES:\n{context}",
        )
        notes.append(f"{agent.name} ({agent.role}):\n{answer}")
    print("\n[Chief / Project Manager] son çıktıyı hazırlıyor...")
    team_notes = "\n\n".join(notes)
    return ask_groq(
        api_key,
        "You are Chief, the final engineer in a 12-agent software team. "
        "Produce the complete requested file content only. No Markdown fences or "
        "explanations outside the file. Incorporate security and testing notes. "
        "Never include API keys, passwords, or other secrets.",
        f"PROJECT GOAL:\n{goal}\n\nTEAM REVIEWS:\n{team_notes}\n\n"
        "Return the complete content for the single requested file.",
    )

def validate_path(path: str) -> str:
    path = path.strip().replace("\\", "/")
    if not path or path.startswith("/") or any(part in {"", ".", ".."} for part in path.split("/")):
        raise ValueError("Geçersiz dosya yolu.")
    blocked = {".env", ".env.local", ".env.production", "id_rsa", "id_ed25519"}
    if path.split("/")[-1].lower() in blocked or path.lower().endswith((".pem", ".key", ".p12")):
        raise ValueError("Gizli anahtar veya kimlik bilgisi dosyası gönderilemez.")
    if not re.fullmatch(r"[A-Za-z0-9_./-]+", path):
        raise ValueError("Dosya yolu yalnızca harf, rakam, _, -, / ve . içerebilir.")
    return path

def github_request(token: str, method: str, url: str, payload: dict[str, Any] | None = None) -> dict[str, Any]:
    headers = {"Authorization": f"Bearer {token}",
               "Accept": "application/vnd.github+json",
               "X-GitHub-Api-Version": "2022-11-28",
               "User-Agent": "CodeHive-12-Agent"}
    data = json.dumps(payload).encode("utf-8") if payload is not None else None
    req = urllib.request.Request(url, data=data, headers=headers, method=method)
    try:
        with urllib.request.urlopen(req, timeout=TIMEOUT) as response:
            raw = response.read().decode("utf-8")
            return json.loads(raw) if raw else {}
    except urllib.error.HTTPError as exc:
        detail = exc.read().decode("utf-8", errors="replace")
        raise RuntimeError(f"GitHub HTTP {exc.code}: {detail[:1200]}") from exc
    except urllib.error.URLError as exc:
        raise RuntimeError(f"GitHub network error: {exc.reason}") from exc

def push_file(token: str, repo: str, path: str, content: str) -> str:
    if not re.fullmatch(r"[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+", repo):
        raise ValueError("Depo adı owner/repo biçiminde olmalı.")
    url = f"{GITHUB_API}/repos/{repo}/contents/{path}"
    current = None
    try:
        current = github_request(token, "GET", url)
    except RuntimeError as exc:
        if "GitHub HTTP 404" not in str(exc):
            raise
    payload: dict[str, Any] = {
        "message": f"CodeHive: {'update' if current else 'add'} {path}",
        "content": base64.b64encode(content.encode("utf-8")).decode("ascii"),
    }
    if current and current.get("sha"):
        payload["sha"] = current["sha"]
    result = github_request(token, "PUT", url, payload)
    return result.get("content", {}).get("html_url", f"https://github.com/{repo}/blob/main/{path}")

def main() -> int:
    groq_key = os.getenv("GROQ_API_KEY", "").strip()
    github_token = os.getenv("GITHUB_TOKEN", "").strip()
    repo = os.getenv("GITHUB_REPOSITORY", "").strip()
    if not groq_key or not github_token or not repo:
        print("GROQ_API_KEY, GITHUB_TOKEN ve GITHUB_REPOSITORY ortam değişkenlerini ayarla.")
        return 2
    print("CODEHIVE | 12 AI Agent")
    print(f"Model: {MODEL} | Depo: {repo}")
    goal = input("\nYapılacak projeyi tarif et: ").strip()
    if not goal:
        print("Proje açıklaması boş olamaz.")
        return 2
    path = validate_path(input("GitHub dosya yolu (örn. app.py): "))
    try:
        content = run_team(groq_key, goal)
        if not content:
            raise RuntimeError("Chief boş çıktı üretti.")
        print("\nDosya GitHub'a gönderiliyor...")
        print(f"Tamamlandı: {push_file(github_token, repo, path, content)}")
        return 0
    except (RuntimeError, ValueError) as exc:
        print(f"Hata: {exc}", file=sys.stderr)
        return 1

if __name__ == "__main__":
    raise SystemExit(main())
