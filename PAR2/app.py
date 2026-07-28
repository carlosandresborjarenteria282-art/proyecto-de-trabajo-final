from flask import Flask, render_template, request, redirect, url_for, session, flash, send_from_directory
from flask_bcrypt import Bcrypt
from functools import wraps
from jinja2 import FileSystemLoader, ChoiceLoader
import pymysql
import pymysql.cursors
import os

DB_CONFIG = {
    'host': '127.0.0.1',
    'port': 3306,
    'user': 'comunidad',
    'password': 'comunidad123',
    'database': 'comunidad_informa'
}

def get_db():
    return pymysql.connect(**DB_CONFIG, cursorclass=pymysql.cursors.DictCursor)

def init_db():
    db = pymysql.connect(host='127.0.0.1', port=3306, user='comunidad', password='comunidad123', database='comunidad_informa')
    cur = db.cursor()
    cur.execute("""
        CREATE TABLE IF NOT EXISTS categories (
            id INT AUTO_INCREMENT PRIMARY KEY,
            name VARCHAR(100) NOT NULL UNIQUE
        ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4
    """)
    cur.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INT AUTO_INCREMENT PRIMARY KEY,
            name VARCHAR(150) NOT NULL,
            email VARCHAR(200) NOT NULL UNIQUE,
            password VARCHAR(255) NOT NULL,
            role ENUM('admin','user') NOT NULL DEFAULT 'user',
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP
        ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4
    """)
    cur.execute("""
        CREATE TABLE IF NOT EXISTS news (
            id INT AUTO_INCREMENT PRIMARY KEY,
            title VARCHAR(255) NOT NULL,
            content TEXT NOT NULL,
            image VARCHAR(500) DEFAULT NULL,
            category_id INT DEFAULT NULL,
            user_id INT NOT NULL,
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
            updated_at DATETIME DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
            FOREIGN KEY (category_id) REFERENCES categories(id),
            FOREIGN KEY (user_id) REFERENCES users(id)
        ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4
    """)
    for cat in ['Salud', 'Educación', 'Cultura', 'Deportes', 'Institucional', 'Comunidad']:
        cur.execute("INSERT IGNORE INTO categories (name) VALUES (%s)", [cat])
    db.commit()
    cur.close()
    db.close()

def seed_data():
    db = pymysql.connect(host='127.0.0.1', port=3306, user='comunidad', password='comunidad123', database='comunidad_informa')
    cur = db.cursor()
    cur.execute("SELECT id FROM users WHERE email = %s", ['admin@comunidad.com'])
    if not cur.fetchone():
        hashed = bcrypt.generate_password_hash('admin123').decode('utf-8')
        cur.execute("INSERT INTO users (name, email, password, role) VALUES (%s, %s, %s, 'admin')",
                    ['Administrador', 'admin@comunidad.com', hashed])
    cur.execute("SELECT COUNT(*) FROM news")
    count = cur.fetchone()[0]
    if count == 0:
        cur.execute("SELECT id FROM users WHERE role = 'admin' LIMIT 1")
        admin_id = cur.fetchone()[0]
        sample = [
            ('Jornada de salud gratuita en Quibdó', 'La Secretaría de Salud del Chocó invita a todos los ciudadanos a la jornada de salud gratuita que se realizará el próximo sábado en la plaza principal de Quibdó. Se ofrecerán servicios de medicina general, odontología y vacunación para toda la familia.', 1),
            ('Nuevos programas educativos para comunidades rurales', 'El Ministerio de Educación anuncia la apertura de nuevos programas educativos dirigidos a comunidades rurales del Chocó. Los programas incluyen alfabetización digital y educación básica.', 2),
            ('Festival cultural del Pacífico 2024', 'Del 15 al 20 de julio se llevará a cabo el Festival Cultural del Pacífico en el municipio de Nuquí. Habrá muestras de danza, música tradicional y gastronomía típica.', 3),
            ('Convocatoria de becas para jóvenes deportistas', 'El Instituto Departamental del Deporte del Chocó abre convocatoria para becas deportivas dirigidas a jóvenes talentos de la región.', 4),
            ('Campaña de vacunación canina y felina', 'La Alcaldía de Quibdó informa que se realizará la campaña de vacunación gratuita para perros y gatos en todos los barrios.', 6)
        ]
        for title, content, cat_id in sample:
            cur.execute("INSERT INTO news (title, content, category_id, user_id) VALUES (%s, %s, %s, %s)",
                        [title, content, cat_id, admin_id])
        db.commit()
    cur.close()
    db.close()

app = Flask(__name__)
app.secret_key = 'choco-comunidad-secret-key-2024'

BASE = os.path.dirname(os.path.abspath(__file__))
app.jinja_loader = ChoiceLoader([
    FileSystemLoader(os.path.join(BASE, 'shared')),
    FileSystemLoader(os.path.join(BASE, 'login')),
    FileSystemLoader(os.path.join(BASE, 'web')),
    FileSystemLoader(os.path.join(BASE, 'web', 'news')),
])

bcrypt = Bcrypt(app)

@app.route('/login/<path:filename>')
def login_static(filename):
    return send_from_directory(os.path.join(BASE, 'login'), filename)

@app.route('/web/<path:filename>')
def web_static(filename):
    return send_from_directory(os.path.join(BASE, 'web'), filename)

def login_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if 'user_id' not in session:
            flash('Debes iniciar sesión primero', 'warning')
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    return decorated

def admin_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if 'user_id' not in session:
            return redirect(url_for('login'))
        if session.get('role') != 'admin':
            flash('Acceso denegado', 'danger')
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    return decorated

@app.route('/')
@login_required
def index():
    db = get_db()
    cur = db.cursor(pymysql.cursors.DictCursor)
    cur.execute("""
        SELECT n.*, c.name AS category_name, u.name AS author_name
        FROM news n
        JOIN categories c ON n.category_id = c.id
        JOIN users u ON n.user_id = u.id
        ORDER BY n.created_at DESC
    """)
    news = cur.fetchall()
    cur.execute("SELECT * FROM categories")
    categories = cur.fetchall()
    cur.close()
    return render_template('index.html', news=news, categories=categories)

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        email = request.form['email']
        password = request.form['password']
        db = get_db()
        cur = db.cursor(pymysql.cursors.DictCursor)
        cur.execute("SELECT * FROM users WHERE email = %s", [email])
        user = cur.fetchone()
        cur.close()
        if user and bcrypt.check_password_hash(user['password'], password):
            session['user_id'] = user['id']
            session['user_name'] = user['name']
            session['role'] = user['role']
            flash(f'Bienvenido, {user["name"]}', 'success')
            if user['role'] == 'admin':
                return redirect(url_for('admin_dashboard'))
            return redirect(url_for('dashboard'))
        flash('Correo o contraseña incorrectos', 'danger')
    return render_template('login.html')

@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        name = request.form['name']
        email = request.form['email']
        password = request.form['password']
        confirm = request.form['confirm']
        if password != confirm:
            flash('Las contraseñas no coinciden', 'danger')
            return render_template('register.html')
        hashed = bcrypt.generate_password_hash(password).decode('utf-8')
        db = get_db()
        cur = db.cursor()
        try:
            cur.execute("INSERT INTO users (name, email, password, role) VALUES (%s, %s, %s, 'user')",
                        [name, email, hashed])
            db.commit()
            flash('Registro exitoso. Ahora puedes iniciar sesión.', 'success')
            return redirect(url_for('login'))
        except pymysql.err.IntegrityError:
            flash('El correo ya está registrado', 'danger')
        finally:
            cur.close()
    return render_template('register.html')

@app.route('/logout')
def logout():
    session.clear()
    flash('Sesión cerrada', 'info')
    return redirect(url_for('login'))

@app.route('/dashboard')
@login_required
def dashboard():
    return render_template('dashboard.html')

@app.route('/news')
@login_required
def news_list():
    db = get_db()
    cur = db.cursor(pymysql.cursors.DictCursor)
    search = request.args.get('search', '')
    category = request.args.get('category', '')
    query = """
        SELECT n.*, c.name AS category_name, u.name AS author_name
        FROM news n
        JOIN categories c ON n.category_id = c.id
        JOIN users u ON n.user_id = u.id
        WHERE 1=1
    """
    params = []
    if search:
        query += " AND (n.title LIKE %s OR n.content LIKE %s)"
        params.extend([f'%{search}%', f'%{search}%'])
    if category:
        query += " AND n.category_id = %s"
        params.append(category)
    query += " ORDER BY n.created_at DESC"
    cur.execute(query, params)
    news = cur.fetchall()
    cur.execute("SELECT * FROM categories")
    categories = cur.fetchall()
    cur.close()
    return render_template('list.html', news=news, categories=categories, search=search, category=category)

@app.route('/news/<int:id>')
@login_required
def news_detail(id):
    db = get_db()
    cur = db.cursor(pymysql.cursors.DictCursor)
    cur.execute("""
        SELECT n.*, c.name AS category_name, u.name AS author_name
        FROM news n
        JOIN categories c ON n.category_id = c.id
        JOIN users u ON n.user_id = u.id
        WHERE n.id = %s
    """, [id])
    item = cur.fetchone()
    cur.close()
    if not item:
        return redirect(url_for('news_list'))
    return render_template('detail.html', item=item)

@app.route('/admin')
@admin_required
def admin_dashboard():
    db = get_db()
    cur = db.cursor(pymysql.cursors.DictCursor)
    cur.execute("SELECT COUNT(*) AS count FROM news")
    news_count = cur.fetchone()['count']
    cur.execute("SELECT COUNT(*) AS count FROM users")
    users_count = cur.fetchone()['count']
    cur.execute("SELECT COUNT(*) AS count FROM categories")
    cats_count = cur.fetchone()['count']
    cur.execute("""
        SELECT n.*, c.name AS category_name
        FROM news n JOIN categories c ON n.category_id = c.id
        ORDER BY n.created_at DESC LIMIT 5
    """)
    recent = cur.fetchall()
    cur.close()
    return render_template('admin/dashboard.html', stats={'news': news_count, 'users': users_count, 'categories': cats_count}, recent_news=recent)

@app.route('/admin/news')
@admin_required
def admin_news():
    db = get_db()
    cur = db.cursor(pymysql.cursors.DictCursor)
    cur.execute("""
        SELECT n.*, c.name AS category_name, u.name AS author_name
        FROM news n
        JOIN categories c ON n.category_id = c.id
        JOIN users u ON n.user_id = u.id
        ORDER BY n.created_at DESC
    """)
    news = cur.fetchall()
    cur.close()
    return render_template('admin/news.html', news=news)

@app.route('/admin/news/new', methods=['GET', 'POST'])
@admin_required
def admin_news_new():
    db = get_db()
    cur = db.cursor(pymysql.cursors.DictCursor)
    cur.execute("SELECT * FROM categories")
    categories = cur.fetchall()
    cur.close()
    if request.method == 'POST':
        title = request.form['title']
        content = request.form['content']
        category_id = request.form.get('category_id') or None
        if not title or not content:
            flash('Completa todos los campos', 'danger')
            return render_template('admin/news_form.html', item=None, categories=categories)
        db = get_db()
        cur = db.cursor()
        cur.execute("INSERT INTO news (title, content, category_id, user_id) VALUES (%s, %s, %s, %s)",
                    [title, content, category_id, session['user_id']])
        db.commit()
        cur.close()
        flash('Noticia publicada', 'success')
        return redirect(url_for('admin_news'))
    return render_template('admin/news_form.html', item=None, categories=categories)

@app.route('/admin/news/edit/<int:id>', methods=['GET', 'POST'])
@admin_required
def admin_news_edit(id):
    db = get_db()
    cur = db.cursor(pymysql.cursors.DictCursor)
    cur.execute("SELECT * FROM news WHERE id = %s", [id])
    item = cur.fetchone()
    cur.execute("SELECT * FROM categories")
    categories = cur.fetchall()
    cur.close()
    if not item:
        return redirect(url_for('admin_news'))
    if request.method == 'POST':
        title = request.form['title']
        content = request.form['content']
        category_id = request.form.get('category_id') or None
        if not title or not content:
            flash('Completa todos los campos', 'danger')
            return render_template('admin/news_form.html', item=item, categories=categories)
        db = get_db()
        cur = db.cursor()
        cur.execute("UPDATE news SET title=%s, content=%s, category_id=%s WHERE id=%s",
                    [title, content, category_id, id])
        db.commit()
        cur.close()
        flash('Noticia actualizada', 'success')
        return redirect(url_for('admin_news'))
    return render_template('admin/news_form.html', item=item, categories=categories)

@app.route('/admin/news/delete/<int:id>')
@admin_required
def admin_news_delete(id):
    db = get_db()
    cur = db.cursor()
    cur.execute("DELETE FROM news WHERE id = %s", [id])
    db.commit()
    cur.close()
    flash('Noticia eliminada', 'success')
    return redirect(url_for('admin_news'))

@app.route('/admin/users')
@admin_required
def admin_users():
    db = get_db()
    cur = db.cursor(pymysql.cursors.DictCursor)
    cur.execute("SELECT id, name, email, role, created_at FROM users ORDER BY created_at DESC")
    users = cur.fetchall()
    cur.close()
    return render_template('admin/users.html', users=users)

@app.route('/admin/users/delete/<int:id>')
@admin_required
def admin_users_delete(id):
    db = get_db()
    cur = db.cursor(pymysql.cursors.DictCursor)
    cur.execute("SELECT * FROM users WHERE id = %s", [id])
    user = cur.fetchone()
    if user and user['role'] != 'admin':
        cur.execute("DELETE FROM users WHERE id = %s", [id])
        db.commit()
    cur.close()
    flash('Usuario eliminado', 'success')
    return redirect(url_for('admin_users'))

if __name__ == '__main__':
    init_db()
    seed_data()
    app.run(debug=True, port=3000)
