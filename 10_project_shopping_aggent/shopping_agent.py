from typing import Optional 
import os
from dotenv import load_dotenv
from langchain.agents import create_agent 
from langchain.tools import tool 
from langchain_core.messages import HumanMessage
from langchain_groq import ChatGroq
import json
import sqlite3
from contextlib import closing
import base64

from reviews_api import get_product_rating

load_dotenv()

DB_PATH = os.path.join(os.path.dirname(__file__), "store.db")

llm = ChatGroq(
    model="openai/gpt-oss-20b",
    temperature=0.0,
    reasoning_effort="low",
    model_kwargs={
        "parallel_tool_calls": False,
        "max_completion_tokens": 4096,
    },
)

vision_llm = ChatGroq(model = 'qwen/qwen3.8-27b')

@tool
def search_products(query: str, max_price: Optional[float] = None, is_organic: Optional[bool] = None,) -> str:
    """Search products by keyword, maximum price, and organic status."""
    sql = """
        SELECT id, name, category, price, description, is_organic
        FROM (
            SELECT id, name, category, price, description,
            LOWER(name) LIKE 'organic %' AS is_organic
            FROM products
        )
        WHERE 1 = 1
    """
    params = []

    if query:
        like = f"%{query}%"
        sql += " AND (name LIKE ? OR description LIKE ? OR category LIKE ?)"
        params.extend([like, like, like])

    if max_price is not None:
        sql += " AND price <= ?"
        params.append(max_price)

    if is_organic is not None:
        sql += " AND is_organic = ?"
        params.append(int(is_organic))

    with closing(sqlite3.connect(DB_PATH)) as conn:
        rows = conn.execute(sql, params).fetchall()

    products = [
        {
            "id": row[0],
            "name": row[1],
            "category": row[2],
            "price": row[3],
            "description": row[4],
            "is_organic": bool(row[5]),
        }
        for row in rows
    ]

    return json.dumps(products)

@tool 
def get_rating(product_id: int) -> str:
    """
    Get the average customer rating and total review count for a product by its ID.
    Returns a JSON object with: product_id, average_rating, review_count.
    """
    result = get_product_rating(product_id)
    return json.dumps(result)

@tool
def checkout(product_id: int)->str:
    """
    Place an order for the given product ID. Save the order to the database and return 
    a confirmation message with the order ID,product name, and price.
    """
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute('SELECT name, price FROM products WHERE id = ?', (product_id,))
    row = cursor.fetchone()

    if not row:
        conn.close()
        return f"Error: Product with ID {product_id} not found."

    name, price = row
    cursor.execute('INSERT INTO orders (product_id, product_name, price) VALUES (?,?,?)', (product_id, name, price),)
    order_id = cursor.lastrowid
    conn.commit()
    conn.close()

    return (
        f"Order #{order_id} confirmed! '{name}' has been successfully ordered for ${price:.2f}."
        f"Your order will arrive in 3-5 business days. Thank you for shopping with us!"
    )

@tool
def describe_product_image(image_path:str)->str:
    """ 
    Analyze the product image and return its key attributes as a JSON object.
    Use this when user uploads a photo of a product they are interested in. 
    The return atributes can be used directly with search_products.
    """

    with open(image_path, "rb") as f:
        image_data  = base64.b64encode(f.read()).decode()

    ext = os.path.splitext(image_path)[1].lower().lstrip('.')
    mime = 'image/jpeg' if ext in ('jpg', 'jpeg') else f'image/{ext}'

    message = HumanMessage(
        content=[
            {
                "type": "image_url",
                "image_url": {"url": f"data:{mime};base64,{image_data}"},
            },
            {
                "type": "text",
                "text": (
                    "Look at this product image and describe its key attributes.\n"
                    "Return only a JSON object with these fields:\n"
                    "- product_type: The product category, such as honey or shampoo.\n"
                    "- search_query: A short keyword to find similar products.\n"
                    "- is_organic: true if the label says organic, false if it "
                    "explicitly says non-organic, or null if unclear.\n"
                    "- description: One sentence describing the product."
                ),
            },
        ]
    )

    response = vision_llm.invoke([message])
    return response.content


# -- Agents --
agent = create_agent(
    tools = [search_products, get_rating, checkout, describe_product_image],
    model = llm,
    system_prompt = "You are a helpful shopping assistant. Follow these rules strictly.\n\n"
    "IMAGE SEARCH - whent the user provides an image path:\n"
    "1. call describe_product_image with the path to identify the product \n"
    "2. use the returned search_query and is_organic to call search_products\n"
    "3. Continue with the BROWSING flow from step 2 onwards\n\n"
    "BROWSING - when the user describes what they want to buy:\n"
    "1. Call search_products using only the product keyword, such as 'honey'. "
    "Pass the price limit and organic preference as separate arguments.\n"
    "2. After search_products returns, call get_rating for each candidate, "
    "one product at a time. Wait for each result before calling the next tool.\n"
    "3. Filter by the user's minimum rating. If no products qualify, "
    "tell the user in plain text. After checking all candidates, always give a final text answer.\n"
    "4. Present qualifying products as a numbered list. For each item use this exact format "
    "   (plain text, no backticks, no code blocks, no bold, no italic):\n\n"
    "   #<number>. <name> (ID:<product_id>) — $<price> ★<rating> — <organic or non-organic>\n\n"
    "   Add a blank line between each product entry for readability. "
    "   Always include (ID:X) so you can reference it later.\n"
    "5. If only one product qualifies, still show it in the list and ask: "
    "   'Would you like to order it? Just say yes or give me the number.'\n"
    "6. Do NOT call checkout at this stage.\n\n"
    "ORDERING — when the user confirms they want to buy (e.g. 'yes', 'sure', 'go ahead', "
    "'order number 2', 'the first one', 'get me #3'):\n"
    "1. Look at your previous message to find the (ID:X) for the chosen product "
    "   (if only one was listed and the user says 'yes', use that product's ID).\n"
    "2. Call checkout with that product_id (the number from (ID:X)).\n"
    "3. Confirm the order to the user in plain text.\n\n"
    "Never place an order unless the user explicitly confirms. "
    "Never guess a product_id — always take it from the (ID:X) in your own previous message."
)

if __name__ == "__main__":
    result = agent.invoke(
        {
            "messages": [
                {
                    "role": "user",
                    "content": (
                        "Find organic honey rated at least 4.5 stars and priced at most $20.")
                }
            ]
        }
    )
    last_message = result["messages"][-1]
    answer = last_message.text.strip()

    if answer:
        print(answer)
    else:
        print("Agent selesai tanpa jawaban teks.")
        print("Finish reason:", last_message.response_metadata.get("finish_reason"))

        for message in result["messages"]:
            for call in getattr(message, "tool_calls", []):
                print("Tool:", call["name"], "| Argumen:", call["args"])

            if message.type == "tool":
                print("Hasil tool:", message.content)

