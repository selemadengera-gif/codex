import csv, io, os, shutil, sqlite3
from datetime import date
from functools import wraps
from flask import Blueprint, render_template, request, redirect, url_for, session, flash, current_app, send_file, send_from_directory, abort
from werkzeug.security import check_password_hash, generate_password_hash
from .db import get_db
from .finance import to_cents, money, calculate_totals, profit_for_sale

bp = Blueprint("main", __name__)

def login_required(fn):
    @wraps(fn)
    def wrapped(*a, **kw):
        if not session.get("user_id"): return redirect(url_for("main.login"))
        return fn(*a, **kw)
    return wrapped

def admin_required(fn):
    @wraps(fn)
    def wrapped(*a, **kw):
        if session.get("role") != "admin": abort(403)
        return fn(*a, **kw)
    return wrapped

def audit(action, details):
    get_db().execute("INSERT INTO audit_log(user_id,action,details) VALUES(?,?,?)",
                     (session.get("user_id"), action, details))

@bp.app_template_filter("money")
def money_filter(cents): return money(cents)

@bp.route("/login", methods=["GET","POST"])
def login():
    if request.method == "POST":
        db=get_db(); user=db.execute("SELECT * FROM users WHERE username=?",(request.form.get("username","").strip(),)).fetchone()
        if user and check_password_hash(user["password_hash"], request.form.get("password","")):
            session.clear(); session.update(user_id=user["id"], username=user["username"], role=user["role"])
            audit("Kuingia","Mtumiaji ameingia"); db.commit()
            return redirect(url_for("main.dashboard"))
        flash("Jina la mtumiaji au nywila si sahihi.","error")
    return render_template("login.html")

@bp.route("/logout")
def logout():
    if session.get("user_id"): audit("Kutoka","Mtumiaji ametoka"); get_db().commit()
    session.clear(); return redirect(url_for("main.login"))

@bp.route("/")
@login_required
def dashboard():
    db=get_db()
    start=request.args.get("start",date.today().replace(day=1).isoformat())
    end=request.args.get("end",date.today().isoformat())
    sales=db.execute("SELECT COALESCE(SUM(total_cents),0) v FROM sales WHERE date(created_at) BETWEEN ? AND ?",(start,end)).fetchone()["v"]
    purchases=db.execute("SELECT COALESCE(SUM(total_cents),0) v FROM purchases WHERE date(created_at) BETWEEN ? AND ?",(start,end)).fetchone()["v"]
    expenses=db.execute("SELECT COALESCE(SUM(amount_cents),0) v FROM expenses WHERE date(created_at) BETWEEN ? AND ?",(start,end)).fetchone()["v"]
    cogs=db.execute("SELECT COALESCE(SUM(si.unit_cost_cents*si.quantity),0) v FROM sale_items si JOIN sales s ON s.id=si.sale_id WHERE date(s.created_at) BETWEEN ? AND ?",(start,end)).fetchone()["v"]
    profit=sales-cogs-expenses
    low=db.execute("SELECT * FROM products WHERE stock<=min_stock ORDER BY stock ASC LIMIT 8").fetchall()
    return render_template("dashboard.html", sales=sales,purchases=purchases,expenses=expenses,profit=profit,low=low,start=start,end=end)

@bp.route("/products",methods=["GET","POST"])
@login_required
def products():
    db=get_db()
    if request.method=="POST":
        try:
            sku=request.form["sku"].strip(); name=request.form["name"].strip()
            if not sku or not name: raise ValueError("Jaza SKU na jina la bidhaa.")
            cost=to_cents(request.form["cost"]); price=to_cents(request.form["price"])
            stock=int(request.form["stock"]); minimum=int(request.form["min_stock"])
            if stock<0 or minimum<0: raise ValueError("Stoku haiwezi kuwa hasi.")
            db.execute("INSERT INTO products(sku,name,category,cost_cents,price_cents,stock,min_stock) VALUES(?,?,?,?,?,?,?)",
                       (sku,name,request.form.get("category",""),cost,price,stock,minimum))
            audit("Bidhaa mpya",sku+" - "+name); db.commit(); flash("Bidhaa imesajiliwa.","success")
        except (ValueError,KeyError,sqlite3.IntegrityError) as e: db.rollback(); flash(str(e) or "SKU tayari ipo.","error")
        return redirect(url_for("main.products"))
    q=request.args.get("q","").strip()
    rows=db.execute("SELECT * FROM products WHERE sku LIKE ? OR name LIKE ? ORDER BY name",('%'+q+'%','%'+q+'%')).fetchall()
    return render_template("products.html",products=rows,q=q)

@bp.route("/contacts/<kind>",methods=["GET","POST"])
@login_required
def contacts(kind):
    if kind not in ("customers","suppliers"): abort(404)
    db=get_db()
    if request.method=="POST":
        name=request.form.get("name","").strip()
        if not name: flash("Jina linahitajika.","error")
        else:
            db.execute(f"INSERT INTO {kind}(name,phone,email,address) VALUES(?,?,?,?)",
                       (name,request.form.get("phone",""),request.form.get("email",""),request.form.get("address","")))
            audit("Mawasiliano mapya",kind+": "+name); db.commit(); flash("Taarifa zimehifadhiwa.","success")
        return redirect(url_for("main.contacts",kind=kind))
    rows=db.execute(f"SELECT * FROM {kind} ORDER BY name").fetchall()
    return render_template("contacts.html",kind=kind,rows=rows)

def record_document(kind):
    db=get_db()
    try:
        ids=request.form.getlist("product_id[]"); quantities=request.form.getlist("quantity[]")
        if not ids: raise ValueError("Ongeza angalau bidhaa moja.")
        lines=[]
        for pid,qty in zip(ids,quantities):
            p=db.execute("SELECT * FROM products WHERE id=?",(int(pid),)).fetchone()
            q=int(qty)
            if not p or q<=0: raise ValueError("Bidhaa au idadi si sahihi.")
            if kind=="sale" and p["stock"]<q: raise ValueError("Stoku haitoshi kwa "+p["name"])
            price=p["price_cents"] if kind=="sale" else p["cost_cents"]
            lines.append({"product":p,"quantity":q,"unit_price_cents":price,"unit_cost_cents":p["cost_cents"]})
        discount=to_cents(request.form.get("discount","0"))
        totals=calculate_totals(lines,discount,current_app.config["TAX_RATE"])
        paid=to_cents(request.form.get("paid","0"))
        if paid>totals["total"]: raise ValueError("Malipo hayawezi kuzidi jumla.")
        table="sales" if kind=="sale" else "purchases"
        contact="customer_id" if kind=="sale" else "supplier_id"
        contact_id=request.form.get("contact_id") or None
        cur=db.execute(f"INSERT INTO {table}({contact},subtotal_cents,discount_cents,tax_cents,total_cents,paid_cents,note,user_id) VALUES(?,?,?,?,?,?,?,?)",
            (contact_id,totals["subtotal"],discount,totals["tax"],totals["total"],paid,request.form.get("note",""),session["user_id"]))
        doc_id=cur.lastrowid
        for line in lines:
            p=line["product"]; q=line["quantity"]
            if kind=="sale":
                db.execute("INSERT INTO sale_items(sale_id,product_id,quantity,unit_price_cents,unit_cost_cents,line_total_cents) VALUES(?,?,?,?,?,?)",
                    (doc_id,p["id"],q,line["unit_price_cents"],p["cost_cents"],line["unit_price_cents"]*q))
                db.execute("UPDATE products SET stock=stock-? WHERE id=?",(q,p["id"]))
            else:
                db.execute("INSERT INTO purchase_items(purchase_id,product_id,quantity,unit_cost_cents,line_total_cents) VALUES(?,?,?,?,?)",
                    (doc_id,p["id"],q,line["unit_price_cents"],line["unit_price_cents"]*q))
                db.execute("UPDATE products SET stock=stock+?,cost_cents=? WHERE id=?",(q,line["unit_price_cents"],p["id"]))
        audit("Mauzo" if kind=="sale" else "Manunuzi",f"Rekodi #{doc_id}; jumla {totals['total']}")
        db.commit(); flash("Rekodi imehifadhiwa kikamilifu.","success")
    except (ValueError,TypeError,KeyError,sqlite3.Error) as e:
        db.rollback(); flash(str(e),"error")
    return redirect(url_for("main.documents",kind=kind))

@bp.route("/documents/<kind>",methods=["GET","POST"])
@login_required
def documents(kind):
    if kind not in ("sale","purchase"): abort(404)
    if request.method=="POST": return record_document(kind)
    db=get_db(); products=db.execute("SELECT * FROM products ORDER BY name").fetchall()
    contacts=db.execute("SELECT id,name FROM "+("customers" if kind=="sale" else "suppliers")+" ORDER BY name").fetchall()
    table="sales" if kind=="sale" else "purchases"
    rows=db.execute(f"SELECT * FROM {table} ORDER BY id DESC LIMIT 100").fetchall()
    return render_template("documents.html",kind=kind,products=products,contacts=contacts,rows=rows)

@bp.route("/expenses",methods=["GET","POST"])
@login_required
def expenses():
    db=get_db()
    if request.method=="POST":
        try:
            amount=to_cents(request.form.get("amount","0"))
            if amount<=0: raise ValueError("Matumizi lazima yawe zaidi ya sifuri.")
            desc=request.form.get("description","").strip()
            if not desc: raise ValueError("Eleza matumizi.")
            db.execute("INSERT INTO expenses(description,amount_cents,user_id) VALUES(?,?,?)",(desc,amount,session["user_id"]))
            audit("Matumizi",desc); db.commit(); flash("Matumizi yamehifadhiwa.","success")
        except (ValueError,sqlite3.Error) as e: db.rollback(); flash(str(e),"error")
        return redirect(url_for("main.expenses"))
    rows=db.execute("SELECT * FROM expenses ORDER BY id DESC LIMIT 200").fetchall()
    return render_template("expenses.html",rows=rows)



@bp.route("/sw.js")
def service_worker():
    return send_from_directory(current_app.static_folder, "sw.js", mimetype="application/javascript")

@bp.route("/products/delete/<int:item_id>", methods=["POST"])
@login_required
def delete_product(item_id):
    db = get_db()
    try:
        row = db.execute("SELECT id, sku, name FROM products WHERE id=?", (item_id,)).fetchone()
        if not row:
            flash("Bidhaa haikupatikana.", "error")
            return redirect(url_for("main.products"))
        db.execute("DELETE FROM products WHERE id=?", (item_id,))
        audit("Futa bidhaa", f"{row['sku']} - {row['name']}")
        db.commit()
        flash("Bidhaa imefutwa.", "success")
    except sqlite3.IntegrityError:
        db.rollback()
        flash("Haiwezi kufutwa kwa sababu bidhaa hii tayari ina rekodi za mauzo au manunuzi.", "error")
    return redirect(url_for("main.products"))

@bp.route("/contacts/<kind>/delete/<int:item_id>", methods=["POST"])
@login_required
def delete_contact(kind, item_id):
    if kind not in ("customers", "suppliers"):
        abort(404)
    db = get_db()
    try:
        row = db.execute(f"SELECT id, name FROM {kind} WHERE id=?", (item_id,)).fetchone()
        if not row:
            flash("Taarifa haikupatikana.", "error")
            return redirect(url_for("main.contacts", kind=kind))
        db.execute(f"DELETE FROM {kind} WHERE id=?", (item_id,))
        audit("Futa mawasiliano", f"{kind}: {row['name']}")
        db.commit()
        flash("Taarifa imefutwa.", "success")
    except sqlite3.IntegrityError:
        db.rollback()
        flash("Haiwezi kufutwa kwa sababu tayari imeunganishwa na rekodi za mauzo/manunuzi.", "error")
    return redirect(url_for("main.contacts", kind=kind))

@bp.route("/documents/<kind>/delete/<int:item_id>", methods=["POST"])
@login_required
def delete_document(kind, item_id):
    if kind not in ("sale", "purchase"):
        abort(404)
    db = get_db()
    table = "sales" if kind == "sale" else "purchases"
    try:
        row = db.execute(f"SELECT id, total_cents FROM {table} WHERE id=?", (item_id,)).fetchone()
        if not row:
            flash("Rekodi haikupatikana.", "error")
            return redirect(url_for("main.documents", kind=kind))
        if kind == "sale":
            items = db.execute("SELECT product_id, quantity FROM sale_items WHERE sale_id=?", (item_id,)).fetchall()
            for it in items:
                db.execute("UPDATE products SET stock=stock+? WHERE id=?", (it["quantity"], it["product_id"]))
        else:
            items = db.execute("SELECT product_id, quantity FROM purchase_items WHERE purchase_id=?", (item_id,)).fetchall()
            for it in items:
                db.execute("UPDATE products SET stock=MAX(0, stock-?) WHERE id=?", (it["quantity"], it["product_id"]))
        db.execute(f"DELETE FROM {table} WHERE id=?", (item_id,))
        audit("Futa mauzo" if kind == "sale" else "Futa manunuzi", f"Rekodi #{item_id}")
        db.commit()
        flash("Rekodi imefutwa na stoku imerekebishwa.", "success")
    except sqlite3.Error as e:
        db.rollback()
        flash(str(e), "error")
    return redirect(url_for("main.documents", kind=kind))

@bp.route("/expenses/delete/<int:item_id>", methods=["POST"])
@login_required
def delete_expense(item_id):
    db = get_db()
    row = db.execute("SELECT id, description FROM expenses WHERE id=?", (item_id,)).fetchone()
    if not row:
        flash("Matumizi hayakupatikana.", "error")
        return redirect(url_for("main.expenses"))
    db.execute("DELETE FROM expenses WHERE id=?", (item_id,))
    audit("Futa matumizi", row["description"])
    db.commit()
    flash("Matumizi yamefutwa.", "success")
    return redirect(url_for("main.expenses"))

@bp.route("/reports")
@login_required
def reports():
    db=get_db(); start=request.args.get("start",date.today().replace(day=1).isoformat()); end=request.args.get("end",date.today().isoformat())
    sales=db.execute("SELECT * FROM sales WHERE date(created_at) BETWEEN ? AND ? ORDER BY id DESC",(start,end)).fetchall()
    purchases=db.execute("SELECT * FROM purchases WHERE date(created_at) BETWEEN ? AND ? ORDER BY id DESC",(start,end)).fetchall()
    stock=db.execute("SELECT * FROM products ORDER BY name").fetchall()
    cogs=db.execute("SELECT COALESCE(SUM(unit_cost_cents*quantity),0) v FROM sale_items si JOIN sales s ON s.id=si.sale_id WHERE date(s.created_at) BETWEEN ? AND ?",(start,end)).fetchone()["v"]
    revenue=sum(x["total_cents"] for x in sales); expense=db.execute("SELECT COALESCE(SUM(amount_cents),0) v FROM expenses WHERE date(created_at) BETWEEN ? AND ?",(start,end)).fetchone()["v"]
    return render_template("reports.html",sales=sales,purchases=purchases,stock=stock,revenue=revenue,cogs=cogs,expense=expense,net=revenue-cogs-expense,start=start,end=end)

@bp.route("/export/<kind>.csv")
@login_required
def export_csv(kind):
    db=get_db(); tables={"products":("SELECT sku,name,category,cost_cents,price_cents,stock,min_stock FROM products","Bidhaa"),"sales":("SELECT id,subtotal_cents,discount_cents,tax_cents,total_cents,paid_cents,created_at FROM sales","Mauzo"),"purchases":("SELECT id,subtotal_cents,discount_cents,tax_cents,total_cents,paid_cents,created_at FROM purchases","Manunuzi"),"expenses":("SELECT id,description,amount_cents,created_at FROM expenses","Matumizi")}
    if kind not in tables: abort(404)
    sql,title=tables[kind]; rows=db.execute(sql).fetchall()
    output=io.StringIO(); writer=csv.writer(output); writer.writerow(rows[0].keys() if rows else [title])
    for row in rows: writer.writerow(tuple(row))
    mem=io.BytesIO(output.getvalue().encode("utf-8-sig")); mem.seek(0)
    return send_file(mem,mimetype="text/csv",as_attachment=True,download_name=kind+".csv")

@bp.route("/backup")
@login_required
@admin_required
def backup():
    db=get_db(); path=current_app.config["DATABASE"]
    target=path+".backup"
    dest=sqlite3.connect(target)
    db.backup(dest); dest.close()
    return send_file(target,as_attachment=True,download_name="nakala-biashara.sqlite3")

@bp.route("/restore",methods=["POST"])
@login_required
@admin_required
def restore():
    upload=request.files.get("backup")
    if not upload or not upload.filename.endswith((".sqlite3",".db")):
        flash("Chagua faili la nakala la SQLite.","error"); return redirect(url_for("main.settings"))
    path=current_app.config["DATABASE"]; temp=path+".restore"
    upload.save(temp)
    try:
        check=sqlite3.connect(temp); ok=check.execute("PRAGMA integrity_check").fetchone()[0]=="ok"
        has=check.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='users'").fetchone()
        check.close()
        if not ok or not has: raise ValueError("Faili la nakala si halali.")
        os.replace(temp,path); flash("Nakala imerejeshwa. Ingia tena ili kuendelea.","success"); session.clear()
        return redirect(url_for("main.login"))
    except Exception as e:
        if os.path.exists(temp): os.remove(temp)
        flash(str(e),"error"); return redirect(url_for("main.settings"))

@bp.route("/settings",methods=["GET","POST"])
@login_required
@admin_required
def settings():
    db=get_db()
    if request.method=="POST":
        username=request.form.get("username","").strip(); password=request.form.get("password","")
        if password and len(password)<10: flash("Nywila mpya iwe na angalau herufi 10.","error")
        elif username:
            db.execute("UPDATE users SET username=?,password_hash=? WHERE id=?",
                (username,generate_password_hash(password) if password else db.execute("SELECT password_hash FROM users WHERE id=?",(session["user_id"],)).fetchone()[0],session["user_id"]))
            db.commit(); session["username"]=username; flash("Mipangilio imehifadhiwa.","success")
        return redirect(url_for("main.settings"))
    logs=db.execute("SELECT a.*,u.username FROM audit_log a LEFT JOIN users u ON u.id=a.user_id ORDER BY a.id DESC LIMIT 100").fetchall()
    return render_template("settings.html",logs=logs)
