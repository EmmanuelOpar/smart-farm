import psycopg2

def get_conn():
    return psycopg2.connect( host="localhost",dbname="smart_farm", user="postgres",password="67466676",port=5432,)

def get_farmers():
    conn = get_conn()
    cur = conn.cursor()
    cur.execute("SELECT farmer_id, name FROM farmers ORDER BY name")
    rows = cur.fetchall()
    cur.close()
    conn.close()
    return rows

def get_products():
    conn = get_conn()
    cur = conn.cursor()
    cur.execute("""
        SELECT p.produce_id, p.product_name, p.quantity, p.price,
               p.description, f.name, p.date_added
        FROM products p
        LEFT JOIN farmers f ON p.farmer_id = f.farmer_id
        ORDER BY p.produce_id
    """)
    rows = cur.fetchall()
    cur.close()
    conn.close()
    return rows

def add_product(farmer_id, name, quantity, price, description):
    conn = get_conn()
    cur = conn.cursor()
    cur.execute(
        """INSERT INTO products (farmer_id, product_name, quantity, price, description)
           VALUES (%s, %s, %s, %s, %s)""",
        (farmer_id, name, quantity, price, description),
    )
    conn.commit()
    cur.close()
    conn.close()


def get_providers():
    conn = get_conn()
    cur = conn.cursor()
    cur.execute("""
        SELECT provider_id, name, phone, location, service_type
        FROM service_provider ORDER BY name
    """)
    rows = cur.fetchall()
    cur.close()
    conn.close()
    return rows

def add_provider(name, phone, location, service_type):
    conn = get_conn()
    cur = conn.cursor()
    cur.execute(
        """INSERT INTO service_provider (name, phone, location, service_type)
           VALUES (%s, %s, %s, %s)""",
        (name, phone, location, service_type),
    )
    conn.commit()
    cur.close()
    conn.close()


def get_bookings():
    conn = get_conn()
    cur = conn.cursor()
    cur.execute("""
        SELECT b.booking_id, f.name, p.name, p.service_type,
               b.booking_date, b.status
        FROM service_booking b
        LEFT JOIN farmers f ON b.farmer_id = f.farmer_id
        LEFT JOIN service_provider p ON b.provider_id = p.provider_id
        ORDER BY b.booking_id DESC
    """)
    rows = cur.fetchall()
    cur.close()
    conn.close()
    return rows

def add_booking(farmer_id, provider_id, booking_date, status):
    conn = get_conn()
    cur = conn.cursor()
    cur.execute(
        """INSERT INTO service_booking (farmer_id, provider_id, booking_date, status)
           VALUES (%s, %s, COALESCE(%s::date, CURRENT_DATE), %s)""",
        (farmer_id, provider_id, booking_date, status),
    )
    conn.commit()
    cur.close()
    conn.close()    

def get_loans():
    conn = get_conn()
    cur = conn.cursor()
    cur.execute("""
        SELECT l.loan_id, f.name, l.amount, l.interest_rate,
               l.application_date, l.status, l.repayment_method,
               COALESCE(SUM(r.amount_paid), 0) AS paid,
               l.amount * (1 + l.interest_rate / 100)
                 - COALESCE(SUM(r.amount_paid), 0) AS balance
        FROM loan l
        LEFT JOIN farmers f ON l.farmer_id = f.farmer_id
        LEFT JOIN loan_repayment r ON r.loan_id = l.loan_id
        GROUP BY l.loan_id, f.name
        ORDER BY l.loan_id DESC
    """)
    rows = cur.fetchall()
    cur.close()
    conn.close()
    return rows


def add_loan(farmer_id, amount, interest_rate, repayment_method):
    conn = get_conn()
    cur = conn.cursor()
    cur.execute(
        """INSERT INTO loan (farmer_id, amount, interest_rate, status, repayment_method)
           VALUES (%s, %s, %s, 'pending', %s)""",
        (farmer_id, amount, interest_rate, repayment_method),
    )
    conn.commit()
    cur.close()
    conn.close()


def update_loan_status(loan_id, status):
    conn = get_conn()
    cur = conn.cursor()
    cur.execute("UPDATE loan SET status = %s WHERE loan_id = %s", (status, loan_id))
    conn.commit()
    cur.close()
    conn.close()


def add_repayment(loan_id, amount_paid):
    conn = get_conn()
    cur = conn.cursor()
    
    cur.execute(
        """INSERT INTO loan_repayment (loan_id, amount_paid, balance)
           SELECT l.loan_id, %s::numeric,
                  l.amount * (1 + l.interest_rate / 100)
                  - COALESCE((SELECT SUM(amount_paid) FROM loan_repayment
                              WHERE loan_id = l.loan_id), 0)
                  - %s::numeric
           FROM loan l WHERE l.loan_id = %s""",
        (amount_paid, amount_paid, loan_id),
    )
   
    cur.execute(
        """UPDATE loan SET status = 'repaid'
           WHERE loan_id = %s
             AND amount * (1 + interest_rate / 100) <=
                 (SELECT COALESCE(SUM(amount_paid), 0)
                  FROM loan_repayment WHERE loan_id = %s)""",
        (loan_id, loan_id),
    )
    conn.commit()
    cur.close()
    conn.close()    


def get_farmer_by_phone(phone):
    conn = get_conn()
    cur = conn.cursor()
    cur.execute(
        "SELECT farmer_id, name, password FROM farmers WHERE phone = %s",
        (phone,),
    )
    row = cur.fetchone()
    cur.close()
    conn.close()
    return row


def register_farmer(name, phone, location, email, password_hash):
    conn = get_conn()
    cur = conn.cursor()
    cur.execute(
        """INSERT INTO farmers (name, phone, location, email, password)
           VALUES (%s, %s, %s, %s, %s)""",
        (name, phone, location, email or None, password_hash),
    )
    conn.commit()
    cur.close()
    conn.close()    

def get_utilities():
    conn = get_conn()
    cur = conn.cursor()
    cur.execute("SELECT utility_id, utility_name FROM utility ORDER BY utility_id")
    rows = cur.fetchall()
    cur.close()
    conn.close()
    return rows

def get_utility_orders(farmer_id=None):
    conn = get_conn()
    cur = conn.cursor()
    cur.execute(
        """SELECT o.utility_order_id, f.name, o.utility_id, o.quality, o.order_date
           FROM utility_order o
           LEFT JOIN farmers f ON o.farmer_id = f.farmer_id
           WHERE (%s IS NULL OR o.farmer_id = %s)
           ORDER BY o.utility_order_id DESC""",
        (farmer_id, farmer_id),
    )
    rows = cur.fetchall()
    cur.close()
    conn.close()
    return rows


def add_utility_order(farmer_id, utility_id, quantity):
    conn = get_conn()
    cur = conn.cursor()
    cur.execute(
        """INSERT INTO utility_order (farmer_id, utility_id, quality)
           VALUES (%s, %s, %s)""",
        (farmer_id, utility_id, quantity),
    )
    conn.commit()
    cur.close()
    conn.close()