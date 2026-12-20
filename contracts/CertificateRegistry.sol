// Общий реестр сертификатов
// SPDX-License-Identifier: MIT
pragma solidity ^0.8.20;

// интерфейс подключения контракта школы
interface ISchoolContract {
    function owner() external view returns (address);
    function registry() external view returns (address);
}

contract CertificateRegistry {
    struct Record {
        address issuer;      // Адрес контракта компании выдавшей сертификат
        uint256 localId;     // Номер сертификата внутри контракта компании
        bytes32 studentHash; // Хэш email студента с секретной солью
        uint64 issuedAt;     // Время записи
    }

    struct School {
        string name;          // название школы
        address certContract; // подключннный контракт школы (0 ещё не подключен)
    }

    uint256 public totalCertificates;                  // Кол-во сертификатов в реестре
    mapping(address => School) public schools;         // Кошелёк школы -> школа
    mapping(address => string) public issuerName;      // Контракт компании -> название

    mapping(bytes32 => Record) private records;        // certHash -> запись
    mapping(bytes32 => bytes32[]) private studentCerts; // studentHash -> список certHash

    event ContractLinked(address indexed school, address indexed certContract, string name);
    event CertificateRegistered(
        bytes32 indexed certHash,
        address indexed issuer,
        uint256 localId,
        bytes32 indexed studentHash
    );

    // кошельки и названия школ
    constructor(address[] memory wallets, string[] memory names) {
        require(wallets.length == names.length, "Registry: bad schools");
        for (uint256 i = 0; i < wallets.length; i++) {
            require(bytes(schools[wallets[i]].name).length == 0, "Registry: duplicate wallet");
            schools[wallets[i]].name = names[i];
        }
    }

    // школа подключает свой контрактт

    function linkContract(address certContract) external {
        School storage s = schools[msg.sender];
        require(bytes(s.name).length > 0, "Registry: not a school");
        require(ISchoolContract(certContract).owner() == msg.sender, "Registry: not your contract");
        require(ISchoolContract(certContract).registry() == address(this), "Registry: wrong registry");

        if (s.certContract != address(0)) issuerName[s.certContract] = ""; // старый контракт больше не выдаёт
        s.certContract = certContract;
        issuerName[certContract] = s.name;
        emit ContractLinked(msg.sender, certContract, s.name);
    }

    // регистрация сертификата школами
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
