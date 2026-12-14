// SPDX-License-Identifier: MIT
pragma solidity ^0.8.20;

import "./CompanyBase.sol";

// Сертификаты школы программирования CodeCamp.
contract CodeCampCertificates is CompanyBase {
    struct Certificate {
        bytes32 certHash;
        bytes32 studentHash;
        string courseName;
        uint16 durationHours;
        uint8 score;
        string techStack;
        uint64 issuedAt;
    }

    mapping(uint256 => Certificate) private certificates;

    constructor(address registry_) CompanyBase(registry_, "CodeCamp") {}

    function issueCertificate(
        bytes32 certHash,
        bytes32 studentHash,
        string calldata courseName,
        uint16 durationHours,
        uint8 score,
        string calldata techStack
    ) external onlyOwner returns (uint256 id) {
        require(score <= 100, "CodeCamp: score must be 0..100");
        id = _register(certHash, studentHash);
        certificates[id] = Certificate(
            certHash, studentHash, courseName, durationHours, score, techStack, uint64(block.timestamp)
        );
    }

    function getCertificate(uint256 id) external view returns (Certificate memory) {
        _requireExists(id);
        return certificates[id];
    }
}
