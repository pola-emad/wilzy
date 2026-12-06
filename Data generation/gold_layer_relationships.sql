-- Run after gold_layer.sql has created and populated the Gold tables.
USE wilzy_case;
GO

IF NOT EXISTS (
    SELECT 1
    FROM sys.foreign_keys
    WHERE name = N'FK_fact_kyc_events_dim_users'
      AND parent_object_id = OBJECT_ID(N'gold.fact_kyc_events')
)
    ALTER TABLE gold.fact_kyc_events WITH CHECK
    ADD CONSTRAINT FK_fact_kyc_events_dim_users
        FOREIGN KEY (user_id) REFERENCES gold.dim_users (user_id);
GO

IF NOT EXISTS (
    SELECT 1
    FROM sys.foreign_keys
    WHERE name = N'FK_fact_deposits_dim_users'
      AND parent_object_id = OBJECT_ID(N'gold.fact_deposits')
)
    ALTER TABLE gold.fact_deposits WITH CHECK
    ADD CONSTRAINT FK_fact_deposits_dim_users
        FOREIGN KEY (user_id) REFERENCES gold.dim_users (user_id);
GO

IF NOT EXISTS (
    SELECT 1
    FROM sys.foreign_keys
    WHERE name = N'FK_fact_orders_dim_users'
      AND parent_object_id = OBJECT_ID(N'gold.fact_orders')
)
    ALTER TABLE gold.fact_orders WITH CHECK
    ADD CONSTRAINT FK_fact_orders_dim_users
        FOREIGN KEY (user_id) REFERENCES gold.dim_users (user_id);
GO

IF NOT EXISTS (
    SELECT 1
    FROM sys.foreign_keys
    WHERE name = N'FK_fact_fees_dim_users'
      AND parent_object_id = OBJECT_ID(N'gold.fact_fees')
)
    ALTER TABLE gold.fact_fees WITH CHECK
    ADD CONSTRAINT FK_fact_fees_dim_users
        FOREIGN KEY (user_id) REFERENCES gold.dim_users (user_id);
GO

IF NOT EXISTS (
    SELECT 1
    FROM sys.foreign_keys
    WHERE name = N'FK_fact_fees_fact_orders'
      AND parent_object_id = OBJECT_ID(N'gold.fact_fees')
)
    ALTER TABLE gold.fact_fees WITH CHECK
    ADD CONSTRAINT FK_fact_fees_fact_orders
        FOREIGN KEY (order_id) REFERENCES gold.fact_orders (order_id);
GO
