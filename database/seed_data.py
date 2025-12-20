"""
Seed sample data for the analytics database.
Generates realistic e-commerce and employee data.
"""
import random
from datetime import datetime, timedelta
from decimal import Decimal
from typing import List, Tuple
from loguru import logger

from database.db_manager import db_manager


# Sample data pools
FIRST_NAMES = ["James", "Mary", "John", "Patricia", "Robert", "Jennifer", "Michael", "Linda",
               "William", "Elizabeth", "David", "Barbara", "Richard", "Susan", "Joseph", "Jessica",
               "Thomas", "Sarah", "Charles", "Karen", "Christopher", "Nancy", "Daniel", "Lisa"]

LAST_NAMES = ["Smith", "Johnson", "Williams", "Brown", "Jones", "Garcia", "Miller", "Davis",
              "Rodriguez", "Martinez", "Hernandez", "Lopez", "Gonzalez", "Wilson", "Anderson",
              "Thomas", "Taylor", "Moore", "Jackson", "Martin", "Lee", "Thompson", "White"]

CITIES = ["New York", "Los Angeles", "Chicago", "Houston", "Phoenix", "Philadelphia", "San Antonio",
          "San Diego", "Dallas", "San Jose", "Austin", "Jacksonville", "Seattle", "Denver", "Boston",
          "Miami", "Atlanta", "Portland", "Detroit", "Minneapolis"]

STATES = ["NY", "CA", "IL", "TX", "AZ", "PA", "TX", "CA", "TX", "CA", "TX", "FL", "WA", "CO", "MA",
          "FL", "GA", "OR", "MI", "MN"]

PRODUCT_CATEGORIES = {
    "Electronics": ["Laptop", "Smartphone", "Tablet", "Headphones", "Camera", "Smart Watch"],
    "Clothing": ["T-Shirt", "Jeans", "Dress", "Jacket", "Shoes", "Sweater"],
    "Home & Garden": ["Sofa", "Dining Table", "Lamp", "Rug", "Bedding", "Garden Tools"],
    "Sports": ["Running Shoes", "Yoga Mat", "Dumbbell Set", "Bicycle", "Tennis Racket", "Fitness Tracker"],
    "Books": ["Fiction Novel", "Biography", "Cookbook", "Self-Help", "Technical Manual", "Children's Book"]
}

BRANDS = ["BrandA", "BrandB", "BrandC", "Premium", "Value", "Elite", "Classic", "Modern"]

DEPARTMENTS = ["Engineering", "Sales", "Marketing", "Human Resources", "Finance", "Operations", "Customer Support"]

JOB_TITLES = {
    "Engineering": ["Software Engineer", "Senior Engineer", "Lead Developer", "QA Engineer"],
    "Sales": ["Sales Representative", "Account Manager", "Sales Director", "Business Development Manager"],
    "Marketing": ["Marketing Manager", "Content Writer", "SEO Specialist", "Brand Manager"],
    "Human Resources": ["HR Manager", "Recruiter", "HR Generalist", "Training Coordinator"],
    "Finance": ["Financial Analyst", "Accountant", "Finance Manager", "Payroll Specialist"],
    "Operations": ["Operations Manager", "Supply Chain Analyst", "Logistics Coordinator"],
    "Customer Support": ["Support Agent", "Support Manager", "Customer Success Manager"]
}


def generate_customers(count: int = 300) -> List[Tuple]:
    """Generate sample customer data."""
    customers = []
    for i in range(1, count + 1):
        first_name = random.choice(FIRST_NAMES)
        last_name = random.choice(LAST_NAMES)
        email = f"{first_name.lower()}.{last_name.lower()}{i}@email.com"
        phone = f"+1-555-{random.randint(100, 999)}-{random.randint(1000, 9999)}"
        city_idx = random.randint(0, len(CITIES) - 1)
        city = CITIES[city_idx]
        state = STATES[city_idx]
        country = "USA"
        registration_date = datetime.now() - timedelta(days=random.randint(30, 1095))
        segment = random.choices(["VIP", "Regular", "New"], weights=[0.1, 0.7, 0.2])[0]

        customers.append((
            i, first_name, last_name, email, phone, city, state, country,
            registration_date.date(), segment
        ))

    return customers


def generate_products(count: int = 100) -> List[Tuple]:
    """Generate sample product data."""
    products = []
    product_id = 1

    for category, items in PRODUCT_CATEGORIES.items():
        for item in items:
            for _ in range(count // (len(PRODUCT_CATEGORIES) * len(items))):
                product_name = f"{random.choice(BRANDS)} {item}"
                brand = random.choice(BRANDS)
                unit_price = round(random.uniform(10, 500), 2)
                cost_price = round(unit_price * random.uniform(0.4, 0.7), 2)
                stock_quantity = random.randint(0, 500)
                created_date = datetime.now() - timedelta(days=random.randint(180, 1095))

                products.append((
                    product_id, product_name, category, item, brand,
                    unit_price, cost_price, stock_quantity, created_date.date()
                ))
                product_id += 1

    return products[:count]


def generate_orders_and_items(
    customer_count: int = 300,
    product_count: int = 150,
    order_count: int = 1000
) -> Tuple[List[Tuple], List[Tuple]]:
    """Generate sample orders and order items."""
    orders = []
    order_items = []
    item_id = 1

    for order_id in range(1, order_count + 1):
        customer_id = random.randint(1, customer_count)
        order_date = datetime.now() - timedelta(days=random.randint(0, 365))
        ship_date = order_date + timedelta(days=random.randint(1, 3))
        delivery_date = ship_date + timedelta(days=random.randint(2, 7))
        shipping_cost = round(random.uniform(5, 25), 2)
        status = random.choices(
            ["Pending", "Shipped", "Delivered", "Cancelled"],
            weights=[0.1, 0.2, 0.65, 0.05]
        )[0]
        payment_method = random.choice(["Credit Card", "PayPal", "Bank Transfer"])

        orders.append((
            order_id, customer_id, order_date.date(), ship_date.date(),
            delivery_date.date(), shipping_cost, status, payment_method
        ))

        # Generate 1-5 items per order
        num_items = random.randint(1, 5)
        for _ in range(num_items):
            product_id = random.randint(1, product_count)
            quantity = random.randint(1, 5)
            unit_price = round(random.uniform(10, 500), 2)
            discount_percent = random.choices([0, 5, 10, 15, 20], weights=[0.6, 0.2, 0.1, 0.05, 0.05])[0]
            line_total = round(unit_price * quantity * (1 - discount_percent / 100), 2)

            order_items.append((
                item_id, order_id, product_id, quantity, unit_price,
                discount_percent, line_total
            ))
            item_id += 1

    return orders, order_items


def generate_employees(count: int = 50) -> List[Tuple]:
    """Generate sample employee data."""
    employees = []

    for i in range(1, count + 1):
        first_name = random.choice(FIRST_NAMES)
        last_name = random.choice(LAST_NAMES)
        email = f"{first_name.lower()}.{last_name.lower()}{i}@company.com"
        department = random.choice(DEPARTMENTS)
        job_title = random.choice(JOB_TITLES[department])

        # Salary based on role
        base_salary = random.randint(40000, 150000)
        salary = round(base_salary, -3)  # Round to nearest thousand

        hire_date = datetime.now() - timedelta(days=random.randint(30, 3650))
        manager_id = random.randint(1, max(1, i - 1)) if i > 5 else None
        city = random.choice(CITIES)

        employees.append((
            i, first_name, last_name, email, department, job_title,
            salary, hire_date.date(), manager_id, city
        ))

    return employees


def seed_database():
    """Seed the database with sample data."""
    try:
        logger.info("Starting database seeding...")

        session = db_manager.get_session()

        # Check if data already exists
        from sqlalchemy import text
        result = session.execute(text("SELECT COUNT(*) FROM customers"))
        count = result.scalar()
        if count > 0:
            logger.info("Database already contains data. Skipping seed.")
            session.close()
            return

        # Generate data - Enhanced for production demo
        logger.info("Generating enhanced sample data for production demo...")
        customers = generate_customers(300)  # More customers
        products = generate_products(150)    # More products
        orders, order_items = generate_orders_and_items(300, 150, 1000)  # More orders
        employees = generate_employees(75)   # More employees

        # Insert customers
        logger.info(f"Inserting {len(customers)} customers...")
        for customer in customers:
            session.execute(
                text("""INSERT INTO customers 
                   (customer_id, first_name, last_name, email, phone, city, state, country, 
                    registration_date, customer_segment)
                   VALUES (:id, :first, :last, :email, :phone, :city, :state, :country, :reg, :segment)"""),
                {"id": customer[0], "first": customer[1], "last": customer[2], "email": customer[3],
                 "phone": customer[4], "city": customer[5], "state": customer[6], "country": customer[7],
                 "reg": customer[8], "segment": customer[9]}
            )

        # Insert products
        logger.info(f"Inserting {len(products)} products...")
        for product in products:
            session.execute(
                text("""INSERT INTO products 
                   (product_id, product_name, category, subcategory, brand, unit_price, 
                    cost_price, stock_quantity, created_date)
                   VALUES (:id, :name, :cat, :subcat, :brand, :price, :cost, :stock, :created)"""),
                {"id": product[0], "name": product[1], "cat": product[2], "subcat": product[3],
                 "brand": product[4], "price": product[5], "cost": product[6], "stock": product[7],
                 "created": product[8]}
            )

        # Insert orders
        logger.info(f"Inserting {len(orders)} orders...")
        for order in orders:
            session.execute(
                text("""INSERT INTO orders 
                   (order_id, customer_id, order_date, ship_date, delivery_date, 
                    shipping_cost, order_status, payment_method)
                   VALUES (:id, :cust, :odate, :sdate, :ddate, :ship, :status, :payment)"""),
                {"id": order[0], "cust": order[1], "odate": order[2], "sdate": order[3],
                 "ddate": order[4], "ship": order[5], "status": order[6], "payment": order[7]}
            )

        # Insert order items
        logger.info(f"Inserting {len(order_items)} order items...")
        for item in order_items:
            session.execute(
                text("""INSERT INTO order_items 
                   (item_id, order_id, product_id, quantity, unit_price, 
                    discount_percent, line_total)
                   VALUES (:id, :oid, :pid, :qty, :price, :disc, :total)"""),
                {"id": item[0], "oid": item[1], "pid": item[2], "qty": item[3],
                 "price": item[4], "disc": item[5], "total": item[6]}
            )

        # Insert employees
        logger.info(f"Inserting {len(employees)} employees...")
        for employee in employees:
            session.execute(
                text("""INSERT INTO employees 
                   (employee_id, first_name, last_name, email, department, job_title, 
                    salary, hire_date, manager_id, city)
                   VALUES (:id, :first, :last, :email, :dept, :title, :sal, :hire, :mgr, :city)"""),
                {"id": employee[0], "first": employee[1], "last": employee[2], "email": employee[3],
                 "dept": employee[4], "title": employee[5], "sal": employee[6], "hire": employee[7],
                 "mgr": employee[8], "city": employee[9]})


        session.commit()
        logger.info("Database seeding completed successfully!")

    except Exception as e:
        logger.error(f"Failed to seed database: {e}")
        session.rollback()
        raise
    finally:
        session.close()


if __name__ == "__main__":
    # Initialize schema first
    db_manager.initialize_schema("database/schema.sql")
    # Seed data
    seed_database()

