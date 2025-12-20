# Example Queries for Talk to Data

This file contains example natural language questions and their expected SQL outputs.

## Sales Analytics

### Question: "Top 5 products by revenue"
**Expected SQL:**
```sql
SELECT 
    p.product_name,
    SUM(oi.line_total) AS total_revenue
FROM products p
JOIN order_items oi ON p.product_id = oi.product_id
GROUP BY p.product_id, p.product_name
ORDER BY total_revenue DESC
LIMIT 5
```

### Question: "Monthly sales trend for 2024"
**Expected SQL:**
```sql
SELECT 
    strftime('%Y-%m', o.order_date) AS month,
    SUM(oi.line_total) AS total_sales
FROM orders o
JOIN order_items oi ON o.order_id = oi.order_id
WHERE o.order_date >= '2024-01-01'
GROUP BY month
ORDER BY month
```

### Question: "Revenue by product category"
**Expected SQL:**
```sql
SELECT 
    p.category,
    SUM(oi.line_total) AS total_revenue,
    COUNT(DISTINCT oi.order_id) AS order_count
FROM products p
JOIN order_items oi ON p.product_id = oi.product_id
GROUP BY p.category
ORDER BY total_revenue DESC
```

## HR Analytics

### Question: "Average salary by department"
**Expected SQL:**
```sql
SELECT 
    department,
    AVG(salary) AS average_salary,
    COUNT(*) AS employee_count
FROM employees
GROUP BY department
ORDER BY average_salary DESC
```

### Question: "Top 10 highest paid employees"
**Expected SQL:**
```sql
SELECT 
    first_name,
    last_name,
    department,
    job_title,
    salary
FROM employees
ORDER BY salary DESC
LIMIT 10
```

### Question: "Employees earning more than $80,000"
**Expected SQL:**
```sql
SELECT 
    first_name,
    last_name,
    department,
    job_title,
    salary
FROM employees
WHERE salary > 80000
ORDER BY salary DESC
```

## Customer Analytics

### Question: "Customer distribution by city"
**Expected SQL:**
```sql
SELECT 
    city,
    state,
    COUNT(*) AS customer_count
FROM customers
GROUP BY city, state
ORDER BY customer_count DESC
```

### Question: "VIP customers with most orders"
**Expected SQL:**
```sql
SELECT 
    c.first_name,
    c.last_name,
    c.customer_segment,
    COUNT(o.order_id) AS order_count,
    SUM(oi.line_total) AS total_spent
FROM customers c
JOIN orders o ON c.customer_id = o.customer_id
JOIN order_items oi ON o.order_id = oi.order_id
WHERE c.customer_segment = 'VIP'
GROUP BY c.customer_id, c.first_name, c.last_name, c.customer_segment
ORDER BY total_spent DESC
LIMIT 10
```

### Question: "New customers registered in last 30 days"
**Expected SQL:**
```sql
SELECT 
    first_name,
    last_name,
    email,
    city,
    registration_date
FROM customers
WHERE registration_date >= date('now', '-30 days')
ORDER BY registration_date DESC
```

## Product Analytics

### Question: "Products with low stock (less than 50 units)"
**Expected SQL:**
```sql
SELECT 
    product_name,
    category,
    brand,
    stock_quantity,
    unit_price
FROM products
WHERE stock_quantity < 50
ORDER BY stock_quantity ASC
```

### Question: "Most expensive products by category"
**Expected SQL:**
```sql
SELECT 
    category,
    product_name,
    brand,
    unit_price
FROM products
WHERE (category, unit_price) IN (
    SELECT category, MAX(unit_price)
    FROM products
    GROUP BY category
)
ORDER BY unit_price DESC
```

## Order Analytics

### Question: "Orders by status"
**Expected SQL:**
```sql
SELECT 
    order_status,
    COUNT(*) AS order_count,
    SUM(shipping_cost) AS total_shipping
FROM orders
GROUP BY order_status
ORDER BY order_count DESC
```

### Question: "Average order value by payment method"
**Expected SQL:**
```sql
SELECT 
    o.payment_method,
    COUNT(DISTINCT o.order_id) AS order_count,
    AVG(oi.line_total) AS avg_order_value
FROM orders o
JOIN order_items oi ON o.order_id = oi.order_id
GROUP BY o.payment_method
ORDER BY avg_order_value DESC
```

## Complex Queries

### Question: "Customer lifetime value - top 20 customers"
**Expected SQL:**
```sql
SELECT 
    c.customer_id,
    c.first_name || ' ' || c.last_name AS customer_name,
    c.city,
    c.customer_segment,
    COUNT(DISTINCT o.order_id) AS total_orders,
    SUM(oi.line_total) AS lifetime_value
FROM customers c
JOIN orders o ON c.customer_id = o.customer_id
JOIN order_items oi ON o.order_id = oi.order_id
GROUP BY c.customer_id, customer_name, c.city, c.customer_segment
ORDER BY lifetime_value DESC
LIMIT 20
```

### Question: "Product performance: revenue vs margin"
**Expected SQL:**
```sql
SELECT 
    p.product_name,
    p.category,
    SUM(oi.quantity) AS units_sold,
    SUM(oi.line_total) AS total_revenue,
    SUM(oi.quantity * p.cost_price) AS total_cost,
    SUM(oi.line_total) - SUM(oi.quantity * p.cost_price) AS profit_margin
FROM products p
JOIN order_items oi ON p.product_id = oi.product_id
GROUP BY p.product_id, p.product_name, p.category
ORDER BY profit_margin DESC
LIMIT 10
```

## Tips for Best Results

1. **Be specific**: Instead of "show sales", say "show monthly sales for 2024"
2. **Include timeframes**: "last month", "in 2024", "last 30 days"
3. **Specify aggregations**: "average", "total", "count", "top 5"
4. **Mention sorting**: "highest to lowest", "alphabetically", "by date"
5. **Use table names**: "from employees", "customer data", "product sales"

## Testing Without API Key

If you want to test the application without an LLM API key, you can:

1. Copy SQL queries from this file
2. Paste them directly into the SQL display section
3. Click "Execute" to see results

This lets you test the query execution and visualization features independently.

