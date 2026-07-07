# IBKR Parquet Files Description

| Parquet File               | What's Inside                                 | Sample Row |
|----------------------------|-----------------------------------------------|------------|
| **ibkr_nav**               | Portfolio totals by asset class               | `Cash: <amount> EUR · Stock: <amount> EUR · Crypto: <amount> EUR` |
| **ibkr_open_positions**    | Every holding with current value               | `VOO: <shares> shares, value $<amount>` |
| **ibkr_cash_report**       | Cash flow by currency                         | `EUR deposits: <amount> YTD, USD dividends: <amount> YTD` |
| **ibkr_mtm_performance**  | Per‑symbol P/L this period                    | `VOO: $<amount>, GLDM: $<amount>` |
| **ibkr_mtd_ytd_performance**| Month‑to‑date & year‑to‑date P/L              | `VOO MTD: <amount>, YTD: <amount>` |
| **ibkr_instruments**       | Symbol metadata                               | `VOO → "VANGUARD S&P 500 ETF", conid <conid>` |
| **ibkr_account_info**      | Account metadata (name, ID, base currency)   | `Name: <Account Holder>, Account ID: <account-id>, Base Currency: EUR` |
| **ibkr_nav_change**        | NAV movement summary                          | `Starting: <amount> → Ending: <amount>` |
