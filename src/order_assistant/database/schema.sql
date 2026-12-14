-- Multi-Agent Industrial Order Assistant
-- Initial SQLite database schema

CREATE TABLE IF NOT EXISTS customers (
    id INTEGER PRIMARY KEY,
    customer_code TEXT NOT NULL UNIQUE,
    company_name TEXT NOT NULL,
    contact_name TEXT,
    email TEXT NOT NULL UNIQUE COLLATE NOCASE,
    phone TEXT,
    street_address TEXT,
    postal_code TEXT,
    city TEXT,
    country TEXT NOT NULL DEFAULT 'FI',
    is_active INTEGER NOT NULL DEFAULT 1
        CHECK (is_active IN (0, 1)),
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
) STRICT;


CREATE TABLE IF NOT EXISTS product_categories (
    id INTEGER PRIMARY KEY,
    category_code TEXT NOT NULL UNIQUE,
    name TEXT NOT NULL,
    description TEXT
) STRICT;


CREATE TABLE IF NOT EXISTS products (
    id INTEGER PRIMARY KEY,
    sku TEXT NOT NULL UNIQUE COLLATE NOCASE,
    category_id INTEGER NOT NULL,
    name TEXT NOT NULL,
    description TEXT,
    unit TEXT NOT NULL DEFAULT 'pcs',
    is_active INTEGER NOT NULL DEFAULT 1
        CHECK (is_active IN (0, 1)),

    FOREIGN KEY (category_id)
        REFERENCES product_categories(id)
) STRICT;


CREATE TABLE IF NOT EXISTS product_aliases (
    id INTEGER PRIMARY KEY,
    product_id INTEGER NOT NULL,
    alias TEXT NOT NULL COLLATE NOCASE,
    language TEXT NOT NULL
        CHECK (language IN ('fi', 'en')),

    UNIQUE (product_id, alias, language),

    FOREIGN KEY (product_id)
        REFERENCES products(id)
) STRICT;


CREATE TABLE IF NOT EXISTS prices (
    id INTEGER PRIMARY KEY,
    product_id INTEGER NOT NULL,
    unit_price_cents INTEGER NOT NULL
        CHECK (unit_price_cents >= 0),
    currency TEXT NOT NULL DEFAULT 'EUR'
        CHECK (currency = 'EUR'),
    valid_from TEXT NOT NULL,
    valid_until TEXT,

    CHECK (
        valid_until IS NULL
        OR valid_until >= valid_from
    ),

    UNIQUE (product_id, valid_from),

    FOREIGN KEY (product_id)
        REFERENCES products(id)
) STRICT;


CREATE TABLE IF NOT EXISTS inventory (
    product_id INTEGER PRIMARY KEY,
    quantity_on_hand INTEGER NOT NULL DEFAULT 0
        CHECK (quantity_on_hand >= 0),
    quantity_reserved INTEGER NOT NULL DEFAULT 0
        CHECK (quantity_reserved >= 0),

    available_stock INTEGER GENERATED ALWAYS AS (
        quantity_on_hand - quantity_reserved
    ) STORED,

    updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,

    CHECK (quantity_reserved <= quantity_on_hand),

    FOREIGN KEY (product_id)
        REFERENCES products(id)
) STRICT;


CREATE TABLE IF NOT EXISTS discount_rules (
    id INTEGER PRIMARY KEY,
    customer_id INTEGER,
    category_id INTEGER,
    minimum_quantity INTEGER NOT NULL DEFAULT 1
        CHECK (minimum_quantity > 0),
    discount_bps INTEGER NOT NULL
        CHECK (discount_bps BETWEEN 0 AND 10000),
    is_active INTEGER NOT NULL DEFAULT 1
        CHECK (is_active IN (0, 1)),

    FOREIGN KEY (customer_id)
        REFERENCES customers(id),

    FOREIGN KEY (category_id)
        REFERENCES product_categories(id)
) STRICT;


CREATE TABLE IF NOT EXISTS orders (
    id INTEGER PRIMARY KEY,
    order_number TEXT NOT NULL UNIQUE,
    customer_id INTEGER NOT NULL,

    request_type TEXT NOT NULL
        CHECK (request_type IN ('QUOTATION', 'ORDER')),

    status TEXT NOT NULL DEFAULT 'DRAFT'
        CHECK (
            status IN (
                'DRAFT',
                'PENDING_APPROVAL',
                'APPROVED',
                'REJECTED',
                'COMMITTED',
                'CANCELLED'
            )
        ),

    subtotal_cents INTEGER NOT NULL DEFAULT 0
        CHECK (subtotal_cents >= 0),

    discount_cents INTEGER NOT NULL DEFAULT 0
        CHECK (discount_cents >= 0),

    total_cents INTEGER NOT NULL DEFAULT 0
        CHECK (total_cents >= 0),

    currency TEXT NOT NULL DEFAULT 'EUR'
        CHECK (currency = 'EUR'),

    version INTEGER NOT NULL DEFAULT 1
        CHECK (version >= 1),

    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    approved_at TEXT,
    approved_by TEXT,

    CHECK (discount_cents <= subtotal_cents),

    CHECK (
        total_cents = subtotal_cents - discount_cents
    ),

    CHECK (
        status NOT IN ('APPROVED', 'COMMITTED')
        OR (
            approved_at IS NOT NULL
            AND approved_by IS NOT NULL
        )
    ),

    FOREIGN KEY (customer_id)
        REFERENCES customers(id)
) STRICT;


CREATE TABLE IF NOT EXISTS order_items (
    id INTEGER PRIMARY KEY,
    order_id INTEGER NOT NULL,
    product_id INTEGER NOT NULL,

    quantity INTEGER NOT NULL
        CHECK (quantity > 0),

    unit_price_cents INTEGER NOT NULL
        CHECK (unit_price_cents >= 0),

    discount_cents INTEGER NOT NULL DEFAULT 0
        CHECK (discount_cents >= 0),

    line_total_cents INTEGER NOT NULL
        CHECK (line_total_cents >= 0),

    CHECK (
        line_total_cents =
        quantity * unit_price_cents - discount_cents
    ),

    FOREIGN KEY (order_id)
        REFERENCES orders(id),

    FOREIGN KEY (product_id)
        REFERENCES products(id)
) STRICT;


CREATE TABLE IF NOT EXISTS deliveries (
    id INTEGER PRIMARY KEY,
    order_id INTEGER NOT NULL UNIQUE,
    street_address TEXT NOT NULL,
    postal_code TEXT NOT NULL,
    city TEXT NOT NULL,
    country TEXT NOT NULL DEFAULT 'FI',
    delivery_method TEXT NOT NULL,
    requested_delivery_date TEXT,
    estimated_delivery_date TEXT,
    delivery_cost_cents INTEGER NOT NULL DEFAULT 0
        CHECK (delivery_cost_cents >= 0),

    FOREIGN KEY (order_id)
        REFERENCES orders(id)
) STRICT;


CREATE TABLE IF NOT EXISTS audit_events (
    id INTEGER PRIMARY KEY,
    request_id TEXT NOT NULL,
    order_id INTEGER,
    actor TEXT NOT NULL,
    event_type TEXT NOT NULL,
    details TEXT,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,

    FOREIGN KEY (order_id)
        REFERENCES orders(id)
) STRICT;


CREATE INDEX IF NOT EXISTS idx_products_category
    ON products(category_id);

CREATE INDEX IF NOT EXISTS idx_product_aliases_alias
    ON product_aliases(alias);

CREATE INDEX IF NOT EXISTS idx_prices_product
    ON prices(product_id, valid_from);

CREATE INDEX IF NOT EXISTS idx_orders_customer
    ON orders(customer_id);

CREATE INDEX IF NOT EXISTS idx_order_items_order
    ON order_items(order_id);

CREATE INDEX IF NOT EXISTS idx_audit_events_request
    ON audit_events(request_id);
