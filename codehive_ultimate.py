import streamlit as st
from github import Github
from github.GithubException import GithubException


# --- 1. AJAN SINIFI ---
class AIAgent:
    def __init__(self, name, role, expertise, file_ext):
        self.name = name
        self.role = role
        self.expertise = expertise
        self.file_ext = file_ext

    def generate_code(self, project_name):
        """Rolüne göre temel kod iskeleti üretir."""
        if self.role == "Frontend Lead":
            return f"<html><body><h1>{project_name}</h1><p>UI Hazır.</p></body></html>"
        elif self.role == "Backend Lead":
            return "def start():\n    user_input = input('Veri: ')\n    print(user_input)"
        elif self.role == "Database Expert":
            return f"CREATE TABLE {project_name.lower()}_data (id INT, content TEXT);"
        elif self.role == "DevOps Engineer":
            return f"version: '3'\nservices:\n  app:\n    image: {project_name.lower()}"
        return f"# {self.role} tarafından hazırlanan dosya.\n# Proje: {project_name}"

    def review_code(self, code, author_name):
        """Kodu basit kurallarla inceleyip yorum yapar."""
        issues = []
        if self.expertise == "security" and "input" in code:
            issues.append(f"⚠️ GÜVENLİK: {author_name}, girdi doğrulaması eksik!")
        if self.expertise == "optimization" and "for i in range(1000)" in code:
            issues.append("🚀 PERFORMANS: Gereksiz döngü tespit edildi.")
        if self.expertise == "qa" and "test" not in code.lower():
            issues.append("🐛 QA: Test senaryoları bulunamadı.")

        return "\n".join(issues) if issues else f"✅ {self.name}: Kod temiz."

    def fix_code(self, code, feedback):
        """Sınırlı örnek düzeltme; güvenli olmayan otomatik dönüşüm yapmaz."""
        if "GÜVENLİK" in feedback:
            return (
                "# SECURITY REVIEW REQUIRED: validate and sanitize user input.\n"
                + code
            )
        return code


# --- 2. GITHUB YÖNETİCİSİ ---
class GitHubManager:
    def __init__(self, token, repo_name):
        try:
            self.g = Github(token)
            self.repo = self.g.get_repo(repo_name)
            st.success(f"✅ '{repo_name}' reposuna bağlanıldı.")
        except Exception as exc:
            st.error(f"❌ Bağlantı hatası: {exc}")
            self.repo = None

    def upload_project(self, files_dict, discussion_log):
        if not self.repo:
            return

        for filename, content in files_dict.items():
            full_content = (
                f"--- CODEHIVE AI LOG ---\n"
                f"{discussion_log.get(filename, '')}\n\n{content}"
            )
            try:
                existing = self.repo.get_contents(filename)
            except GithubException as exc:
                if exc.status != 404:
                    st.error(f"❌ {filename} kontrol edilemedi: {exc}")
                    continue
                try:
                    self.repo.create_file(
                        filename,
                        "CodeHive Ultimate: yeni dosya",
                        full_content,
                    )
                    st.info(f"📤 Yüklendi: {filename}")
                except GithubException as upload_error:
                    st.error(f"❌ {filename} yüklenemedi: {upload_error}")
                continue

            try:
                self.repo.update_file(
                    filename,
                    "CodeHive Ultimate: dosya güncellemesi",
                    full_content,
                    existing.sha,
                )
                st.info(f"📤 Güncellendi: {filename}")
            except GithubException as upload_error:
                st.error(f"❌ {filename} güncellenemedi: {upload_error}")


# --- 3. STREAMLIT ARAYÜZÜ ---
st.set_page_config(page_title="CodeHive Ultimate", layout="wide")
st.title("🚀 CodeHive Ultimate: 12 Ajanlı AI Geliştirme Ekibi")

with st.sidebar:
    st.header("Ayarlar")
    gh_token = st.text_input("GitHub Token", type="password")
    repo_name = st.text_input("Repo Adı (kullanici/repo)")
    project_name = st.text_input("Proje Adı", value="YeniProje")
    start_btn = st.button("Projeyi Başlat")

if start_btn:
    if not gh_token or not repo_name.strip() or not project_name.strip():
        st.warning("Lütfen GitHub Token, repo adı ve proje adını girin.")
    else:
        agents = [
            AIAgent("Atlas", "Architect", "logic", ".md"),
            AIAgent("Pixel", "Frontend Lead", "ui", ".html"),
            AIAgent("Nexus", "Backend Lead", "logic", ".py"),
            AIAgent("Schema", "Database Expert", "db", ".sql"),
            AIAgent("Aura", "UI/UX Designer", "ui", ".css"),
            AIAgent("Shield", "Security Specialist", "security", ".txt"),
            AIAgent("Deploy", "DevOps Engineer", "devops", ".yml"),
            AIAgent("BugHunter", "QA Tester", "qa", ".test.py"),
            AIAgent("Turbo", "Optimizer", "optimization", ".py"),
            AIAgent("Scribe", "Documenter", "docs", ".md"),
            AIAgent("Retro", "Legacy Fixer", "legacy", ".py"),
            AIAgent("Chief", "Project Manager", "management", ".md"),
        ]

        gh_manager = GitHubManager(gh_token, repo_name.strip())

        if gh_manager.repo:
            progress_bar = st.progress(0)
            status_text = st.empty()
            final_files = {}
            all_discussions = {}

            for index, agent in enumerate(agents):
                status_text.text(f"⚙️ {agent.name} çalışıyor...")
                code = agent.generate_code(project_name.strip())
                feedback_log = [f"[{agent.name}]: İlk kod taslağını paylaştı."]

                reviewers = [
                    other for other in agents
                    if other is not agent
                    and other.expertise in {"security", "qa", "optimization"}
                ]

                for reviewer in reviewers:
                    comment = reviewer.review_code(code, agent.name)
                    feedback_log.append(f"[{reviewer.name}]: {comment}")

                    if "⚠️" in comment or "🐛" in comment:
                        status_text.text(
                            f"🔧 {reviewer.name} bulgu bildirdi; "
                            f"{agent.name} için inceleme notu ekleniyor..."
                        )
                        code = agent.fix_code(code, comment)
                        feedback_log.append(
                            f"[{agent.name}]: İnceleme notu eklendi; "
                            "otomatik düzeltme garanti edilmez."
                        )

                filename = f"{agent.name.lower().replace(' ', '_')}{agent.file_ext}"
                final_files[filename] = code
                all_discussions[filename] = "\n".join(feedback_log)
                progress_bar.progress((index + 1) / len(agents))

            status_text.text("📤 GitHub'a yükleniyor...")
            gh_manager.upload_project(final_files, all_discussions)
            st.success(
                "🎉 İşlem tamamlandı. Dosyalar GitHub'a gönderildi; "
                "üretilen kodlar ayrıca test edilmelidir."
            )

            with st.expander("Tartışma loglarını gör"):
                for filename, log in all_discussions.items():
                    st.subheader(filename)
                    st.code(log, language="markdown")
