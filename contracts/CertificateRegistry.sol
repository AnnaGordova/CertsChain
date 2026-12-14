// Общий реестр сертификатов
// SPDX-License-Identifier: MIT
pragma solidity ^0.8.20;

contract CertificateRegistry {
    struct Record {
        address issuer;      // Адрес контракта компании выдавшей сертификат
        uint256 localId;     // Номер сертификата внутр контракта компании
        bytes32 studentHash; // email студента + секретная соль
        uint64 issuedAt;     // Время запсии 
    }

    address public owner;                              // Админ 
    uint256 public totalCertificates;                  // Кол-во сертификатов в реестре
    mapping(address => string) public issuerName;      // Контракт компании -> название 

    mapping(bytes32 => Record) private records;        // certHash -> запись
    mapping(bytes32 => bytes32[]) private studentCerts; // studentHash -> список certHash

    event IssuerSet(address indexed issuer, string name);
    event CertificateRegistered(
        bytes32 indexed certHash,
        address indexed issuer,
        uint256 localId,
        bytes32 indexed studentHash
    );

    modifier onlyOwner() {
        require(msg.sender == owner, "Registry: only owner");
        _;
    }

    constructor() {
        owner = msg.sender;
    }

    function setIssuer(address issuer, string calldata name) external onlyOwner {
        issuerName[issuer] = name;
        emit IssuerSet(issuer, name);
    }

    // Регистрауия сертификата. Вызывается только контрактами компаний
    function register(bytes32 certHash, bytes32 studentHash, uint256 localId) external {
        require(bytes(issuerName[msg.sender]).length > 0, "Registry: issuer not allowed");
        require(certHash != bytes32(0), "Registry: empty hash");
        require(records[certHash].issuer == address(0), "Registry: already registered");

        records[certHash] = Record(msg.sender, localId, studentHash, uint64(block.timestamp));
        studentCerts[studentHash].push(certHash);
        totalCertificates += 1;

        emit CertificateRegistered(certHash, msg.sender, localId, studentHash);
    }

    // Проверка сертификата по его хэшу
    function verify(bytes32 certHash)
        external
        view
        returns (bool exists, address issuer, uint256 localId, bytes32 studentHash, uint64 issuedAt)
    {
        Record memory r = records[certHash];
        return (r.issuer != address(0), r.issuer, r.localId, r.studentHash, r.issuedAt);
    }

    // все хэши сертификатов студента
    function getStudentCertificates(bytes32 studentHash) external view returns (bytes32[] memory) {
        return studentCerts[studentHash];
    }
}
