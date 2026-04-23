-- Production Redshift DDL (Redshift-native features: DISTKEY, SORTKEY, ENCODE, DISTSTYLE).

CREATE SCHEMA IF NOT EXISTS gold;

CREATE TABLE IF NOT EXISTS gold.orders_daily (
    ds                date        NOT NULL ENCODE az64,
    country           char(2)     NOT NULL ENCODE zstd,
    currency          varchar(3)  NOT NULL ENCODE zstd,
    orders            integer     NOT NULL ENCODE az64,
    gmv               numeric(18, 2) NOT NULL ENCODE az64,
    unique_customers  integer     NOT NULL ENCODE az64,
    computed_at       timestamp   NOT NULL ENCODE az64
)
DISTSTYLE KEY
DISTKEY (country)
COMPOUND SORTKEY (ds, country);

CREATE TABLE IF NOT EXISTS gold.customers_scd2 (
    customer_sk        bigint      IDENTITY(1,1),
    customer_id        varchar(64) NOT NULL ENCODE zstd,
    email_hash         varchar(64) ENCODE zstd,
    country            char(2)     ENCODE zstd,
    valid_from         timestamp   NOT NULL,
    valid_to           timestamp,
    is_current         boolean     NOT NULL DEFAULT true
)
DISTSTYLE KEY
DISTKEY (customer_id)
COMPOUND SORTKEY (customer_id, valid_from);

-- Materialized view for BI acceleration
CREATE MATERIALIZED VIEW IF NOT EXISTS gold.mv_sales_360
AUTO REFRESH YES
AS
SELECT ds,
       country,
       SUM(orders) AS orders,
       SUM(gmv)    AS gmv,
       SUM(unique_customers) AS unique_customers
FROM gold.orders_daily
GROUP BY ds, country;

-- Maintenance commands
-- VACUUM FULL gold.orders_daily;
-- ANALYZE gold.orders_daily PREDICATE COLUMNS;
