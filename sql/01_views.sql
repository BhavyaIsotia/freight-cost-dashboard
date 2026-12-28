-- Load the raw CSVs and define the shared views every analysis uses.
-- Only freight Northbridge actually paid counts as Northbridge spend.
CREATE OR REPLACE VIEW shipments AS
SELECT *, date_trunc('month', ship_date) AS month
FROM read_csv_auto('data/raw/shipments.csv');

CREATE OR REPLACE VIEW claims    AS SELECT * FROM read_csv_auto('data/raw/claims.csv');
CREATE OR REPLACE VIEW budget    AS SELECT * FROM read_csv_auto('data/raw/budget.csv');
CREATE OR REPLACE VIEW carriers  AS SELECT * FROM read_csv_auto('data/raw/carriers.csv');
CREATE OR REPLACE VIEW sites     AS SELECT * FROM read_csv_auto('data/raw/sites.csv');
CREATE OR REPLACE VIEW customers AS SELECT * FROM read_csv_auto('data/raw/customers.csv');

CREATE OR REPLACE VIEW our_spend AS
SELECT * FROM shipments WHERE actual_payer = 'Northbridge';
