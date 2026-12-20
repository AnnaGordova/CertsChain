// Абстрактная общая часть контрактов компаний
// SPDX-License-Identifier: MIT
pragma solidity ^0.8.20;

//общая часть контрактов компаний 
//интерфейс метола регистрации
interface ICertificateRegistry {
    function register(bytes32 certHash, bytes32 studentHash, uint256 localId) external;
}

abstract contract CompanyBase {
    address public owner;                        // Кошелек компании 
    ICertificateRegistry public immutable registry; //адрес общего реестра
    string public companyName;                   //название компании
    uint256 public certificatesCount;            // Номер последнего сертификата, сколько сертификатов выдано

    event CertificateIssued(uint256 indexed id, bytes32 indexed certHash, bytes32 indexed studentHash);

    modifier onlyOwner() {
        require(msg.sender == owner, "Company: only owner");
        _;
    }

    constructor(address registry_, string memory name_) {
        owner = msg.sender;
        registry = ICertificateRegistry(registry_);
        companyName = name_;
    }

    // Выдача сертификата
    function _register(bytes32 certHash, bytes32 studentHash) internal returns (uint256 id) {
        id = ++certificatesCount;
        registry.register(certHash, studentHash, id);
        emit CertificateIssued(id, certHash, studentHash);
    }

    // сертификат существует
    function _requireExists(uint256 id) internal view {
        require(id > 0 && id <= certificatesCount, "Company: no such certificate");
    }
}
