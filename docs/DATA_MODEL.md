# Data Model Specification

## Datasets & Tables (aligned with your BigQuery naming)

| Dataset | Table | Description | Partitioning | Clustering |
|---------|-------|-------------|----------------|------------|
| **finance_raw** | `ibkr_raw` | Raw IBKR CSV rows loaded from GCS (Parquet) | `date` (derived from filename) | None |
| | `raw_ing` | Raw ING CSV rows | `date` | None |
| | `raw_revolut` | Raw Revolut CSV rows | `date` | None |
| | `raw_finpension` | Raw FinPension CSV rows | `date` | None |
| | `raw_mapfre` | Raw Mapfre CSV rows | `date` | None |
| **finance_staging** | `stg_ibkr_transactions` | Cleaned & standardised IBKR data – unified column names, type‑cast, deduped | `transaction_date` | `account_id` |
| | `ing` | Normalised ING data | `transaction_date` | `account_id` |
| | `revolut` | Normalised Revolut data | `transaction_date` | `account_id` |
| | `finpension` | Normalised FinPension data | `transaction_date` | `account_id` |
| | `mapfre` | Normalised Mapfre data | `transaction_date` | `account_id` |
| **finance_marts** | `fact_finance_transactions` | Final fact table (union of all cleaned tables). Columns: `transaction_date`, `account_id`, `instrument_id`, `amount_usd`, `transaction_type`, `provider` | `transaction_date` | `account_id`, `instrument_id` |
| | `dim_date` | Date dimension – year, month, quarter, day‑of‑week | `date` | None |
| | `dim_account` | Account dimension – name, type, currency | `account_id` | None |
| **analytics_finance** | `financial_aggregated` | Final aggregated view used for reporting. Example columns: `transaction_date`, `total_amount_usd`, `transaction_type`, `provider` | `transaction_date` | `provider` |
| | `daily_cash_flow` | Daily cash‑flow per account | `transaction_date` | `account_id` |
| | `monthly_pnl` | Monthly profit and loss per instrument | `month` | `instrument_id` |

## Column Standardisation (example)

| Unified Column | Possible Source Names |
|----------------|------------------------|
| `transaction_date` | `date`, `transaction_date`, `Timestamp` |
| `account_id` | `account`, `account_id`, `accountNumber` |
| `instrument_id` | `ticker`, `symbol`, `instrument` |
| `amount_usd` | `amount`, `value`, `price` (converted to USD) |
| `transaction_type` | `type`, `transaction_type`, `operation` |
| `provider` | auto‑filled by dbt based on source table |

## Relationships

- **Fact → Date Dim**: `transaction_date` → `dim_date.date` (one‑to‑many)
- **Fact → Account Dim**: `account_id` → `dim_account.account_id` (one‑to‑many)
- **Fact → Instrument** (if you add an instrument dimension later)

## Incremental Strategy

`fact_financial_transactions` is materialised as **incremental** in dbt:
- New rows are appended based on the `transaction_date` partition.
- Existing partitions are not rewritten, keeping processing fast and cost‑effective.

## Validation Tests (dbt)

Add the following tests in `tests/`:
- `not_null` on `transaction_date`, `account_id`, `amount_usd`
- `unique` on combination of (`transaction_date`, `account_id`, `instrument_id`, `provider`)
- `accepted_values` for `transaction_type` (e.g., `['BUY', 'SELL', 'DIVIDEND']`)

---

Adjust the schemas as needed for any additional providers or custom fields. Keep this document in sync with your dbt model definitions.