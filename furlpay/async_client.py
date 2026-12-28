"""Async access to the Furlpay API using the standard library."""

from __future__ import annotations

import asyncio
from functools import partial
from typing import Any, Callable, Dict

from .client import Furlpay


class AsyncFurlpay:
    """Awaitable counterpart to Furlpay for asyncio applications."""

    def __init__(self, api_key: str, base_url: str = "https://api.furlpay.app"):
        self._client = Furlpay(api_key=api_key, base_url=base_url)

    async def _run(
        self, method: Callable[..., Dict[str, Any]], /, *args: Any, **kwargs: Any
    ) -> Dict[str, Any]:
        loop = asyncio.get_running_loop()
        return await loop.run_in_executor(None, partial(method, *args, **kwargs))

    async def wallets_retrieve(self) -> Dict[str, Any]:
        return await self._run(self._client.wallets_retrieve)

    async def wallets_transfer(
        self, *, destination: str, amount: float, token: str, chain: str, signature: str
    ) -> Dict[str, Any]:
        return await self._run(
            self._client.wallets_transfer,
            destination=destination,
            amount=amount,
            token=token,
            chain=chain,
            signature=signature,
        )

    async def banking_provision(self, currency: str) -> Dict[str, Any]:
        return await self._run(self._client.banking_provision, currency)

    async def cards_list(self) -> Dict[str, Any]:
        return await self._run(self._client.cards_list)

    async def cards_update_settings(self, **kwargs: Any) -> Dict[str, Any]:
        return await self._run(self._client.cards_update_settings, **kwargs)

    async def investing_portfolio(self) -> Dict[str, Any]:
        return await self._run(self._client.investing_portfolio)

    async def investing_create_order(
        self, *, symbol: str, side: str, notional: float, type: str = "market"
    ) -> Dict[str, Any]:
        return await self._run(
            self._client.investing_create_order,
            symbol=symbol,
            side=side,
            notional=notional,
            type=type,
        )

    async def swaps_quote(self, **kwargs: Any) -> Dict[str, Any]:
        return await self._run(self._client.swaps_quote, **kwargs)

    async def compliance_verify_identity(self, **kwargs: Any) -> Dict[str, Any]:
        return await self._run(self._client.compliance_verify_identity, **kwargs)
