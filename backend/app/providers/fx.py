from abc import ABC, abstractmethod
from datetime import UTC, date, datetime
import requests

class FXProvider(ABC):
    @abstractmethod
    def get_rate(self, base_currency: str, quote_currency: str, rate_date: date | None = None) -> dict: ...

class FXProviderError(RuntimeError):
    pass

class FrankfurterFXProvider(FXProvider):
    def get_rate(self, base_currency: str, quote_currency: str, rate_date: date | None = None) -> dict:
        requested_date = rate_date.isoformat() if rate_date else None
        if base_currency == quote_currency:
            return {"rate": 1.0, "requested_date": requested_date, "retrieved_at": datetime.now(UTC), "source": "identity"}
        day = requested_date or "latest"
        try:
            response = requests.get(f"https://api.frankfurter.app/{day}", params={"from": base_currency, "to": quote_currency}, timeout=10)
            response.raise_for_status()
            data = response.json()
            return {"rate": float(data["rates"][quote_currency]), "requested_date": requested_date, "rate_date": data.get("date"), "retrieved_at": datetime.now(UTC), "source": "frankfurter.app"}
        except Exception as exc:
            raise FXProviderError(f"FX rate unavailable for {base_currency}/{quote_currency} on {day}: {exc}") from exc
