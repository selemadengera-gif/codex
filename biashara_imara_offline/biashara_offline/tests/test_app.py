import sqlite3
from biashara import create_app

def test_initial_admin_and_login(tmp_path):
    app=create_app({"TESTING":True,"DATABASE":str(tmp_path/"test.db"),"SECRET_KEY":"test"})
    client=app.test_client()
    response=client.post("/login",data={"username":"admin","password":"Badili123!"},follow_redirects=True)
    assert response.status_code==200
    assert b"Dashibodi" in response.data

def test_products_persist(tmp_path):
    app=create_app({"TESTING":True,"DATABASE":str(tmp_path/"test.db"),"SECRET_KEY":"test"})
    client=app.test_client()
    client.post("/login",data={"username":"admin","password":"Badili123!"})
    response=client.post("/products",data={"sku":"A1","name":"Sukari","category":"Chakula","cost":"2000","price":"2500","stock":"20","min_stock":"3"},follow_redirects=True)
    assert response.status_code==200
    with sqlite3.connect(str(tmp_path/"test.db")) as db:
        assert db.execute("SELECT stock FROM products WHERE sku='A1'").fetchone()[0]==20
