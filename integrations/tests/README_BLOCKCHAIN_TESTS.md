# LifeXMedicalRecords Smart Contract Testing Suite

Comprehensive testing suite for the LifeXMedicalRecords blockchain smart contract, covering unit tests, integration tests, security tests, gas optimization, performance benchmarks, and more.

## 📋 Table of Contents

- [Overview](#overview)
- [Test Coverage](#test-coverage)
- [Prerequisites](#prerequisites)
- [Installation](#installation)
- [Running Tests](#running-tests)
- [Test Files](#test-files)
- [Test Markers](#test-markers)
- [Interpreting Results](#interpreting-results)
- [Troubleshooting](#troubleshooting)

## 🎯 Overview

This testing suite provides comprehensive coverage of the LifeXMedicalRecords smart contract, including:

- **500+ test cases** covering all contract functions
- **Unit tests** for individual function behavior
- **Integration tests** for end-to-end workflows
- **Security tests** for access control and vulnerabilities
- **Gas optimization tests** for cost efficiency
- **Performance benchmarks** for scalability
- **Event emission verification** for proper logging
- **Edge case testing** for boundary conditions

## 📊 Test Coverage

### Contract Functions Tested

- ✅ `recordVisit()` - Single visit recording
- ✅ `recordVisitBatch()` - Batch visit recording
- ✅ `getVisitRecord()` - Visit record retrieval
- ✅ `getPatientVisits()` - Patient visit list
- ✅ `getPatientVisitCount()` - Visit count queries
- ✅ `verifyVisitHash()` - Hash verification
- ✅ `visitExists()` - Visit existence checks
- ✅ `hashExistsOnChain()` - Hash existence checks
- ✅ `authorizeRecorder()` - Authorization management
- ✅ `revokeRecorder()` - Authorization revocation
- ✅ `isAuthorized()` - Authorization queries
- ✅ `transferOwnership()` - Ownership transfer
- ✅ `owner()` - Owner queries

### Test Categories

| Category | Test File | Test Count | Description |
|----------|-----------|------------|-------------|
| Unit Tests | `test_contract_unit.py` | 50+ | Individual function testing |
| Integration | `test_contract_integration.py` | 40+ | End-to-end workflows |
| Gas Optimization | `test_contract_gas.py` | 20+ | Gas usage and efficiency |
| Security | `test_contract_security.py` | 60+ | Access control & vulnerabilities |
| Events & Integrity | `test_contract_events_integrity.py` | 50+ | Event emission & data integrity |
| Performance | `test_contract_performance.py` | 30+ | Benchmarks & load tests |

## 🔧 Prerequisites

### Required Software

1. **Python 3.10+**
2. **Ganache** (local blockchain)
   - Download from: https://trufflesuite.com/ganache/
   - Or use Ganache CLI: `npm install -g ganache`
3. **Solidity Compiler** (installed automatically via py-solc-x)

### Required Python Packages

```bash
pip install -r requirements.txt
pip install py-solc-x  # For contract compilation
```

### Environment Setup

1. **Start Ganache**
   ```bash
   # GUI: Launch Ganache application
   # CLI: ganache --port 7545
   ```

2. **Configure Environment Variables**
   
   Create or update `.env` file:
   ```env
   BLOCKCHAIN_RPC_URL=http://127.0.0.1:7545
   BLOCKCHAIN_CONTRACT_ADDRESS=<deployed_contract_address>
   BLOCKCHAIN_PRIVATE_KEY=<your_private_key>
   BLOCKCHAIN_WAIT_FOR_RECEIPT=True
   ```

3. **Deploy Contract**
   ```bash
   python deploy_contract.py
   ```
   This will compile and deploy the contract, updating your `.env` automatically.

## 🚀 Installation

```bash
# Clone repository
cd f:/backup/LifeX-api

# Install dependencies
pip install -r requirements.txt
pip install py-solc-x pytest pytest-django pytest-cov

# Deploy contract (if not already deployed)
python deploy_contract.py
```

## ▶️ Running Tests

### Run All Tests

```bash
# Run all blockchain tests
pytest integrations/tests/ -m blockchain -v

# Run with coverage
pytest integrations/tests/ -m blockchain --cov=integrations --cov-report=html
```

### Run Specific Test Categories

```bash
# Unit tests only
pytest integrations/tests/test_contract_unit.py -v

# Integration tests only
pytest integrations/tests/test_contract_integration.py -v

# Security tests only
pytest integrations/tests/test_contract_security.py -v

# Gas optimization tests
pytest integrations/tests/test_contract_gas.py -v

# Performance benchmarks (slow)
pytest integrations/tests/test_contract_performance.py -v
```

### Run by Test Marker

```bash
# Run only unit tests
pytest integrations/tests/ -m "blockchain and unit" -v

# Run only integration tests
pytest integrations/tests/ -m "blockchain and integration" -v

# Run fast tests only (exclude slow tests)
pytest integrations/tests/ -m "blockchain and not slow" -v

# Run slow tests (performance benchmarks)
pytest integrations/tests/ -m "blockchain and slow" -v
```

### Run Specific Test Classes

```bash
# Test authorization functions
pytest integrations/tests/test_contract_unit.py::TestAuthorizationFunctions -v

# Test event emission
pytest integrations/tests/test_contract_events_integrity.py::TestEventEmission -v

# Test performance benchmarks
pytest integrations/tests/test_contract_performance.py::TestPerformanceBenchmarks -v
```

### Run with Detailed Output

```bash
# Show print statements and detailed output
pytest integrations/tests/ -m blockchain -v -s

# Show gas usage reports
pytest integrations/tests/test_contract_gas.py -v -s

# Show performance benchmarks
pytest integrations/tests/test_contract_performance.py -v -s
```

## 📁 Test Files

### `conftest_blockchain.py`

**Purpose:** Blockchain-specific pytest fixtures and utilities

**Key Fixtures:**
- `w3_session` - Web3 connection to test blockchain
- `contract` - Fresh contract instance for each test
- `test_accounts` - Test accounts with ETH balance
- `deploy_contract` - Factory to deploy contract instances
- `authorized_accounts` - Pre-authorized test accounts
- `gas_tracker` - Gas usage tracking utility
- `event_checker` - Event emission verification
- `uuid_to_bytes32` - UUID conversion utility
- `hash_to_bytes32` - Hash conversion utility

### `test_contract_unit.py`

**Purpose:** Unit tests for individual contract functions

**Test Classes:**
- `TestContractDeployment` - Deployment and initialization
- `TestAuthorizationFunctions` - Authorization management
- `TestRecordVisit` - Single visit recording
- `TestRecordVisitBatch` - Batch visit recording
- `TestGetVisitRecord` - Visit record retrieval
- `TestPatientVisitFunctions` - Patient visit queries
- `TestHashVerificationFunctions` - Hash verification

**Example:**
```bash
pytest integrations/tests/test_contract_unit.py::TestRecordVisit -v
```

### `test_contract_integration.py`

**Purpose:** End-to-end workflow testing

**Test Classes:**
- `TestEndToEndWorkflow` - Complete visit workflows
- `TestDataIntegrityWorkflow` - Data integrity verification
- `TestOwnershipTransferWorkflow` - Ownership management
- `TestLargeScaleOperations` - Large-scale data handling

**Example:**
```bash
pytest integrations/tests/test_contract_integration.py::TestEndToEndWorkflow -v
```

### `test_contract_gas.py`

**Purpose:** Gas optimization and measurement

**Test Classes:**
- `TestGasMeasurements` - Individual operation gas costs
- `TestGasOptimization` - Gas optimization strategies
- `TestGasUnderLoad` - Gas usage under load

**Features:**
- Measures gas usage for all operations
- Compares batch vs individual recording efficiency
- Tracks gas costs over time
- Generates gas usage reports

**Example:**
```bash
pytest integrations/tests/test_contract_gas.py -v -s
```

### `test_contract_security.py`

**Purpose:** Security and access control testing

**Test Classes:**
- `TestAccessControlSecurity` - Authorization security
- `TestDataValidationSecurity` - Input validation
- `TestReentrancySecurity` - Reentrancy protection
- `TestOwnershipSecurityScenarios` - Ownership security
- `TestAuthorizationEdgeCases` - Authorization edge cases
- `TestSecurityBestPractices` - Security best practices

**Example:**
```bash
pytest integrations/tests/test_contract_security.py -v
```

### `test_contract_events_integrity.py`

**Purpose:** Event emission, data integrity, and edge cases

**Test Classes:**
- `TestEventEmission` - Event logging verification
- `TestDataIntegrity` - Data integrity checks
- `TestEdgeCases` - Boundary conditions
- `TestConcurrentOperations` - Concurrent transaction handling

**Example:**
```bash
pytest integrations/tests/test_contract_events_integrity.py::TestEventEmission -v
```

### `test_contract_performance.py`

**Purpose:** Performance benchmarks and load testing

**Test Classes:**
- `TestPerformanceBenchmarks` - Performance measurements
- `TestLoadTesting` - System under load
- `TestScalabilityLimits` - Scalability testing
- `TestStressTests` - Extreme condition testing

**Features:**
- Measures transaction throughput
- Tests with 100+ visits per patient
- Tests with 200+ total records
- Maximum batch size stress tests

**Example:**
```bash
pytest integrations/tests/test_contract_performance.py -v -s
```

## 🏷️ Test Markers

Tests are marked with pytest markers for selective execution:

| Marker | Description | Usage |
|--------|-------------|-------|
| `blockchain` | All blockchain tests | `-m blockchain` |
| `unit` | Unit tests | `-m "blockchain and unit"` |
| `integration` | Integration tests | `-m "blockchain and integration"` |
| `slow` | Slow-running tests | `-m slow` or `-m "not slow"` |

### Combining Markers

```bash
# Run fast unit tests only
pytest -m "blockchain and unit and not slow" -v

# Run all integration and security tests
pytest -m "blockchain and (integration or security)" -v

# Run everything except slow tests
pytest -m "blockchain and not slow" -v
```

## 📈 Interpreting Results

### Successful Test Run

```
============================= test session starts ==============================
collected 250 items

integrations/tests/test_contract_unit.py::TestRecordVisit::test_record_visit_success PASSED [  1%]
integrations/tests/test_contract_unit.py::TestRecordVisit::test_record_visit_by_unauthorized_fails PASSED [  2%]
...

============================== 250 passed in 45.23s =============================
```

### Gas Usage Reports

When running gas tests with `-s` flag:

```
======================================================================
GAS USAGE REPORT
======================================================================
Total operations: 15
Total gas used:   2,450,000
Average gas:      163,333
Min gas:          85,000
Max gas:          250,000

Per operation:
  recordVisit (single)           150,000 gas
  recordVisitBatch (10 visits)   850,000 gas
  authorizeRecorder               45,000 gas
======================================================================
```

### Performance Benchmarks

When running performance tests with `-s` flag:

```
Benchmarking single visit recording (20 iterations):
  Iteration 1: 0.234s, Gas: 150,234
  Iteration 5: 0.198s, Gas: 150,234
  ...

Performance Statistics:
  Average time: 0.215s
  Median time:  0.210s
  Std dev:      0.025s
  Min time:     0.185s
  Max time:     0.265s
```

### Coverage Reports

After running with `--cov`:

```
---------- coverage: platform win32, python 3.14.0 -----------
Name                                    Stmts   Miss  Cover
-----------------------------------------------------------
integrations/web3_client.py               150      5    97%
integrations/blockchain.py                 80      2    98%
-----------------------------------------------------------
TOTAL                                     230      7    97%
```

HTML coverage report: `htmlcov/index.html`

## 🐛 Troubleshooting

### Common Issues

#### 1. "Blockchain node not available"

**Problem:** Ganache is not running

**Solution:**
```bash
# Start Ganache GUI or CLI
ganache --port 7545
```

#### 2. "Contract ABI not found"

**Problem:** Contract not compiled

**Solution:**
```bash
python deploy_contract.py
```

#### 3. "VM Exception while processing transaction: revert"

**Problem:** Contract address mismatch or wrong contract deployed

**Solution:**
```bash
# Redeploy contract
python deploy_contract.py

# Verify contract address in .env matches deployed contract
```

#### 4. "Gas estimation failed"

**Problem:** Insufficient gas or invalid transaction

**Solution:**
- Check account has sufficient ETH balance
- Verify transaction parameters are valid
- Check authorization for write operations

#### 5. Tests are very slow

**Problem:** Running slow performance tests

**Solution:**
```bash
# Skip slow tests
pytest -m "blockchain and not slow" -v
```

#### 6. "py-solc-x not installed"

**Problem:** Solidity compiler package missing

**Solution:**
```bash
pip install py-solc-x
```

### Debug Mode

Run tests with maximum verbosity:

```bash
pytest integrations/tests/ -m blockchain -vv -s --tb=long
```

### Check Contract Deployment

```bash
# Run diagnostic script
python diagnose_contract.py

# Check contract functions
python check_contract_functions.py
```

## 📝 Writing New Tests

### Test Template

```python
import pytest
import uuid

@pytest.mark.blockchain
@pytest.mark.unit
class TestMyFeature:
    """Test description"""
    
    def test_my_function(self, w3_session, contract, test_accounts,
                        uuid_to_bytes32, hash_to_bytes32):
        """Test specific behavior"""
        owner = test_accounts[0][0]
        
        # Setup
        visit_id = str(uuid.uuid4())
        
        # Execute
        tx_hash = contract.functions.myFunction(
            uuid_to_bytes32(visit_id)
        ).transact({'from': owner})
        
        receipt = w3_session.eth.wait_for_transaction_receipt(tx_hash)
        
        # Assert
        assert receipt['status'] == 1
```

### Best Practices

1. **Use fixtures** - Leverage existing fixtures for common setup
2. **Mark tests** - Add appropriate pytest markers
3. **Clear assertions** - Use descriptive assertion messages
4. **Clean up** - Tests should be independent
5. **Document** - Add docstrings explaining test purpose

## 🎯 Test Execution Strategy

### Development Workflow

```bash
# 1. Quick smoke test (fast tests only)
pytest -m "blockchain and unit and not slow" -v

# 2. Full test suite (before commit)
pytest -m blockchain -v

# 3. Performance validation (before release)
pytest -m "blockchain and slow" -v -s
```

### CI/CD Pipeline

```bash
# Stage 1: Fast tests
pytest -m "blockchain and not slow" --maxfail=5

# Stage 2: Full suite with coverage
pytest -m blockchain --cov=integrations --cov-report=xml

# Stage 3: Performance benchmarks (optional)
pytest -m "blockchain and slow" -v
```

## 📚 Additional Resources

- [Solidity Documentation](https://docs.soliditylang.org/)
- [Web3.py Documentation](https://web3py.readthedocs.io/)
- [Pytest Documentation](https://docs.pytest.org/)
- [Ganache Documentation](https://trufflesuite.com/docs/ganache/)

## 🤝 Contributing

When adding new tests:

1. Follow existing test structure and naming conventions
2. Add appropriate pytest markers
3. Update this README if adding new test categories
4. Ensure tests are independent and repeatable
5. Add docstrings explaining test purpose

## 📄 License

This testing suite is part of the LifeX Medical Records system.

---

**Last Updated:** 2026-02-09  
**Test Suite Version:** 1.0.0  
**Contract Version:** 0.8.19
