// SPDX-License-Identifier: MIT
pragma solidity ^0.8.20;

import "./CompanyBase.sol";

// Сертификаты бизнес-школы BizSchool.
contract BizSchoolCertificates is CompanyBase {
    struct Certificate {
        bytes32 certHash;
        bytes32 studentHash;
        string courseName;
        uint8 modulesCompleted;
        bool withHonors;
        bytes32 supervisorHash; // Хэш ФИО руководителя программы.
        uint64 issuedAt;
    }

    mapping(uint256 => Certificate) private certificates;

    constructor(address registry_) CompanyBase(registry_, "BizSchool") {}

    function issueCertificate(
        bytes32 certHash,
        bytes32 studentHash,
        string calldata courseName,
        uint8 modulesCompleted,
        bool withHonors,
        bytes32 supervisorHash
    ) external onlyOwner returns (uint256 id) {
        require(modulesCompleted > 0, "BizSchool: modules must be > 0");
        id = _register(certHash, studentHash);
        certificates[id] = Certificate(
            certHash, studentHash, courseName, modulesCompleted, withHonors, supervisorHash, uint64(block.timestamp)
        );
    }

    function getCertificate(uint256 id) external view returns (Certificate memory) {
        _requireExists(id);
        return certificates[id];
    }
}
