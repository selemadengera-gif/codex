from decimal import Decimal, ROUND_HALF_UP

def to_cents(amount):
    value = Decimal(str(amount))
    if value < 0: raise ValueError("Kiasi hakiwezi kuwa hasi.")
    return int((value * 100).quantize(Decimal("1"), rounding=ROUND_HALF_UP))

def money(cents):
    return f"{Decimal(int(cents))/100:,.2f}"

def calculate_totals(lines, discount_cents=0, tax_percent=0):
    subtotal = sum(int(line["unit_price_cents"]) * int(line["quantity"]) for line in lines)
    if discount_cents < 0 or discount_cents > subtotal:
        raise ValueError("Punguzo si sahihi.")
    taxable = subtotal - discount_cents
    tax = int((Decimal(taxable) * Decimal(str(tax_percent)) / 100).quantize(Decimal("1"), rounding=ROUND_HALF_UP))
    return {"subtotal": subtotal, "discount": discount_cents, "tax": tax, "total": taxable + tax}

def profit_for_sale(items, discount_cents=0):
    gross = sum(int(x["unit_price_cents"]-x["unit_cost_cents"]) * int(x["quantity"]) for x in items)
    return gross - int(discount_cents)
