-- Redshift-compatible DDL. Runs against Postgres locally; production-ready for Redshift.
-- DISTSTYLE/DISTKEY/SORTKEY/ENCODE are Redshift-only; commented here and expanded in prod.sql.

CREATE SCHEMA IF NOT EXISTS gold;

CREATE TABLE IF NOT EXISTS gold.orders_daily (
    ds                date        NOT NULL,
    country           char(2)     NOT NULL,
    currency          varchar(3)  NOT NULL,
    orders            integer     NOT NULL,
    gmv               numeric(18, 2) NOT NULL,
    unique_customers  integer     NOT NULL,
    computed_at       timestamp   NOT NULL,
    PRIMARY KEY (ds, country, currency)
);

CREATE INDEX IF NOT EXISTS idx_orders_daily_ds ON gold.orders_daily (ds);

CREATE TABLE IF NOT EXISTS gold.customers_scd2 (
    customer_sk        bigserial   PRIMARY KEY,
    customer_id        varchar(64) NOT NULL,
    email_hash         varchar(64),
    country            char(2),
    valid_from         timestamp   NOT NULL,
    valid_to           timestamp,
    is_current         boolean     NOT NULL DEFAULT true
);

CREATE INDEX IF NOT EXISTS idx_customers_scd2_id ON gold.customers_scd2 (customer_id);
CREATE INDEX IF NOT EXISTS idx_customers_scd2_cur ON gold.customers_scd2 (is_current);
