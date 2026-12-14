// SPDX-License-Identifier: MIT
pragma solidity ^0.8.20;

import "./CompanyBase.sol";

// Сертификаты языковой школы LinguaPro.
contract LinguaProCertificates is CompanyBase {
    struct Certificate {
        bytes32 certHash;
        bytes32 studentHash;
        string courseName;
        string language;
        string level;
        uint16 durationHours;
        uint64 issuedAt;
    }

    mapping(uint256 => Certificate) private certificates;

    constructor(address registry_) CompanyBase(registry_, "LinguaPro") {}

    function issueCertificate(
        bytes32 certHash,
        bytes32 studentHash,
        string calldata courseName,
        string calldata language,
        string calldata level,
        uint16 durationHours
    ) external onlyOwner returns (uint256 id) {
        id = _register(certHash, studentHash);
        certificates[id] = Certificate(
            certHash, studentHash, courseName, language, level, durationHours, uint64(block.timestamp)
        );
    }

    function getCertificate(uint256 id) external view returns (Certificate memory) {
        _requireExists(id);
        return certificates[id];
    }
}
