import json
import logging
from typing import Any

from web3 import Web3
from web3.contract import Contract
from web3.logs import DISCARD

from ..companies import COMPANIES
from ..config import settings

log = logging.getLogger("blockchain")


class BlockchainError(Exception):
    pass


def to_bytes32(hex_str: str) -> bytes:
    return bytes.fromhex(hex_str.removeprefix("0x"))


class BlockchainClient:
    def __init__(self) -> None:
        self.w3: Web3 | None = None
        self.registry: Contract | None = None
        self.companies: dict[str, Contract] = {}

    def start(self, w3: Web3 | None = None) -> None:
        self.w3 = w3 or Web3(Web3.HTTPProvider(settings.rpc_url, request_kwargs={"timeout": 30}))
        if settings.registry_address:
            self.registry = self._contract("CertificateRegistry", settings.registry_address)
        for code, company in COMPANIES.items():
            address = settings.company_value(code, "contract_address")
            if not address:
                log.warning("Компания %s: не задан адрес контракта — выдача недоступна", code)
                continue
            self.companies[code] = self._contract(company.contract_name, address)
        log.info("Блокчейн: %s, компаний подключено: %d", settings.rpc_url, len(self.companies))

    @staticmethod
    def _artifact(name: str) -> dict:
        path = settings.contracts_build_dir / f"{name}.json"
        return json.loads(path.read_text(encoding="utf-8"))

    def _contract(self, name: str, address: str) -> Contract:
        return self.w3.eth.contract(address=Web3.to_checksum_address(address), abi=self._artifact(name)["abi"])

    def _company(self, code: str) -> Contract:
        if code not in self.companies:
            raise BlockchainError(f"Контракт компании {code} не настроен (проверьте .env)")
        return self.companies[code]

    def owner(self, company_code: str) -> str:
        return self._company(company_code).functions.owner().call()

    def issue_tx(self, company_code: str, cert_hash: str, student_hash: str,
                 course_name: str, field_args: list[Any]) -> dict:
        contract = self._company(company_code)
        args = [to_bytes32(cert_hash), to_bytes32(student_hash), course_name, *field_args]
        return {"to": contract.address, "data": contract.encode_abi("issueCertificate", args=args),
                "from_wallet": self.owner(company_code), "chain_id": settings.chain_id}

    def find_issued(self, company_code: str, tx_hash: str, cert_hash: str) -> int:
        contract = self._company(company_code)
        try:
            receipt = self.w3.eth.wait_for_transaction_receipt(tx_hash, timeout=180)
        except Exception as exc:
            raise BlockchainError(f"Транзакция {tx_hash} не подтверждена: {exc}") from exc
        if receipt.status != 1:
            raise BlockchainError(f"Транзакция {tx_hash} отклонена сетью")
        for event in contract.events.CertificateIssued().process_receipt(receipt, errors=DISCARD):
            if event.address == contract.address and "0x" + bytes(event["args"]["certHash"]).hex() == cert_hash:
                return int(event["args"]["id"])
        raise BlockchainError("В транзакции нет выдачи этого сертификата")

    def read_certificate(self, company_code: str, onchain_id: int) -> tuple:
        """Структура Certificate из контракта компании (кортеж в порядке полей структуры)."""
        return tuple(self._company(company_code).functions.getCertificate(onchain_id).call())

    def registry_verify(self, cert_hash: str) -> dict:
        if self.registry is None:
            raise BlockchainError("Адрес реестра не настроен")
        exists, issuer, local_id, s_hash, issued_at = self.registry.functions.verify(to_bytes32(cert_hash)).call()
        return {
            "exists": exists,
            "issuer": issuer,
            "local_id": local_id,
            "student_hash": "0x" + bytes(s_hash).hex(),
            "issued_at": issued_at,
        }

    def contract_address(self, company_code: str) -> str | None:
        c = self.companies.get(company_code)
        return c.address if c else None

    def tx_url(self, tx_hash: str | None) -> str | None:
        return f"{settings.explorer_url}/tx/{tx_hash}" if tx_hash and settings.explorer_url else None

    def address_url(self, address: str | None) -> str | None:
        return f"{settings.explorer_url}/address/{address}" if address and settings.explorer_url else None


chain = BlockchainClient()