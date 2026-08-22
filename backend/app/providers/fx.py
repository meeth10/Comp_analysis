from abc import ABC, abstractmethod
from datetime import date, datetime, timezone
import requests

class FXProvider(ABC):
    @abstractmethod
    def get_rate(self, base_currency: str, quote_currency: str, rate_date: date | None = None) -> dict: ...

class FrankfurterFXProvider(FXProvider):
    def get_rate(self, base_currency: str, quote_currency: str, rate_date: date | None = None) -> dict:
        if base_currency == quote_currency:
            return {
                "rate": 1.0,
                "requested_date": None,
                "retrieved_at": datetime.now(timezone.utc),
                "source": "identity",
            }
        day = rate_date.isoformat() if rate_date else "latest"
        response = requests.get(f"https://api.frankfurter.app/{day}", params={"from": base_currency, "to": quote_currency}, timeout=10)
        response.raise_for_status()
        data = response.json()
        return {
            "rate": float(data["rates"][quote_currency]),
            "requested_date": rate_date,
            "rate_date": data.get("date"),
            "retrieved_at": datetime.now(timezone.utc),
            "source": "frankfurter.app",
        }
