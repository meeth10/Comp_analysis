from abc import ABC, abstractmethod

class MarketDataProvider(ABC):
    @abstractmethod
    def get_price(self, ticker: str): ...
    @abstractmethod
    def get_market_cap(self, ticker: str): ...
    @abstractmethod
    def get_shares_outstanding(self, ticker: str): ...
    @abstractmethod
    def get_enterprise_value(self, ticker: str): ...

class YFinanceMarketDataProvider(MarketDataProvider):
    def _ticker(self, ticker):
        import yfinance as yf
        return yf.Ticker(ticker)
    def get_price(self, ticker):
        t = self._ticker(ticker)
        return t.fast_info.get("last_price")
    def get_market_cap(self, ticker):
        return self._ticker(ticker).info.get("marketCap")
    def get_shares_outstanding(self, ticker):
        return self._ticker(ticker).info.get("sharesOutstanding")
    def get_enterprise_value(self, ticker):
        info = self._ticker(ticker).info
        return (info.get("marketCap") or 0) + (info.get("totalDebt") or 0) - (info.get("totalCash") or 0)
