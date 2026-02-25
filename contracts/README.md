# LifeX Medical Records Blockchain Integration

## 📦 Package Contents

This blockchain integration package provides cryptographic verification and immutability for medical visit records in the LifeX-api system.

### Files Created

#### Smart Contract
- [`contracts/LifeXMedicalRecords.sol`](../contracts/LifeXMedicalRecords.sol) - Solidity smart contract (v0.8.19+)
- [`contracts/LifeXMedicalRecords.abi.json`](../contracts/LifeXMedicalRecords.abi.json) - Contract ABI for Python integration
- [`contracts/.env.blockchain.example`](../contracts/.env.blockchain.example) - Configuration template

#### Python Integration
- [`integrations/web3_client.py`](../integrations/web3_client.py) - Web3.py client for smart contract interaction
- [`integrations/blockchain.py`](../integrations/blockchain.py) - Enhanced blockchain module (updated)
- [`integrations/views.py`](../integrations/views.py) - API endpoints (updated)
- [`integrations/urls.py`](../integrations/urls.py) - URL routing (updated)

#### Management Commands
- [`integrations/management/commands/submit_to_blockchain.py`](../integrations/management/commands/submit_to_blockchain.py)
- [`integrations/management/commands/verify_blockchain.py`](../integrations/management/commands/verify_blockchain.py)

#### Tests
- [`integrations/tests/test_blockchain.py`](../integrations/tests/test_blockchain.py) - Comprehensive unit tests

#### Documentation
- [`docs/BLOCKCHAIN_SETUP.md`](../docs/BLOCKCHAIN_SETUP.md) - Complete setup and usage guide
- [`docs/BLOCKCHAIN_QUICKSTART.md`](../docs/BLOCKCHAIN_QUICKSTART.md) - 5-minute quick start
- This README

## 🎯 Features

### ✅ Smart Contract Features
- **Record Visit Hashes**: Store SHA-256 hashes of medical visits
- **Batch Operations**: Submit up to 100 visits in one transaction
- **Retrieve Records**: Get visit records by visit ID or patient ID
- **Verify Integrity**: Check if stored hash matches current data
- **Access Control**: Role-based permissions for recording
- **Events**: Emit events for all recorded visits
- **Privacy**: Only cryptographic hashes stored (no sensitive personal information or medical data)

### ✅ Python Integration Features
- **Automatic Hashing**: Visits automatically hashed on finalization
- **Manual Submission**: IT Admin can submit to blockchain
- **Batch Submission**: Cost-efficient batch operations
- **Integrity Verification**: Detect any data tampering
- **API Endpoints**: RESTful API for all operations
- **Management Commands**: CLI tools for administration

## 🚀 Quick Start

### 1. Install Dependencies
```bash
pip install web3==6.11.3
```

### 2. Deploy Smart Contract
See [`docs/BLOCKCHAIN_QUICKSTART.md`](../docs/BLOCKCHAIN_QUICKSTART.md) for deployment instructions.

### 3. Configure Django
```bash
# Copy example configuration
cp contracts/.env.blockchain.example .env.blockchain

# Edit with your values
nano .env.blockchain

# Add to your main .env file
cat .env.blockchain >> .env
```

### 4. Test Integration
```bash
# Run tests
python manage.py test integrations.tests.test_blockchain

# Verify existing visits
python manage.py verify_blockchain --all --limit 10

# Submit to blockchain
python manage.py submit_to_blockchain --batch-size 5
```

## 📖 Documentation

- **Quick Start**: [`docs/BLOCKCHAIN_QUICKSTART.md`](../docs/BLOCKCHAIN_QUICKSTART.md)
- **Full Setup Guide**: [`docs/BLOCKCHAIN_SETUP.md`](../docs/BLOCKCHAIN_SETUP.md)
- **Smart Contract**: [`contracts/LifeXMedicalRecords.sol`](../contracts/LifeXMedicalRecords.sol)
- **Web3 Client**: [`integrations/web3_client.py`](../integrations/web3_client.py)

## 🔧 Configuration

### Required Settings

Add to [`lifex_api/settings.py`](../lifex_api/settings.py):

```python
# Blockchain Configuration
BLOCKCHAIN_ENABLED = os.getenv('BLOCKCHAIN_ENABLED', 'false').lower() == 'true'
BLOCKCHAIN_AUTO_SUBMIT = os.getenv('BLOCKCHAIN_AUTO_SUBMIT', 'false').lower() == 'true'
BLOCKCHAIN_WAIT_FOR_RECEIPT = os.getenv('BLOCKCHAIN_WAIT_FOR_RECEIPT', 'true').lower() == 'true'

# Connection Settings
BLOCKCHAIN_RPC_URL = os.getenv('BLOCKCHAIN_RPC_URL')
BLOCKCHAIN_CONTRACT_ADDRESS = os.getenv('BLOCKCHAIN_CONTRACT_ADDRESS')
BLOCKCHAIN_PRIVATE_KEY = os.getenv('BLOCKCHAIN_PRIVATE_KEY')
```

### Environment Variables

```bash
BLOCKCHAIN_ENABLED=true
BLOCKCHAIN_AUTO_SUBMIT=false
BLOCKCHAIN_RPC_URL=https://sepolia.infura.io/v3/YOUR_PROJECT_ID
BLOCKCHAIN_CONTRACT_ADDRESS=0xYourContractAddress
BLOCKCHAIN_PRIVATE_KEY=your_private_key
```

## 🔌 API Endpoints

### Submit Visit to Blockchain
```http
POST /integrations/blockchain/submit
Authorization: Bearer <IT_ADMIN_TOKEN>
Content-Type: application/json

{
    "visit_id": "550e8400-e29b-41d4-a716-446655440000"
}
```

### Batch Submit Visits
```http
POST /integrations/blockchain/submit-batch
Authorization: Bearer <IT_ADMIN_TOKEN>
Content-Type: application/json

{
    "visit_ids": ["uuid1", "uuid2", "uuid3"]
}
```

### Verify Visit Integrity
```http
GET /integrations/blockchain/verify?visit_id=<uuid>
Authorization: Bearer <TOKEN>
```

### Get Blockchain Record
```http
GET /integrations/blockchain/record?visit_id=<uuid>
Authorization: Bearer <TOKEN>
```

## 🧪 Testing

```bash
# Run all blockchain tests
python manage.py test integrations.tests.test_blockchain

# Run specific test
python manage.py test integrations.tests.test_blockchain.BlockchainHashingTest.test_compute_visit_hash

# Test with coverage
coverage run --source='integrations' manage.py test integrations.tests.test_blockchain
coverage report
```

## 🔐 Security

### Best Practices
1. **Never commit private keys** to version control
2. **Use environment variables** for sensitive configuration
3. **Rotate keys periodically** (every 90 days recommended)
4. **Use dedicated wallet** for blockchain operations
5. **Monitor transactions** for unusual activity
6. **Test on testnet** before production deployment

### Privacy Compliance (Philippine Regulations)
- ✅ Only cryptographic hashes stored on-chain
- ✅ No sensitive personal information on blockchain
- ✅ **Data Privacy Act of 2012 (RA 10173)** compliant design
- ✅ Follows **NPC Circular 16-01** on Security of Personal Data
- ✅ Adheres to **DOH regulations** on medical records management
- ✅ Implements data minimization principles
- ✅ Supports data subject rights (access, correction, erasure)
- ✅ Design aligns with international standards (ISO 27001, GDPR principles)

## 💰 Cost Optimization

### Recommended Approach
1. **Batch Submissions**: Submit 20-50 visits at once
2. **Off-Peak Times**: Submit during low gas price periods
3. **Layer 2 Networks**: Use Polygon or Arbitrum for lower costs
4. **Scheduled Jobs**: Daily/weekly batch submissions

### Cost Comparison
| Network | Single Visit | Batch (50) | Per Visit |
|---------|-------------|------------|-----------|
| Ethereum | $6 | $120 | $2.40 |
| Polygon | $0.01 | $0.50 | $0.01 |
| Arbitrum | $0.10 | $5 | $0.10 |

## 🛠️ Maintenance

### Regular Tasks
```bash
# Check pending submissions
python manage.py shell -c "from integrations.models import BlockchainRecord; print(BlockchainRecord.objects.filter(tx_id__isnull=True).count())"

# Submit pending visits (weekly)
python manage.py submit_to_blockchain --batch-size 50

# Verify integrity (monthly)
python manage.py verify_blockchain --all --limit 1000
```

### Monitoring
- Monitor wallet balance
- Track gas costs
- Alert on failed transactions
- Verify hash integrity regularly

## 🐛 Troubleshooting

See [`docs/BLOCKCHAIN_SETUP.md`](../docs/BLOCKCHAIN_SETUP.md#troubleshooting) for detailed troubleshooting guide.

Common issues:
- Connection errors → Check RPC URL
- Insufficient funds → Add ETH to wallet
- Transaction failed → Verify authorization
- Hash mismatch → Investigate data tampering

## 📊 Architecture

```
┌─────────────────────────────────────────────────────────┐
│                  Django Backend                          │
│  ┌────────────┐    ┌──────────────┐    ┌────────────┐ │
│  │ Visit      │───▶│ blockchain.py│───▶│ Web3 Client│ │
│  │ Finalized  │    │ (Hash)       │    │            │ │
│  └────────────┘    └──────────────┘    └─────┬──────┘ │
│                           │                    │        │
│                           ▼                    │        │
│                    ┌──────────────┐           │        │
│                    │ BlockchainRec│           │        │
│                    │ (Local DB)   │           │        │
│                    └──────────────┘           │        │
└────────────────────────────────────────────────┼────────┘
                                                 │
                                                 ▼
                                    ┌─────────────────────┐
                                    │ Ethereum Blockchain │
                                    │  Smart Contract     │
                                    │  (Immutable Hash)   │
                                    └─────────────────────┘
```

## 📝 License

This blockchain integration is part of the LifeX-api system.

## 🤝 Support

For issues or questions:
1. Check documentation in `docs/`
2. Review smart contract code
3. Check integration tests
4. Review error logs

## ✨ What's Next?

### Future Enhancements
- [ ] Automated scheduled submissions
- [ ] Real-time blockchain monitoring dashboard
- [ ] Multi-signature wallet support
- [ ] Integration with IPFS for document storage
- [ ] Support for multiple blockchain networks
- [ ] Automated gas price optimization
- [ ] Patient-facing verification portal

---

**Created**: 2026-02-08  
**Version**: 1.0.0  
**Compatible with**: LifeX-api Django Backend
