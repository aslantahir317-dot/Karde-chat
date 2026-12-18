from __future__ import annotations

import os
import time
from getpass import getpass

from github import Github
from github.GithubException import GithubException


class AIAgent:
    """Rule-based review agent (not an LLM-powered agent)."""

    def __init__(self, name: str, role: str, expertise: str):
        self.name = name
        self.role = role
        self.expertise = expertise

    def review_code(self, code_snippet: str, author_name: str) -> str:
        print(f"\n👀 {self.name} ({self.role}), {author_name}'in kodunu inceliyor...")
        time.sleep(0.3)

        if self.expertise == "security" and "input(" in code_snippet:
            return (
                f"⚠️ DİKKAT: {author_name}, kullanıcı girdileri doğrulanmalı "
                "ve güvenli biçimde işlenmeli."
            )
        if self.expertise == "ui" and "<h1>" not in code_snippet:
            return "💡 ÖNERİ: Arayüzde anlamlı bir başlık kullanmayı değerlendirin."
        if self.expertise == "optimization":
            return "🚀 PERFORMANS: Döngüleri ve gereksiz işlemleri gözden geçirin."
        return f"✅ {self.name}: Kural tabanlı kontrolde belirgin sorun bulunmadı."


class GitHubManager:
    def __init__(self, token: str, repo_name: str):
        self.client = Github(token)
        self.repo = self.client.get_repo(repo_name)
        print(f"✅ GitHub bağlantısı başarılı: {repo_name}")

    def upload_with_history(self, filename: str, content: str, history_log: str) -> None:
        full_content = (
            "--- CODEHIVE AI REVIEW HISTORY ---\n"
            f"{history_log}\n\n"
            "--- GENERATED CODE ---\n"
            f"{content}"
        )
        try:
            existing = self.repo.get_contents(filename)
            self.repo.update_file(
                filename,
                "CodeHive: review ve kod güncellemesi",
                full_content,
                existing.sha,
            )
        except GithubException as exc:
            if exc.status != 404:
                raise
            self.repo.create_file(
                filename,
                "CodeHive: ilk review ve kod yüklemesi",
                full_content,
            )
        print(f"📤 {filename} ve inceleme geçmişi GitHub'a yüklendi.")


def start_interactive_codehive() -> None:
    print("--- CODEHIVE v2.0 / KURAL TABANLI REVIEW ---")

    frontend = AIAgent("Pixel", "Frontend Lead", "ui")
    backend = AIAgent("Nexus", "Backend Lead", "logic")
    security = AIAgent("Shield", "Security Specialist", "security")
    optimizer = AIAgent("Turbo", "Optimizer", "optimization")
    manager = AIAgent("Chief", "Project Manager", "management")

    project = input("\nProje adı: ").strip()
    code = input("İncelenecek kodu tek satır olarak gir: ").strip()
    if not project or not code:
        raise ValueError("Proje adı ve kod boş bırakılamaz.")

    token = os.getenv("GITHUB_TOKEN") or getpass("GitHub Token (ekranda görünmez): ")
    repo_name = os.getenv("GITHUB_REPOSITORY") or input(
        "Repo adı (kullanici/repo): "
    ).strip()
    if not token or not repo_name:
        raise ValueError("GitHub token ve depo adı gereklidir.")

    discussion = [
        f"[{backend.name}]: {project} için kod incelemeye alındı.",
        f"[{frontend.name}]: {frontend.review_code(code, backend.name)}",
        f"[{security.name}]: {security.review_code(code, backend.name)}",
        f"[{optimizer.name}]: {optimizer.review_code(code, backend.name)}",
        f"[{manager.name}]: İnceleme tamamlandı. Çıktıyı çalıştırmadan önce kontrol edin.",
    ]
    history_log = "\n".join(discussion)

    github = GitHubManager(token, repo_name)
    github.upload_with_history("codehive_review.txt", code, history_log)


if __name__ == "__main__":
    start_interactive_codehive()
