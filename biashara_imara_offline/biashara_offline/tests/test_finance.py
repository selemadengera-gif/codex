import pytest
from biashara.finance import to_cents, calculate_totals, profit_for_sale

def test_money_to_cents_exact():
    assert to_cents("123.45") == 12345

def test_tax_discount_totals():
    result=calculate_totals([{"unit_price_cents":10000,"quantity":2}],1000,18)
    assert result == {"subtotal":20000,"discount":1000,"tax":3420,"total":22420}

def test_profit():
    assert profit_for_sale([{"unit_price_cents":1500,"unit_cost_cents":900,"quantity":3}],100)==1700

def test_invalid_discount():
    with pytest.raises(ValueError):
        calculate_totals([{"unit_price_cents":100,"quantity":1}],101,18)
