from abc import ABC, abstractmethod
from datetime import UTC, date, datetime
import requests

class FXProvider(ABC):
    @abstractmethod
    def get_rate(self, base_currency: str, quote_currency: str, rate_date: date | None = None) -> dict: ...

class FrankfurterFXProvider(FXProvider):
    def get_rate(self, base_currency: str, quote_currency: str, rate_date: date | None = None) -> dict:
        if base_currency == quote_currency:
            return {"rate": 1.0, "timestamp": datetime.now(UTC), "source": "identity"}
        day = rate_date.isoformat() if rate_date else "latest"
        response = requests.get(f"https://api.frankfurter.app/{day}", params={"from": base_currency, "to": quote_currency}, timeout=10)
        response.raise_for_status()
        data = response.json()
        return {"rate": float(data["rates"][quote_currency]), "timestamp": datetime.now(UTC), "source": "frankfurter.app"}
