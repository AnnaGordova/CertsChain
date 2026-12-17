import json
import logging
import threading
import time
from dataclasses import dataclass
from typing import Any

from eth_account import Account
from eth_account.signers.local import LocalAccount
from web3 import Web3
from web3.contract import Contract
from web3.exceptions import Web3RPCError
from web3.logs import DISCARD

from ..companies import COMPANIES
from ..config import settings

log = logging.getLogger("blockchain")


class BlockchainError(Exception):
    pass


@dataclass
class CompanyChain:
    contract: Contract
    account: LocalAccount


def to_bytes32(hex_str: str) -> bytes:
    return bytes.fromhex(hex_str.removeprefix("0x"))


class BlockchainClient:
    def __init__(self) -> None:
        self.w3: Web3 | None = None
        self.registry: Contract | None = None
        self.companies: dict[str, CompanyChain] = {}
        self._lock = threading.Lock()  
        self._last_nonce: dict[str, int] = {}

    def start(self) -> None:
        if settings.blockchain_mode == "local":
            self._start_local()
        else:
            self._start_rpc()

    @staticmethod
    def _artifact(name: str) -> dict:
        path = settings.contracts_build_dir / f"{name}.json"
        return json.loads(path.read_text(encoding="utf-8"))

    def _contract(self, name: str, address: str) -> Contract:
        return self.w3.eth.contract(address=Web3.to_checksum_address(address), abi=self._artifact(name)["abi"])

    def _start_rpc(self) -> None:
        self.w3 = Web3(Web3.HTTPProvider(settings.rpc_url, request_kwargs={"timeout": 30}))
        if settings.registry_address:
            self.registry = self._contract("CertificateRegistry", settings.registry_address)
        for code, company in COMPANIES.items():
            address = settings.company_value(code, "contract_address")
            key = settings.company_value(code, "private_key") or settings.deployer_private_key
            if not address or not key:
                log.warning("Компания %s: не задан адрес контракта или ключ — выдача недоступна", code)
                continue
            self.companies[code] = CompanyChain(self._contract(company.contract_name, address), Account.from_key(key))
        log.info("Блокчейн: %s, компаний подключено: %d", settings.rpc_url, len(self.companies))

    def _start_local(self) -> None:
        from web3 import EthereumTesterProvider  

        self.w3 = Web3(EthereumTesterProvider())
        funder = self.w3.eth.accounts[0] 

        def new_funded_account() -> LocalAccount:
            acc = Account.create()
            self.w3.eth.send_transaction({"from": funder, "to": acc.address, "value": Web3.to_wei(10, "ether")})
            return acc

        admin = new_funded_account()
        self.registry = self._deploy(admin, "CertificateRegistry")
        for code, company in COMPANIES.items():
            acc = new_funded_account()
            contract = self._deploy(acc, company.contract_name, self.registry.address)
            self._transact(admin, self.registry.functions.setIssuer(contract.address, company.title))
            self.companies[code] = CompanyChain(contract, acc)
        log.info("Локальная цепь: контракты задеплоены, реестр %s", self.registry.address)

    def _deploy(self, account: LocalAccount, name: str, *args) -> Contract:
        art = self._artifact(name)
        factory = self.w3.eth.contract(abi=art["abi"], bytecode=art["bytecode"])
        receipt = self._transact(account, factory.constructor(*args))
        return self.w3.eth.contract(address=receipt.contractAddress, abi=art["abi"])

    def _next_nonce(self, address: str) -> int:
        from_chain = self.w3.eth.get_transaction_count(address, "pending")
        nonce = max(from_chain, self._last_nonce.get(address, -1) + 1)
        self._last_nonce[address] = nonce
        return nonce

    def _transact(self, account: LocalAccount, fn, attempts: int = 4):
        with self._lock:
            gas = int(fn.estimate_gas({"from": account.address}) * 1.2)
            for attempt in range(1, attempts + 1):
                tx = fn.build_transaction(
                    {
                        "from": account.address,
                        "nonce": self._next_nonce(account.address),
                        "chainId": self.w3.eth.chain_id,
                        "gas": gas,
                    }
                )
                signed = account.sign_transaction(tx)
                try:
                    tx_hash = self.w3.eth.send_raw_transaction(signed.raw_transaction)
                    break
                except Web3RPCError as exc:
                    msg = str(exc).lower()
                    if "already known" in msg:  
                        tx_hash = signed.hash
                        break
                    if attempt < attempts and ("underpriced" in msg or "nonce too low" in msg):
                        log.warning("nonce %s занят (%s), повтор", tx["nonce"], exc)
                        time.sleep(3)
                        continue
                    self._last_nonce.pop(account.address, None)
                    raise
        receipt = self.w3.eth.wait_for_transaction_receipt(tx_hash, timeout=180)
        if receipt.status != 1:
            raise BlockchainError(f"Транзакция {tx_hash.to_0x_hex()} отклонена")
        return receipt

    def _company(self, code: str) -> CompanyChain:
        if code not in self.companies:
            raise BlockchainError(f"Контракт компании {code} не настроен (проверьте .env)")
        return self.companies[code]

    def issue_certificate(self, company_code: str, cert_hash: str, student_hash: str,
                          course_name: str, field_args: list[Any]) -> tuple[int, str]:
        """Вызывает issueCertificate в контракте компании. Возвращает (номер в контракте, хэш транзакции)."""
        company = self._company(company_code)
        fn = company.contract.functions.issueCertificate(
            to_bytes32(cert_hash), to_bytes32(student_hash), course_name, *field_args
        )
        try:
            receipt = self._transact(company.account, fn)
        except BlockchainError:
            raise
        except Exception as exc:  
            raise BlockchainError(f"Ошибка отправки транзакции: {exc}") from exc
        events = company.contract.events.CertificateIssued().process_receipt(receipt, errors=DISCARD)
        if not events:
            raise BlockchainError("Событие CertificateIssued не найдено в транзакции")
        return int(events[0]["args"]["id"]), receipt.transactionHash.to_0x_hex()

    def read_certificate(self, company_code: str, onchain_id: int) -> tuple:
        """Структура Certificate из контракта компании (кортеж в порядке полей структуры)."""
        return tuple(self._company(company_code).contract.functions.getCertificate(onchain_id).call())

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
        return c.contract.address if c else None
    
    def tx_url(self, tx_hash: str) -> str | None:
        return None if settings.blockchain_mode == "local" else f"{settings.explorer_url}/tx/{tx_hash}"

    def address_url(self, address: str | None) -> str | None:
        if not address or settings.blockchain_mode == "local":
            return None
        return f"{settings.explorer_url}/address/{address}"


chain = BlockchainClient()