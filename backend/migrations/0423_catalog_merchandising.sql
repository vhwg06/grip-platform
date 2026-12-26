-- Product editorial merchandising authority. One optional independent attention signal per model.
ALTER TABLE products ADD COLUMN merchandising text CHECK(merchandising IN ('new','hot','bestseller'));
