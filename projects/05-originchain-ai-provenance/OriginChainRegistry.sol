// SPDX-License-Identifier: MIT
pragma solidity ^0.8.20;

/**
 * @title OriginChainRegistry
 * @notice PoC registry for AI-generated content provenance and version history.
 * @dev The contract stores SHA-256 file hashes supplied by an approved issuer.
 *      It does not infer whether a file was edited; the issuer declares that
 *      relationship through previousVersion.
 */
contract OriginChainRegistry {
    address public admin;

    enum Status { Active, Corrected, Revoked }

    struct ContentRecord {
        string contentId;
        string versionId;
        bytes32 fileHash;
        string previousVersion;
        address issuer;
        uint256 registeredAt;
        Status status;
        bool exists;
    }

    struct StatusChange {
        Status status;
        address changedBy;
        uint256 changedAt;
        string note;
    }

    mapping(address => bool) public authorizedIssuers;
    mapping(string => mapping(string => ContentRecord)) private records;
    mapping(string => string[]) private versionsByContent;
    mapping(string => mapping(string => StatusChange[])) private statusHistory;

    // Exact-file-hash index. One exact file hash may belong to one record only.
    mapping(bytes32 => string) private hashToContentId;
    mapping(bytes32 => string) private hashToVersionId;
    mapping(bytes32 => bool) private hashIndexed;

    event IssuerAuthorized(address indexed issuer);
    event IssuerRevoked(address indexed issuer);
    event ContentRegistered(string indexed contentId, string versionId, bytes32 indexed fileHash, address indexed issuer);
    event RevisionAdded(string indexed contentId, string versionId, string previousVersion, bytes32 indexed fileHash, address indexed issuer);
    event StatusChanged(string indexed contentId, string versionId, Status status, address indexed changedBy, string note);

    modifier onlyAdmin() {
        require(msg.sender == admin, "Only admin");
        _;
    }

    modifier onlyAuthorizedIssuer() {
        require(authorizedIssuers[msg.sender], "Unauthorized issuer");
        _;
    }

    constructor() {
        admin = msg.sender;
        authorizedIssuers[msg.sender] = true;
        emit IssuerAuthorized(msg.sender);
    }

    function authorizeIssuer(address issuer) external onlyAdmin {
        require(issuer != address(0), "Zero address");
        authorizedIssuers[issuer] = true;
        emit IssuerAuthorized(issuer);
    }

    function revokeIssuer(address issuer) external onlyAdmin {
        require(issuer != admin, "Admin cannot be revoked");
        authorizedIssuers[issuer] = false;
        emit IssuerRevoked(issuer);
    }

    /// @notice Registers the first version of one content item.
    function registerContent(string calldata contentId, string calldata versionId, bytes32 fileHash)
        external onlyAuthorizedIssuer
    {
        require(bytes(contentId).length > 0, "Empty contentId");
        require(bytes(versionId).length > 0, "Empty versionId");
        require(fileHash != bytes32(0), "Empty fileHash");
        require(versionsByContent[contentId].length == 0, "Content already exists");
        _requireUnusedHash(fileHash);

        _storeRecord(contentId, versionId, fileHash, "", "Initial registration");
        emit ContentRegistered(contentId, versionId, fileHash, msg.sender);
    }

    /// @notice Registers V2/V3/... and links it to an existing previous version.
    function addRevision(string calldata contentId, string calldata versionId, bytes32 fileHash, string calldata previousVersion)
        external onlyAuthorizedIssuer
    {
        require(bytes(contentId).length > 0, "Empty contentId");
        require(bytes(versionId).length > 0, "Empty versionId");
        require(bytes(previousVersion).length > 0, "Empty previousVersion");
        require(fileHash != bytes32(0), "Empty fileHash");
        require(records[contentId][previousVersion].exists, "Previous version not found");
        require(!records[contentId][versionId].exists, "Version already exists");
        _requireUnusedHash(fileHash);

        _storeRecord(contentId, versionId, fileHash, previousVersion, "Revision registered");
        emit RevisionAdded(contentId, versionId, previousVersion, fileHash, msg.sender);
    }

    function changeStatus(string calldata contentId, string calldata versionId, Status newStatus, string calldata note)
        external onlyAdmin
    {
        require(records[contentId][versionId].exists, "Record not found");
        records[contentId][versionId].status = newStatus;
        statusHistory[contentId][versionId].push(StatusChange(newStatus, msg.sender, block.timestamp, note));
        emit StatusChanged(contentId, versionId, newStatus, msg.sender, note);
    }

    function getContent(string calldata contentId, string calldata versionId) external view returns (ContentRecord memory) {
        require(records[contentId][versionId].exists, "Record not found");
        return records[contentId][versionId];
    }

    function getVersions(string calldata contentId) external view returns (string[] memory) {
        return versionsByContent[contentId];
    }

    function getStatusHistory(string calldata contentId, string calldata versionId) external view returns (StatusChange[] memory) {
        require(records[contentId][versionId].exists, "Record not found");
        return statusHistory[contentId][versionId];
    }

    function verifyFileHash(string calldata contentId, string calldata versionId, bytes32 candidateHash) external view returns (bool) {
        return records[contentId][versionId].exists && records[contentId][versionId].fileHash == candidateHash;
    }

    /// @notice Looks up a record from the exact SHA-256 hash of a candidate file.
    /// @return found Whether this exact hash was registered.
    /// @dev Duplicate exact hashes are rejected at registration, so a found hash has one unambiguous record.
    function findByHash(bytes32 fileHash) external view returns (bool found, ContentRecord memory record) {
        if (!hashIndexed[fileHash]) return (false, _emptyRecord());
        return (true, records[hashToContentId[fileHash]][hashToVersionId[fileHash]]);
    }

    function _requireUnusedHash(bytes32 fileHash) private view {
        require(!hashIndexed[fileHash], "File hash already registered");
    }

    function _storeRecord(string calldata contentId, string calldata versionId, bytes32 fileHash, string memory previousVersion, string memory initialNote) private {
        records[contentId][versionId] = ContentRecord(contentId, versionId, fileHash, previousVersion, msg.sender, block.timestamp, Status.Active, true);
        versionsByContent[contentId].push(versionId);
        statusHistory[contentId][versionId].push(StatusChange(Status.Active, msg.sender, block.timestamp, initialNote));
        hashToContentId[fileHash] = contentId;
        hashToVersionId[fileHash] = versionId;
        hashIndexed[fileHash] = true;
    }

    function _emptyRecord() private pure returns (ContentRecord memory) {
        return ContentRecord("", "", bytes32(0), "", address(0), 0, Status.Active, false);
    }
}
