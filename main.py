import yfinance as yf
import pandas as pd
import seaborn as sns 
import matplotlib.pyplot as plt 
import numpy as np 

def get_metrics(ticker):
    t = yf.Ticker(ticker)  # stock profile stored in t
    
    # Price
    try:
        price = t.fast_info.last_price
    except:
        hist = t.history(period="1d")
        price = float(hist["Close"].iloc[-1]) if not hist.empty else None
    
    info = t.info
    data = t.incomestmt
    financials = t.financials
    cashflow = t.cashflow
    
    # Market cap, debt, cash → EV
    mar_cap = info.get("marketCap")
    total_debt = info.get("totalDebt") 
    cash = info.get("totalCash")
    ev = (mar_cap or 0) + (total_debt or 0) - (cash or 0)

    # Revenue, EBIT, EBITDA
    revenue = info.get("totalRevenue")
    ebit = None
    ebitda = None
    try:
        if "Pretax Income" in data.index:   # sometimes naming varies
            ebit = data.loc["Pretax Income"][0]
        if "EBITDA" in data.index:
            ebitda = data.loc["EBITDA"][0]
    except:
        pass
    
    # Free Cash Flow
    fcf = None
    try:
        fcf = cashflow.loc["Total Cash From Operating Activities"][0] - cashflow.loc["Capital Expenditures"][0]
    except:
        pass

    # Multiples
    ev_ebit = ev / ebit if ev and ebit else None
    ev_ebitda = ev / ebitda if ev and ebitda else None
    ev_fcf = ev / fcf if ev and fcf else None
    # NOTE: EV/Sales disabled as per your request

    # Margins + efficiency
    gross_margin = info.get("grossMargins")
    op_margin = info.get("operatingMargins")
    net_margin = info.get("profitMargins")
    asset_turnover = info.get("assetTurnover")
    
    capex = None
    opex = None
    try:
        capex = cashflow.loc["Capital Expenditures"][0]
        opex = financials.loc["Operating Expense"][0]
    except:
        pass

    return {
        "EV/EBIT": ev_ebit,
        "EV/EBITDA": ev_ebitda,
        "EV/FCF": ev_fcf,
        "Gross Margin": gross_margin,
        "Operating Margin": op_margin,
        "Net Margin": net_margin,
        "Asset Turnover": asset_turnover,
        "CapEx": capex,
        "OpEx": opex
    }

# Interactive input loop
stocks = {}
while True:
    ticker = input("Enter a stock: ").strip()
    if ticker == "":
        break
    try:
        metrics = get_metrics(ticker)
        metrics = {k: v for k, v in metrics.items() if v is not None}
        stocks[ticker] = metrics
    except Exception as e:
        print(f"Error fetching {ticker}: {e}")
    
    print("\nStock Metrics:")
    for sym, vals in stocks.items():
        print(f"\n{sym}:")
        for k, v in vals.items():
            print(f"  {k}: {v}")

# Convert to DataFrame
df = pd.DataFrame(stocks).T

# Sector statistics
sector_median = df.median(numeric_only=True)
sector_std = df.std(numeric_only=True)

# Rankings + z-scores
percentiles = df.rank(pct=True)
derviation = (df - sector_median)/ sector_std
ranks = df.rank(method="min", ascending=True)
percentile_ranks = df.rank(pct=True)
z_scores = (df - sector_median) / sector_std 

# Leaderboard
avg_rank = ranks.mean(axis=1)
leaderboard = avg_rank.sort_values().to_frame("Avg Rank")
print("\nLeaderboard:")
print(leaderboard)   

# Heatmaps
plt.figure(figsize=(12, 6))
sns.heatmap(percentiles, annot=True, cmap="Blues", cbar=True)
plt.title("Percentile Rank Heatmap")
plt.show()

plt.figure(figsize=(12, 6))
sns.heatmap(derviation, annot=True, cmap="RdBu", center=0, cbar=True)
plt.title("Deviation from Median (σ units)")
plt.show()
