"""
OriginChain PoC demo
- deploy local EVM contract
- authorize Generator A / Editor B
- create V1 image and register it
- edit V1 -> V2 and link previousVersion=V1
- block an unauthorized issuer
- verify hash
- show Platform X/Y reading the same on-chain state
"""

from pathlib import Path
import hashlib
from PIL import Image, ImageEnhance, ImageDraw
from web3 import Web3
from web3.providers.eth_tester import EthereumTesterProvider
from solcx import compile_source, install_solc, set_solc_version

ROOT = Path(__file__).resolve().parent
SOL_PATH = ROOT / "OriginChainRegistry.sol"
OUT = ROOT / "demo_output"
OUT.mkdir(exist_ok=True)

SOLC_VERSION = "0.8.24"


def sha256_bytes32(path: Path) -> bytes:
    """Return SHA-256 digest as 32-byte value for Solidity bytes32."""
    return hashlib.sha256(path.read_bytes()).digest()


def create_v1(path: Path):
    img = Image.new("RGB", (640, 360), "white")
    draw = ImageDraw.Draw(img)
    draw.rectangle((40, 40, 600, 320), outline="black", width=4)
    draw.text((80, 160), "OriginChain AI Content - V1", fill="black")
    img.save(path)


def create_v2(v1_path: Path, v2_path: Path):
    img = Image.open(v1_path).convert("RGB")
    img = ImageEnhance.Brightness(img).enhance(0.72)
    draw = ImageDraw.Draw(img)
    draw.text((80, 200), "Edited by Mock Editor B - V2", fill="black")
    img.save(v2_path)


print("\n[1] Solidity compiler setup")
install_solc(SOLC_VERSION)
set_solc_version(SOLC_VERSION)

source = SOL_PATH.read_text(encoding="utf-8")
compiled = compile_source(
    source,
    output_values=["abi", "bin"],
    solc_version=SOLC_VERSION
)

_, interface = compiled.popitem()
abi = interface["abi"]
bytecode = interface["bin"]

print("[2] Start local EVM (eth-tester)")
w3 = Web3(EthereumTesterProvider())

admin = w3.eth.accounts[0]
generator_a = w3.eth.accounts[1]
editor_b = w3.eth.accounts[2]
unauthorized = w3.eth.accounts[3]

print(" admin       :", admin)
print(" Generator A :", generator_a)
print(" Editor B    :", editor_b)
print(" unauthorized:", unauthorized)

print("\n[3] Deploy OriginChainRegistry")
Registry = w3.eth.contract(abi=abi, bytecode=bytecode)
tx_hash = Registry.constructor().transact({"from": admin})
receipt = w3.eth.wait_for_transaction_receipt(tx_hash)

registry = w3.eth.contract(address=receipt.contractAddress, abi=abi)
print(" contract:", registry.address)

print("\n[4] Authorize Generator A / Editor B")
for issuer in [generator_a, editor_b]:
    tx = registry.functions.authorizeIssuer(issuer).transact({"from": admin})
    w3.eth.wait_for_transaction_receipt(tx)

print(" Generator authorized:", registry.functions.authorizedIssuers(generator_a).call())
print(" Editor authorized   :", registry.functions.authorizedIssuers(editor_b).call())

print("\n[5] Generate V1 and register")
v1 = OUT / "V1.png"
create_v1(v1)
h1 = sha256_bytes32(v1)

tx = registry.functions.registerContent(
    "C001",
    "V1",
    h1
).transact({"from": generator_a})
w3.eth.wait_for_transaction_receipt(tx)

v1_record = registry.functions.getContent("C001", "V1").call()
print(" V1 file :", v1)
print(" V1 hash :", h1.hex())
print(" V1 record:", v1_record)

print("\n[6] Mock edit V1 -> V2 and register previousVersion=V1")
v2 = OUT / "V2.png"
create_v2(v1, v2)
h2 = sha256_bytes32(v2)

tx = registry.functions.addRevision(
    "C001",
    "V2",
    h2,
    "V1"
).transact({"from": editor_b})
w3.eth.wait_for_transaction_receipt(tx)

v2_record = registry.functions.getContent("C001", "V2").call()
print(" V2 file :", v2)
print(" V2 hash :", h2.hex())
print(" V2 record:", v2_record)
print(" versions:", registry.functions.getVersions("C001").call())

print("\n[7] Unauthorized issuer test")
try:
    fake_hash = hashlib.sha256(b"unauthorized file").digest()
    registry.functions.addRevision(
        "C001",
        "V3",
        fake_hash,
        "V2"
    ).transact({"from": unauthorized})
    print(" ERROR: unauthorized transaction unexpectedly succeeded")
except Exception:
    print(" PASS: unauthorized issuer was blocked")

print("\n[8] Hash verification")
print(
    " V1 original matches:",
    registry.functions.verifyFileHash("C001", "V1", sha256_bytes32(v1)).call()
)

tampered = OUT / "V1_tampered.png"
img = Image.open(v1).copy()
ImageDraw.Draw(img).text((10, 10), "tampered", fill="black")
img.save(tampered)

print(
    " tampered V1 matches:",
    registry.functions.verifyFileHash(
        "C001", "V1", sha256_bytes32(tampered)
    ).call()
)

print("\n[9] Platform X / Y read the same registry")
platform_x = registry.functions.getContent("C001", "V2").call()
platform_y = registry.functions.getContent("C001", "V2").call()

print(" Platform X:", platform_x)
print(" Platform Y:", platform_y)
print(" same result:", platform_x == platform_y)

print("\n[10] Correction / revocation history")
tx = registry.functions.changeStatus(
    "C001",
    "V2",
    1,  # Status.Corrected
    "PoC correction test"
).transact({"from": admin})
w3.eth.wait_for_transaction_receipt(tx)

print(" current V2:", registry.functions.getContent("C001", "V2").call())
print(" status history:", registry.functions.getStatusHistory("C001", "V2").call())

print("\n=== OriginChain PoC completed successfully ===")
