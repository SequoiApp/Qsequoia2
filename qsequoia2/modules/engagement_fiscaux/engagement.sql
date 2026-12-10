
CREATE TABLE IF NOT EXISTS "engagement_fiscal" (
    "fid"        INTEGER PRIMARY KEY AUTOINCREMENT,
    "NOM"        TEXT NOT NULL UNIQUE,
    "TYPE"       TEXT NOT NULL,
    "DATE_DEBUT" DATE,
    "DATE_FIN"   DATE
);

CREATE TABLE IF NOT EXISTS "engagement_fiscal_parca" (
    "fid"                   INTEGER PRIMARY KEY AUTOINCREMENT,
    "engagement_fiscal_fid" INTEGER NOT NULL,
    "PARCA_IDU"             TEXT NOT NULL,
    UNIQUE ("engagement_fiscal_fid", "PARCA_IDU"),
    FOREIGN KEY ("engagement_fiscal_fid") REFERENCES "engagement_fiscal"("fid") ON DELETE CASCADE
);

INSERT OR IGNORE INTO gpkg_contents (table_name, data_type, identifier)
VALUES ('engagement_fiscal', 'attributes', 'engagement_fiscal'),
       ('engagement_fiscal_parca', 'attributes', 'engagement_fiscal_parca');
