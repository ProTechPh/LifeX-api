// SPDX-License-Identifier: MIT
pragma solidity ^0.8.19;

/**
 * @title LifeXMedicalRecords
 * @dev Smart contract for storing and verifying medical visit record hashes
 * @notice This contract stores only cryptographic hashes, not actual medical data
 */
contract LifeXMedicalRecords {
    
    // Struct to store visit record information
    struct VisitRecord {
        bytes32 visitId;        // UUID of the visit (hashed)
        bytes32 patientId;      // UUID of the patient (hashed)
        bytes32 payloadHash;    // SHA-256 hash of the visit data
        uint256 timestamp;      // Block timestamp when recorded
        address recordedBy;     // Address that recorded this hash
        bool exists;            // Flag to check if record exists
    }
    
    // Mappings for efficient lookups
    mapping(bytes32 => VisitRecord) private visitRecords;           // visitId => VisitRecord
    mapping(bytes32 => bytes32[]) private patientVisits;            // patientId => visitId[]
    mapping(bytes32 => bool) private hashExists;                    // payloadHash => exists
    
    // Access control
    address public owner;
    mapping(address => bool) public authorizedRecorders;
    
    // Events
    event VisitRecorded(
        bytes32 indexed visitId,
        bytes32 indexed patientId,
        bytes32 payloadHash,
        uint256 timestamp,
        address recordedBy
    );
    
    event BatchVisitsRecorded(
        uint256 count,
        address recordedBy,
        uint256 timestamp
    );
    
    event RecorderAuthorized(address indexed recorder, address authorizedBy);
    event RecorderRevoked(address indexed recorder, address revokedBy);
    event OwnershipTransferred(address indexed previousOwner, address indexed newOwner);
    
    // Modifiers
    modifier onlyOwner() {
        require(msg.sender == owner, "Only owner can call this function");
        _;
    }
    
    modifier onlyAuthorized() {
        require(
            msg.sender == owner || authorizedRecorders[msg.sender],
            "Not authorized to record visits"
        );
        _;
    }
    
    /**
     * @dev Constructor sets the contract deployer as owner
     */
    constructor() {
        owner = msg.sender;
        authorizedRecorders[msg.sender] = true;
        emit RecorderAuthorized(msg.sender, msg.sender);
    }
    
    /**
     * @dev Record a single visit hash on the blockchain
     * @param _visitId UUID of the visit (as bytes32)
     * @param _patientId UUID of the patient (as bytes32)
     * @param _payloadHash SHA-256 hash of the visit data (as bytes32)
     */
    function recordVisit(
        bytes32 _visitId,
        bytes32 _patientId,
        bytes32 _payloadHash
    ) external onlyAuthorized {
        require(_visitId != bytes32(0), "Visit ID cannot be empty");
        require(_patientId != bytes32(0), "Patient ID cannot be empty");
        require(_payloadHash != bytes32(0), "Payload hash cannot be empty");
        require(!visitRecords[_visitId].exists, "Visit already recorded");
        
        // Create visit record
        visitRecords[_visitId] = VisitRecord({
            visitId: _visitId,
            patientId: _patientId,
            payloadHash: _payloadHash,
            timestamp: block.timestamp,
            recordedBy: msg.sender,
            exists: true
        });
        
        // Add to patient's visit list
        patientVisits[_patientId].push(_visitId);
        
        // Mark hash as existing
        hashExists[_payloadHash] = true;
        
        emit VisitRecorded(_visitId, _patientId, _payloadHash, block.timestamp, msg.sender);
    }
    
    /**
     * @dev Record multiple visits in a single transaction (gas efficient)
     * @param _visitIds Array of visit UUIDs
     * @param _patientIds Array of patient UUIDs
     * @param _payloadHashes Array of visit data hashes
     */
    function recordVisitBatch(
        bytes32[] calldata _visitIds,
        bytes32[] calldata _patientIds,
        bytes32[] calldata _payloadHashes
    ) external onlyAuthorized {
        require(
            _visitIds.length == _patientIds.length && 
            _visitIds.length == _payloadHashes.length,
            "Array lengths must match"
        );
        require(_visitIds.length > 0, "Empty batch not allowed");
        require(_visitIds.length <= 100, "Batch too large (max 100)");
        
        for (uint256 i = 0; i < _visitIds.length; i++) {
            bytes32 visitId = _visitIds[i];
            bytes32 patientId = _patientIds[i];
            bytes32 payloadHash = _payloadHashes[i];
            
            require(visitId != bytes32(0), "Visit ID cannot be empty");
            require(patientId != bytes32(0), "Patient ID cannot be empty");
            require(payloadHash != bytes32(0), "Payload hash cannot be empty");
            require(!visitRecords[visitId].exists, "Visit already recorded");
            
            // Create visit record
            visitRecords[visitId] = VisitRecord({
                visitId: visitId,
                patientId: patientId,
                payloadHash: payloadHash,
                timestamp: block.timestamp,
                recordedBy: msg.sender,
                exists: true
            });
            
            // Add to patient's visit list
            patientVisits[patientId].push(visitId);
            
            // Mark hash as existing
            hashExists[payloadHash] = true;
            
            emit VisitRecorded(visitId, patientId, payloadHash, block.timestamp, msg.sender);
        }
        
        emit BatchVisitsRecorded(_visitIds.length, msg.sender, block.timestamp);
    }
    
    /**
     * @dev Get visit record by visit ID
     * @param _visitId UUID of the visit
     * @return visitId UUID of the visit
     * @return patientId UUID of the patient
     * @return payloadHash SHA-256 hash of the visit data
     * @return timestamp Block timestamp when recorded
     * @return recordedBy Address that recorded this hash
     * @return exists Flag indicating if record exists
     */
    function getVisitRecord(bytes32 _visitId) 
        external 
        view 
        returns (
            bytes32 visitId,
            bytes32 patientId,
            bytes32 payloadHash,
            uint256 timestamp,
            address recordedBy,
            bool exists
        ) 
    {
        VisitRecord memory record = visitRecords[_visitId];
        return (
            record.visitId,
            record.patientId,
            record.payloadHash,
            record.timestamp,
            record.recordedBy,
            record.exists
        );
    }
    
    /**
     * @dev Get all visit IDs for a specific patient
     * @param _patientId UUID of the patient
     * @return Array of visit IDs
     */
    function getPatientVisits(bytes32 _patientId) 
        external 
        view 
        returns (bytes32[] memory) 
    {
        return patientVisits[_patientId];
    }
    
    /**
     * @dev Get multiple visit records for a patient
     * @param _patientId UUID of the patient
     * @return Array of visit records
     */
    function getPatientVisitRecords(bytes32 _patientId)
        external
        view
        returns (VisitRecord[] memory)
    {
        bytes32[] memory visitIds = patientVisits[_patientId];
        VisitRecord[] memory records = new VisitRecord[](visitIds.length);
        
        for (uint256 i = 0; i < visitIds.length; i++) {
            records[i] = visitRecords[visitIds[i]];
        }
        
        return records;
    }
    
    /**
     * @dev Verify if a visit hash exists on the blockchain
     * @param _visitId UUID of the visit
     * @param _payloadHash Expected hash of the visit data
     * @return True if the hash matches the stored hash
     */
    function verifyVisitHash(bytes32 _visitId, bytes32 _payloadHash) 
        external 
        view 
        returns (bool) 
    {
        VisitRecord memory record = visitRecords[_visitId];
        return record.exists && record.payloadHash == _payloadHash;
    }
    
    /**
     * @dev Check if a specific hash exists anywhere in the system
     * @param _payloadHash Hash to check
     * @return True if hash exists
     */
    function hashExistsOnChain(bytes32 _payloadHash) 
        external 
        view 
        returns (bool) 
    {
        return hashExists[_payloadHash];
    }
    
    /**
     * @dev Check if a visit has been recorded
     * @param _visitId UUID of the visit
     * @return True if visit exists
     */
    function visitExists(bytes32 _visitId) 
        external 
        view 
        returns (bool) 
    {
        return visitRecords[_visitId].exists;
    }
    
    /**
     * @dev Get the number of visits for a patient
     * @param _patientId UUID of the patient
     * @return Number of visits
     */
    function getPatientVisitCount(bytes32 _patientId) 
        external 
        view 
        returns (uint256) 
    {
        return patientVisits[_patientId].length;
    }
    
    // Access Control Functions
    
    /**
     * @dev Authorize an address to record visits
     * @param _recorder Address to authorize
     */
    function authorizeRecorder(address _recorder) external onlyOwner {
        require(_recorder != address(0), "Invalid address");
        require(!authorizedRecorders[_recorder], "Already authorized");
        
        authorizedRecorders[_recorder] = true;
        emit RecorderAuthorized(_recorder, msg.sender);
    }
    
    /**
     * @dev Revoke authorization from an address
     * @param _recorder Address to revoke
     */
    function revokeRecorder(address _recorder) external onlyOwner {
        require(_recorder != address(0), "Invalid address");
        require(_recorder != owner, "Cannot revoke owner");
        require(authorizedRecorders[_recorder], "Not authorized");
        
        authorizedRecorders[_recorder] = false;
        emit RecorderRevoked(_recorder, msg.sender);
    }
    
    /**
     * @dev Check if an address is authorized to record
     * @param _recorder Address to check
     * @return True if authorized
     */
    function isAuthorized(address _recorder) external view returns (bool) {
        return authorizedRecorders[_recorder];
    }
    
    /**
     * @dev Transfer ownership of the contract
     * @param _newOwner Address of the new owner
     */
    function transferOwnership(address _newOwner) external onlyOwner {
        require(_newOwner != address(0), "Invalid address");
        require(_newOwner != owner, "Already owner");
        
        address previousOwner = owner;
        owner = _newOwner;
        authorizedRecorders[_newOwner] = true;
        
        emit OwnershipTransferred(previousOwner, _newOwner);
        emit RecorderAuthorized(_newOwner, previousOwner);
    }
}
