# backend/orchestrator/config.py
from pydantic_settings import BaseSettings, SettingsConfigDict
from pydantic import Field
from pathlib import Path

class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=str(Path(__file__).resolve().parent.parent / ".env"),  # Look for .env in backend/ directory
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )
    # Storage
    storage_root: str = Field(default="C:\\zorbox_storage")
    jobs_dir: str = Field(default="jobs")
    tmp_dir: str = Field(default="tmp")

    # Upload / Download limit
    max_upload_mb: int = Field(default=10)

    # Allowlist / Blocklist faylları
    allowlist_file: str = Field(default=str(Path(__file__).resolve().parents[1] / "allowlist.txt"))
    blocklist_file: str = Field(default=str(Path(__file__).resolve().parents[1] / "blocklist.txt"))

    # HTTP Client (URL downloader) parametrləri
    http_timeout_sec: int = Field(default=30)
    http_max_retries: int = Field(default=3)

    # DEV TOGGLE: yalnız lokal/devdə istifadə et!
    allow_all_domains: bool = Field(default=False)

    # Sandbox & integrations (enable/URL)
    enable_native_engine: bool = Field(default=True)
    enable_cuckoo: bool = Field(default=False)
    enable_cape: bool = Field(default=False)
    enable_strelka: bool = Field(default=False)

    cuckoo_base_url: str | None = Field(default=None)   # e.g. http://cuckoo:8090
    cape_base_url: str | None = Field(default="http://127.0.0.1:5000/")
    strelka_gateway_url: str | None = Field(default=None) # e.g. http://strelka-gateway:57314
    strelka_api_key: str | None = Field(default=None)    # Optional auth token for Strelka

    # Exports toggles
    enable_pdf_export: bool = Field(default=True)
    enable_stix_export: bool = Field(default=True)
    enable_gemini_summary: bool = Field(default=True)

    # Gemini AI settings
    gemini_api_key: str | None = Field(default=None)  # Set via GEMINI_API_KEY env var (auto-read by pydantic-settings)
    gemini_model: str = Field(default="gemini-1.5-flash")  # Options: "gemini-1.5-flash" (recommended), "gemini-1.5-pro", "gemini-pro"
    
    # Risk aggregation weights (configurable via admin API)
    weight_rule_score: float = Field(default=0.6)
    weight_ai_score: float = Field(default=0.4)
    
    # Admin authentication (simple token-based for MVP)
    admin_token: str | None = Field(default=None)  # Set via ADMIN_TOKEN env var

    def ensure_dirs(self) -> None:
        Path(self.storage_root).mkdir(parents=True, exist_ok=True)
        (Path(self.storage_root) / self.jobs_dir).mkdir(parents=True, exist_ok=True)
        (Path(self.storage_root) / self.tmp_dir).mkdir(parents=True, exist_ok=True)
        (Path(self.storage_root) / "audit_logs").mkdir(parents=True, exist_ok=True)
        (Path(self.storage_root) / "weights").mkdir(parents=True, exist_ok=True)
    
    def load_weights(self) -> dict:
        """Load weights from disk if they exist, otherwise return defaults."""
        weights_file = Path(self.storage_root) / "weights" / "current.json"
        if weights_file.exists():
            try:
                import json
                weights = json.loads(weights_file.read_text(encoding="utf-8"))
                self.weight_rule_score = weights.get("rule_score", 0.6)
                self.weight_ai_score = weights.get("ai_score", 0.4)
            except Exception:
                pass
        return {
            "rule_score": self.weight_rule_score,
            "ai_score": self.weight_ai_score,
        }
    
    def save_weights(self, weights: dict) -> None:
        """Save weights to disk."""
        weights_file = Path(self.storage_root) / "weights" / "current.json"
        import json
        weights_file.write_text(json.dumps(weights, indent=2, ensure_ascii=False), encoding="utf-8")
        self.weight_rule_score = weights.get("rule_score", 0.6)
        self.weight_ai_score = weights.get("ai_score", 0.4)

settings = Settings()
settings.load_weights()  # Load weights on startup
