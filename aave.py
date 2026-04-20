"""Aave V3 chain-read helpers.

Exposes ``AaveClient`` which resolves the USDC aToken address at startup and
then reads available liquidity on demand. Available liquidity = raw USDC
balance held by the aUSDC contract (what Aave's UI calls "Available
liquidity").
"""

from decimal import Decimal
from typing import Final

from web3 import Web3
from web3.contract import Contract

# Ethereum mainnet addresses.
USDC_ADDRESS: Final[str] = Web3.to_checksum_address(
    "0xa0b86991c6218b36c1d19d4a2e9eb0ce3606eb48"
)
AAVE_V3_POOL_ADDRESS: Final[str] = Web3.to_checksum_address(
    "0x87870Bca3F3fD6335C3F4ce8392D69350B4fA4E2"
)

# USDC has 6 decimals.
USDC_DECIMALS: Final[int] = 6

# Minimal ABI for ``balanceOf`` — the only USDC read we need.
USDC_ABI: Final[list] = [
    {
        "inputs": [{"name": "account", "type": "address"}],
        "name": "balanceOf",
        "outputs": [{"name": "", "type": "uint256"}],
        "stateMutability": "view",
        "type": "function",
    }
]

# Minimal ABI for Pool.getReserveData — returns the full ReserveData struct.
# Index 8 of the tuple is ``aTokenAddress``.
POOL_ABI: Final[list] = [
    {
        "inputs": [{"name": "asset", "type": "address"}],
        "name": "getReserveData",
        "outputs": [
            {
                "components": [
                    {"name": "configuration", "type": "uint256"},
                    {"name": "liquidityIndex", "type": "uint128"},
                    {"name": "currentLiquidityRate", "type": "uint128"},
                    {"name": "variableBorrowIndex", "type": "uint128"},
                    {"name": "currentVariableBorrowRate", "type": "uint128"},
                    {"name": "currentStableBorrowRate", "type": "uint128"},
                    {"name": "lastUpdateTimestamp", "type": "uint40"},
                    {"name": "id", "type": "uint16"},
                    {"name": "aTokenAddress", "type": "address"},
                    {"name": "stableDebtTokenAddress", "type": "address"},
                    {"name": "variableDebtTokenAddress", "type": "address"},
                    {"name": "interestRateStrategyAddress", "type": "address"},
                    {"name": "accruedToTreasury", "type": "uint128"},
                    {"name": "unbacked", "type": "uint128"},
                    {"name": "isolationModeTotalDebt", "type": "uint128"},
                ],
                "name": "",
                "type": "tuple",
            }
        ],
        "stateMutability": "view",
        "type": "function",
    }
]


class AaveClient:
    """Reads USDC liquidity from the Aave V3 pool on Ethereum mainnet."""

    def __init__(self, rpc_url: str) -> None:
        """Build a client bound to ``rpc_url`` and resolve the aUSDC address."""
        self.w3: Web3 = Web3(Web3.HTTPProvider(rpc_url, request_kwargs={"timeout": 30}))
        if not self.w3.is_connected():
            raise RuntimeError(f"RPC endpoint unreachable: {rpc_url}")

        pool: Contract = self.w3.eth.contract(address=AAVE_V3_POOL_ADDRESS, abi=POOL_ABI)
        reserve_data = pool.functions.getReserveData(USDC_ADDRESS).call()
        # Index 8 in the ReserveData struct is aTokenAddress.
        self.atoken_address: str = Web3.to_checksum_address(reserve_data[8])

        self.usdc: Contract = self.w3.eth.contract(address=USDC_ADDRESS, abi=USDC_ABI)

    def get_available_liquidity(self) -> Decimal:
        """Return available withdrawal liquidity in USDC (human-readable)."""
        raw: int = self.usdc.functions.balanceOf(self.atoken_address).call()
        return Decimal(raw) / Decimal(10**USDC_DECIMALS)

    def get_block_number(self) -> int:
        """Return the current head block number."""
        return self.w3.eth.block_number
