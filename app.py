# -*- coding: utf-8 -*-
"""
Vishwakarma Engineering Work - Full Website + Manufacturing Tracker
"""
import os, sqlite3
from functools import wraps
from flask import (Flask, render_template, request, redirect,
                   url_for, session, flash, jsonify, g)
from werkzeug.security import generate_password_hash, check_password_hash

app = Flask(__name__)
app.secret_key = os.environ.get('SECRET_KEY', 'vew-secret-xK9mPqR-2025')

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATABASE = os.path.join(BASE_DIR, 'vishwakarma.db')

def get_db():
    db = getattr(g, '_db', None)
    if db is None:
        db = g._db = sqlite3.connect(DATABASE)
        db.row_factory = sqlite3.Row
        db.execute('PRAGMA foreign_keys = ON')
    return db

@app.teardown_appcontext
def close_db(exc):
    db = getattr(g, '_db', None)
    if db is not None:
        db.close()

def init_db():
    db = sqlite3.connect(DATABASE)
    db.row_factory = sqlite3.Row
    db.execute('''CREATE TABLE IF NOT EXISTS users (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL, email TEXT NOT NULL UNIQUE,
        password TEXT NOT NULL, role TEXT NOT NULL DEFAULT 'user',
        created_at TEXT NOT NULL DEFAULT (datetime('now','localtime')))''')
    db.execute('''CREATE TABLE IF NOT EXISTS batches (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        batch_code TEXT NOT NULL UNIQUE, product_name TEXT NOT NULL,
        material_type TEXT NOT NULL, quantity_kg REAL NOT NULL,
        stage TEXT NOT NULL DEFAULT 'Mining',
        status TEXT NOT NULL DEFAULT 'In Progress',
        operator TEXT NOT NULL, notes TEXT DEFAULT '',
        created_by INTEGER REFERENCES users(id),
        created_at TEXT NOT NULL DEFAULT (datetime('now','localtime')),
        updated_at TEXT NOT NULL DEFAULT (datetime('now','localtime')))''')
    db.execute('''CREATE TABLE IF NOT EXISTS inquiries (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL, phone TEXT NOT NULL, email TEXT DEFAULT '',
        subject TEXT NOT NULL, message TEXT NOT NULL,
        status TEXT NOT NULL DEFAULT 'new',
        created_at TEXT NOT NULL DEFAULT (datetime('now','localtime')))''')
    if not db.execute("SELECT id FROM users WHERE role='admin'").fetchone():
        db.execute("INSERT INTO users (name,email,password,role) VALUES (?,?,?,?)",
            ('Admin','admin@vishwakarma.com',generate_password_hash('Vew@2025!'),'admin'))
    if not db.execute("SELECT id FROM batches LIMIT 1").fetchone():
        for b in [
            ('VEW-001','Elevator Guide Rail','Steel',500.0,'Heat Treatment','Completed','Shailesh'),
            ('VEW-002','Lift Door Panel','Aluminum',200.0,'Surface Finishing','In Progress','Dharmendra'),
            ('VEW-003','Safety Gear Housing','Cast Iron',350.0,'Machining','In Progress','Shailesh'),
            ('VEW-004','Buffer Spring','Spring Steel',120.0,'Testing','Completed','Dharmendra'),
            ('VEW-005','Counterweight Frame','Mild Steel',800.0,'Forming','In Progress','Shailesh'),
            ('VEW-006','Traction Sheave','Steel',300.0,'Refining','Completed','Dharmendra'),
        ]:
            db.execute("INSERT INTO batches (batch_code,product_name,material_type,quantity_kg,stage,status,operator) VALUES (?,?,?,?,?,?,?)", b)
    db.commit()
    db.close()

def login_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if 'user_id' not in session:
            return redirect(url_for('admin_login'))
        return f(*args, **kwargs)
    return decorated

def admin_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if session.get('role') != 'admin':
            return redirect(url_for('home'))
        return f(*args, **kwargs)
    return decorated

# PUBLIC ROUTES
@app.route('/')
def home():
    return render_template('home.html')

@app.route('/services')
def services():
    return render_template('services.html')

@app.route('/about')
def about():
    return render_template('about.html')

@app.route('/contact', methods=['GET','POST'])
def contact():
    if request.method == 'POST':
        name=request.form.get('name','').strip()
        phone=request.form.get('phone','').strip()
        email=request.form.get('email','').strip()
        subject=request.form.get('subject','').strip()
        message=request.form.get('message','').strip()
        if name and phone and subject and message:
            db=get_db()
            db.execute("INSERT INTO inquiries (name,phone,email,subject,message) VALUES (?,?,?,?,?)",(name,phone,email,subject,message))
            db.commit()
            flash('Message sent! We will contact you soon.','success')
            return redirect(url_for('contact'))
        flash('Please fill all required fields.','danger')
    return render_template('contact.html')

# HIDDEN ADMIN LOGIN
@app.route('/manage', methods=['GET','POST'])
def admin_login():
    if 'user_id' in session:
        return redirect(url_for('dashboard'))
    if request.method == 'POST':
        email=request.form.get('email','').strip().lower()
        password=request.form.get('password','')
        db=get_db()
        user=db.execute("SELECT * FROM users WHERE email=?",(email,)).fetchone()
        if user and check_password_hash(user['password'],password):
            session['user_id']=user['id']
            session['name']=user['name']
            session['email']=user['email']
            session['role']=user['role']
            return redirect(url_for('dashboard'))
        flash('Invalid credentials.','danger')
    return render_template('admin_login.html')

@app.route('/register',methods=['GET','POST'])
def register():
    if request.method=='POST':
        name=request.form.get('name','').strip()
        email=request.form.get('email','').strip().lower()
        password=request.form.get('password','')
        confirm=request.form.get('confirm_password','')
        if not all([name,email,password]):
            flash('All fields required.','danger')
        elif password!=confirm:
            flash('Passwords do not match.','danger')
        elif len(password)<6:
            flash('Password min 6 characters.','danger')
        else:
            db=get_db()
            if db.execute("SELECT id FROM users WHERE email=?",(email,)).fetchone():
                flash('Email already registered.','danger')
            else:
                db.execute("INSERT INTO users (name,email,password) VALUES (?,?,?)",(name,email,generate_password_hash(password)))
                db.commit()
                flash('Account created! Please login.','success')
                return redirect(url_for('admin_login'))
    return render_template('register.html')

@app.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('home'))

# PROTECTED ROUTES
@app.route('/dashboard')
@login_required
def dashboard():
    db=get_db()
    uid=session['user_id']
    is_admin=session.get('role')=='admin'
    batches=db.execute("SELECT * FROM batches ORDER BY created_at DESC").fetchall() if is_admin else db.execute("SELECT * FROM batches WHERE created_by=? ORDER BY created_at DESC",(uid,)).fetchall()
    total=len(batches)
    completed=sum(1 for b in batches if b['status']=='Completed')
    in_progress=sum(1 for b in batches if b['status']=='In Progress')
    total_kg=sum(b['quantity_kg'] for b in batches)
    stages=db.execute("SELECT stage,COUNT(*) as cnt FROM batches GROUP BY stage").fetchall()
    materials=db.execute("SELECT material_type,COUNT(*) as cnt FROM batches GROUP BY material_type").fetchall()
    return render_template('dashboard.html',batches=batches,total=total,completed=completed,in_progress=in_progress,total_kg=total_kg,
        stage_labels=[s['stage'] for s in stages],stage_counts=[s['cnt'] for s in stages],
        mat_labels=[m['material_type'] for m in materials],mat_counts=[m['cnt'] for m in materials])

@app.route('/batch/add',methods=['GET','POST'])
@login_required
def add_batch():
    stages=['Mining','Crushing & Grinding','Concentration','Extraction','Refining','Alloying','Forming','Machining','Heat Treatment','Surface Finishing','Testing']
    materials=['Steel','Aluminum','Cast Iron','Mild Steel','Spring Steel','Copper','Brass','Bronze','Stainless Steel','Alloy Steel']
    if request.method=='POST':
        product=request.form.get('product_name','').strip()
        material=request.form.get('material_type','').strip()
        qty=float(request.form.get('quantity_kg',0) or 0)
        stage=request.form.get('stage','Mining')
        operator=request.form.get('operator','').strip()
        notes=request.form.get('notes','').strip()
        if not all([product,material,operator]):
            flash('Please fill all required fields.','danger')
        else:
            db=get_db()
            cnt=db.execute("SELECT COUNT(*) FROM batches").fetchone()[0]
            code=f"VEW-{cnt+1:03d}"
            db.execute("INSERT INTO batches (batch_code,product_name,material_type,quantity_kg,stage,operator,notes,created_by) VALUES (?,?,?,?,?,?,?,?)",(code,product,material,qty,stage,operator,notes,session['user_id']))
            db.commit()
            flash(f'Batch {code} added!','success')
            return redirect(url_for('dashboard'))
    return render_template('add_batch.html',stages=stages,materials=materials)

@app.route('/batch/edit/<int:bid>',methods=['GET','POST'])
@login_required
def edit_batch(bid):
    db=get_db()
    batch=db.execute("SELECT * FROM batches WHERE id=?",(bid,)).fetchone()
    if not batch:
        return redirect(url_for('dashboard'))
    stages=['Mining','Crushing & Grinding','Concentration','Extraction','Refining','Alloying','Forming','Machining','Heat Treatment','Surface Finishing','Testing']
    materials=['Steel','Aluminum','Cast Iron','Mild Steel','Spring Steel','Copper','Brass','Bronze','Stainless Steel','Alloy Steel']
    if request.method=='POST':
        db.execute("UPDATE batches SET product_name=?,material_type=?,quantity_kg=?,stage=?,status=?,operator=?,notes=?,updated_at=datetime('now','localtime') WHERE id=?",
            (request.form.get('product_name',''),request.form.get('material_type',''),
             float(request.form.get('quantity_kg',0) or 0),request.form.get('stage',''),
             request.form.get('status','In Progress'),request.form.get('operator',''),
             request.form.get('notes',''),bid))
        db.commit()
        flash('Batch updated!','success')
        return redirect(url_for('dashboard'))
    return render_template('edit_batch.html',batch=batch,stages=stages,materials=materials)

@app.route('/batch/delete/<int:bid>',methods=['POST'])
@login_required
def delete_batch(bid):
    db=get_db()
    batch=db.execute("SELECT * FROM batches WHERE id=?",(bid,)).fetchone()
    if batch and (batch['created_by']==session['user_id'] or session.get('role')=='admin'):
        db.execute("DELETE FROM batches WHERE id=?",(bid,))
        db.commit()
        flash('Batch deleted.','success')
    return redirect(url_for('dashboard'))

@app.route('/admin')
@login_required
@admin_required
def admin_panel():
    db=get_db()
    users=db.execute("SELECT * FROM users ORDER BY created_at DESC").fetchall()
    batches=db.execute("SELECT b.*,u.name as creator_name FROM batches b LEFT JOIN users u ON b.created_by=u.id ORDER BY b.created_at DESC").fetchall()
    inquiries=db.execute("SELECT * FROM inquiries ORDER BY created_at DESC").fetchall()
    total_batches=db.execute("SELECT COUNT(*) FROM batches").fetchone()[0]
    total_users=db.execute("SELECT COUNT(*) FROM users WHERE role='user'").fetchone()[0]
    completed=db.execute("SELECT COUNT(*) FROM batches WHERE status='Completed'").fetchone()[0]
    total_kg=db.execute("SELECT COALESCE(SUM(quantity_kg),0) FROM batches").fetchone()[0]
    new_inquiries=db.execute("SELECT COUNT(*) FROM inquiries WHERE status='new'").fetchone()[0]
    stages=db.execute("SELECT stage,COUNT(*) as cnt FROM batches GROUP BY stage").fetchall()
    materials=db.execute("SELECT material_type,COUNT(*) as cnt FROM batches GROUP BY material_type").fetchall()
    return render_template('admin.html',users=users,batches=batches,inquiries=inquiries,
        total_batches=total_batches,total_users=total_users,completed=completed,
        total_kg=round(total_kg,1),new_inquiries=new_inquiries,
        stage_labels=[s['stage'] for s in stages],stage_counts=[s['cnt'] for s in stages],
        mat_labels=[m['material_type'] for m in materials],mat_counts=[m['cnt'] for m in materials])

@app.route('/admin/inquiry/<int:iid>/read',methods=['POST'])
@login_required
@admin_required
def mark_inquiry_read(iid):
    db=get_db()
    db.execute("UPDATE inquiries SET status='read' WHERE id=?",(iid,))
    db.commit()
    return redirect(url_for('admin_panel'))

@app.route('/admin/user/delete/<int:uid>',methods=['POST'])
@login_required
@admin_required
def delete_user(uid):
    if uid!=session['user_id']:
        db=get_db()
        db.execute("DELETE FROM users WHERE id=?",(uid,))
        db.commit()
    return redirect(url_for('admin_panel'))

with app.app_context():
    init_db()

if __name__=='__main__':
    app.run(debug=False)
