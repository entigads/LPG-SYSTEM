from datetime import datetime

from database import get_connection
from models.customer import get_customer_by_id, update_customer

MONTHLY_INTEREST_RATE = 0.10   # 10% per month


def apply_monthly_interest_manually():
    """Manually trigger monthly 10% interest application for customers with outstanding credit balances"""
    conn = get_connection()
    cursor = conn.cursor(dictionary=True)
    try:
        cursor.callproc("ApplyMonthlyInterest")
        conn.commit()
        return True
    except Exception as e:
        conn.rollback()
        print(f"Error applying monthly interest: {e}")
        return False
    finally:
        cursor.close()
        conn.close()


def get_customers_with_outstanding_credit():
    """Get all customers with outstanding credit balances (unpaid credit sales)"""
    conn = get_connection()
    cursor = conn.cursor(dictionary=True)
    try:
        cursor.execute("""
            SELECT DISTINCT c.customer_id, c.name, c.current_balance, MIN(s.sale_date) as first_credit_date
            FROM customers c
            INNER JOIN sales s ON c.customer_id = s.customer_id
            WHERE s.payment_method = 'CREDIT'
                AND s.status != 'PAID'
                AND c.is_deleted = FALSE
                AND c.current_balance > 0
            GROUP BY c.customer_id, c.name, c.current_balance
            ORDER BY c.customer_id
        """)
        results = cursor.fetchall()
        return results
    finally:
        cursor.close()
        conn.close()


def get_customers_eligible_for_interest():
    """Get customers whose credit balance has been outstanding for at least 30 days"""
    conn = get_connection()
    cursor = conn.cursor(dictionary=True)
    try:
        cursor.execute("""
            SELECT DISTINCT c.customer_id, c.name, c.current_balance, MIN(s.sale_date) as first_credit_date,
                    DATEDIFF(NOW(), MIN(s.sale_date)) as days_outstanding
            FROM customers c
            INNER JOIN sales s ON c.customer_id = s.customer_id
            WHERE s.payment_method = 'CREDIT'
                AND s.status != 'PAID'
                AND c.is_deleted = FALSE
                AND c.current_balance > 0
                AND DATEDIFF(NOW(), MIN(s.sale_date)) >= 30
            GROUP BY c.customer_id, c.name, c.current_balance
            ORDER BY days_outstanding DESC
        """)
        results = cursor.fetchall()
        return results
    finally:
        cursor.close()
        conn.close()


def add_payment(customer_id, amount, notes=None):
    customer = get_customer_by_id(customer_id)
    if customer is None:
        raise ValueError("Customer not found")

    current_balance = float(customer.get("current_balance", 0.0))
    updated = max(0.0, current_balance - float(amount))

    update_customer(customer_id, current_balance=updated)
    return updated


def get_customer_balance(customer_id):
    customer = get_customer_by_id(customer_id)
    return float(customer.get("current_balance", 0.0)) if customer else None