import sqlite3
from contextlib import closing
from pathlib import Path


DB_PATH = Path(__file__).resolve().with_name("store.db")

SCHEMA = """
BEGIN;

CREATE TABLE products (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL UNIQUE,
    category TEXT NOT NULL,
    price REAL NOT NULL CHECK (price >= 0),
    description TEXT NOT NULL
);

CREATE TABLE reviews (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    product_id INTEGER NOT NULL REFERENCES products(id),
    rating REAL NOT NULL CHECK (rating BETWEEN 1 AND 5),
    reviewer_name TEXT NOT NULL,
    review_text TEXT NOT NULL
);

CREATE TABLE orders (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    product_id INTEGER NOT NULL REFERENCES products(id),
    product_name TEXT NOT NULL,
    price REAL NOT NULL CHECK (price >= 0),
    ordered_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_reviews_product_id ON reviews (product_id);
CREATE INDEX idx_orders_product_id ON orders (product_id);
"""

PRODUCTS = [
    (1, "Organic Raw Honey", "honey", 14.99, "Pure organic raw honey, unfiltered and cold-pressed"),
    (2, "Wildflower Honey", "honey", 12.99, "Natural wildflower honey from local beekeepers"),
    (3, "Organic Manuka Honey", "honey", 29.99, "Premium organic Manuka honey from New Zealand"),
    (4, "Clover Honey", "honey", 8.99, "Classic clover honey, smooth and sweet"),
    (5, "Organic Buckwheat Honey", "honey", 18.99, "Dark, robust organic buckwheat honey"),
    (6, "Orange Blossom Honey", "honey", 15.99, "Light and floral orange blossom honey"),
    (7, "Organic Acacia Honey", "honey", 17.99, "Light and mild organic acacia honey"),
    (8, "Creamed Honey", "honey", 11.99, "Smooth creamed honey with a spreadable texture"),
    (9, "Organic Extra Virgin Olive Oil", "oil", 16.99, "Cold-pressed organic olive oil with a fruity finish"),
    (10, "Coconut Oil", "oil", 12.49, "Refined coconut oil with a neutral flavor"),
    (11, "Organic Flaxseed Oil", "oil", 14.99, "Cold-pressed organic flaxseed oil for dressings"),
    (12, "Avocado Oil", "oil", 18.99, "Cold-pressed avocado oil with a mild taste"),
    (13, "Organic Almonds", "nuts", 11.99, "Raw organic almonds for snacks and baking"),
    (14, "Roasted Cashews", "nuts", 9.99, "Lightly salted dry-roasted cashews"),
    (15, "Organic Chia Seeds", "seeds", 8.49, "Organic black chia seeds for smoothies and puddings"),
    (16, "Mixed Nuts", "nuts", 13.99, "Mix of almonds, cashews, walnuts, and Brazil nuts"),
    (17, "Organic Quinoa", "grains", 10.99, "Organic white quinoa for salads and grain bowls"),
    (18, "Rolled Oats", "grains", 5.49, "Whole grain rolled oats for porridge and baking"),
    (19, "Brown Rice", "grains", 6.49, "Whole grain brown rice with a nutty taste"),
    (20, "Pearl Barley", "grains", 4.99, "Pearl barley for soups and stews"),
    (21, "Organic Pumpkin Seeds", "seeds", 7.99, "Shelled pumpkin seeds with a mild, earthy flavor"),
    (22, "Sunflower Seeds", "seeds", 5.99, "Unsalted sunflower kernels for salads"),
    (23, "Walnut Halves", "nuts", 12.49, "Shelled walnut halves for snacks and baking"),
    (24, "Dry-Roasted Pistachios", "nuts", 14.49, "Lightly salted pistachios in the shell"),
    (25, "Toasted Sesame Oil", "oil", 9.49, "Aromatic sesame oil for finishing dishes"),
    (26, "Grapeseed Oil", "oil", 10.99, "Neutral-tasting grapeseed oil for cooking"),
    (27, "Raw Cacao Nibs", "pantry", 8.99, "Unsweetened cacao nibs with a crunchy texture"),
    (28, "Pure Maple Syrup", "pantry", 15.49, "Amber maple syrup for pancakes and baking"),
    (29, "Unsweetened Coconut Flakes", "pantry", 5.49, "Unsweetened coconut flakes for toppings"),
    (30, "Red Lentils", "legumes", 4.49, "Dry split red lentils for soups and dals"),
    (31, "Chickpeas", "legumes", 4.99, "Dried chickpeas for hummus and stews"),
    (32, "Black Beans", "legumes", 4.79, "Dried black beans for bowls and chili"),
]

FIRST_REVIEWS = [
    (1, 5, "Alice", "Amazing honey! Best I've tried."),
    (1, 4, "Bob", "Good quality, will buy again."),
    (1, 5, "Carol", "Excellent raw flavor, very pure."),
    (1, 4.5, "Dave", "Very good. I love that it's unfiltered."),
    (2, 4, "Eve", "Decent honey for the price."),
    (2, 3.5, "Frank", "Average, nothing special."),
    (2, 4, "Grace", "Good everyday honey."),
    (3, 5, "Henry", "Worth every penny. Rich flavor."),
    (3, 4.5, "Iris", "Strong flavor and a thick texture."),
    (3, 5, "Jack", "Tasted great on toast."),
    (4, 3.5, "Kate", "Fine for tea, but nothing fancy."),
    (4, 3.5, "Leo", "A little generic for my taste."),
    (4, 3.5, "Mia", "Sweet and mild. It does the job."),
    (5, 5, "Noah", "Great with black tea."),
    (5, 4, "Olivia", "A strong and unusual taste."),
    (5, 5, "Paul", "Loved the depth of flavor."),
    (5, 4.5, "Quinn", "Good quality at this price."),
]

REVIEW_COMMENTS = {
    "honey": (
        "A good addition to breakfast.",
        "Worked well as a sweetener for tea.",
        "The flavor was stronger than expected.",
    ),
    "oil": (
        "Worked well in my kitchen.",
        "The bottle poured cleanly.",
        "I expected a different flavor profile.",
    ),
    "nuts": (
        "A convenient snack with a good crunch.",
        "The bag arrived sealed and fresh.",
        "The texture was less crisp than expected.",
    ),
    "seeds": (
        "Easy to mix into a bowl or smoothie.",
        "The packaging kept the contents fresh.",
        "The bag was smaller than I expected.",
    ),
    "grains": (
        "Cooked evenly and had a good texture.",
        "Worked well for weekly meal prep.",
        "I needed a little longer to cook it.",
    ),
    "pantry": (
        "Handy for breakfast and baking.",
        "The packaging arrived in good condition.",
        "The flavor was milder than I expected.",
    ),
    "legumes": (
        "Cooked well in a stew.",
        "Good value for batch cooking.",
        "I needed extra time to get a tender texture.",
    ),
}


def build_reviews():
    reviews = FIRST_REVIEWS.copy()

    for product_id, _, category, _, _ in PRODUCTS[5:]:
        positive, neutral, critical = REVIEW_COMMENTS[category]
        reviews.extend([
            (product_id, 4.5 + 0.5 * (product_id % 2), f"Shopper {product_id:02d}A", positive),
            (product_id, 4, f"Shopper {product_id:02d}B", neutral),
            (product_id, 3 + 0.5 * (product_id % 3), f"Shopper {product_id:02d}C", critical),
        ])

        if product_id in {9, 13, 17, 21}:
            reviews.append(
                (product_id, 4.5, f"Shopper {product_id:02d}D", "I would buy it again.")
            )

    return [
        (review_id, *review)
        for review_id, review in enumerate(reviews, start=130)
    ]


def main():
    try:
        with DB_PATH.open("xb"):
            pass
    except FileExistsError:
        print(f"{DB_PATH.name} sudah ada. Gunakan file tersebut.")
        return

    reviews = build_reviews()

    try:
        with closing(sqlite3.connect(DB_PATH)) as connection, connection:
            connection.execute("PRAGMA foreign_keys = ON")
            connection.executescript(SCHEMA)
            connection.executemany(
                "INSERT INTO products (id, name, category, price, description) VALUES (?, ?, ?, ?, ?)",
                PRODUCTS,
            )
            connection.executemany(
                "INSERT INTO reviews (id, product_id, rating, reviewer_name, review_text) VALUES (?, ?, ?, ?, ?)",
                reviews,
            )
    except Exception:
        DB_PATH.unlink()
        raise

    print(f"{DB_PATH.name} siap: {len(PRODUCTS)} produk, {len(reviews)} ulasan, 0 pesanan.")


if __name__ == "__main__":
    main()