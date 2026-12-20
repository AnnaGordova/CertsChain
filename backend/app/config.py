from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

ROOT_DIR = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=ROOT_DIR / ".env", env_file_encoding="utf-8", extra="ignore")

    database_url: str = "postgresql+psycopg://certchain:certchain@localhost:5432/certchain"
    jwt_secret: str = "dev-only-secret-change-me-in-env-file-0123456789"
    jwt_expire_minutes: int = 8 * 60
    student_hash_pepper: str = "change-me-too"

    rpc_url: str = "https://ethereum-sepolia-rpc.publicnode.com"
    chain_id: int = 11155111  
    chain_name: str = "Sepolia"
    explorer_url: str = "https://sepolia.etherscan.io"
    registry_address: str = ""

    codecamp_contract_address: str = ""
    linguapro_contract_address: str = ""
    bizschool_contract_address: str = ""

    codecamp_rep_login: str = "codecamp"
    codecamp_rep_password: str = "codecamp123"
    linguapro_rep_login: str = "linguapro"
    linguapro_rep_password: str = "linguapro123"
    bizschool_rep_login: str = "bizschool"
    bizschool_rep_password: str = "bizschool123"

    contracts_build_dir: Path = ROOT_DIR / "contracts" / "build"
    frontend_dir: Path = ROOT_DIR / "frontend"

    def company_value(self, company_code: str, name: str) -> str:
        """company_value('codecamp', 'contract_address') -> settings.codecamp_contract_address"""
        return getattr(self, f"{company_code}_{name}")


settings = Settings()
