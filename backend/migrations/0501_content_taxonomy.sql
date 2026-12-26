-- Managed taxonomy terms are stable labels; adding a value never mutates live editorial snapshots.
CREATE TABLE editorial_taxonomy (
 label text PRIMARY KEY CHECK (length(btrim(label)) BETWEEN 1 AND 80 AND label=btrim(label)),
 created_at timestamptz NOT NULL DEFAULT now()
);
CREATE UNIQUE INDEX editorial_taxonomy_normalized ON editorial_taxonomy(lower(label));
INSERT INTO editorial_taxonomy(label) VALUES
 ('Phòng khách'),('Phòng ngủ'),('Phòng bếp'),('Góc làm việc'),('Không gian nhỏ'),('Sắp xếp & lưu trữ'),('Làm việc tại nhà');
ALTER TABLE editorial_content ADD COLUMN created_at timestamptz NOT NULL DEFAULT now();
