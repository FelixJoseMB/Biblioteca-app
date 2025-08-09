from flask import Flask, request, redirect, url_for, render_template, session, flash
from werkzeug.security import generate_password_hash, check_password_hash
from models import db
from models.libro import Usuario, Libro

app = Flask(__name__)
app.secret_key = 'tu_clave_secreta_aqui'  # Cambiar en producción
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///biblioteca.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
db.init_app(app)

# Rutas de autenticación
@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        try:
            usuario = Usuario.query.filter_by(email=request.form['email']).first()
            if usuario and check_password_hash(usuario.password, request.form['password']):
                session['email'] = usuario.email
                session['role'] = usuario.rol
                session['user_id'] = usuario.id
                flash('Inicio de sesión exitoso', 'success')
                return redirect(url_for('libros'))
            else:
                flash('Email o contraseña incorrectos', 'danger')
        except Exception as e:
            flash(f'Error al iniciar sesión: {str(e)}', 'danger')
    return render_template('login.html')

@app.route('/logout')
def logout():
    session.clear()
    flash('Sesión cerrada correctamente', 'info')
    return redirect(url_for('login'))

# Gestión de libros
@app.route('/libros', methods=['GET', 'POST'])
def libros():
    if 'user_id' not in session:
        flash('Debe iniciar sesión primero', 'warning')
        return redirect(url_for('login'))
    
    if request.method == 'POST':
        try:
            if not all(key in request.form for key in ['titulo', 'autor', 'isbn']):
                flash('Todos los campos son obligatorios', 'danger')
                return redirect(url_for('libros'))
            nuevo_libro = Libro(
                titulo=request.form['titulo'],
                autor=request.form['autor'],
                isbn=request.form['isbn'],
                usuario_id=session['user_id']
            )
            db.session.add(nuevo_libro)
            db.session.commit()
            flash('Libro agregado exitosamente', 'success')
        except Exception as e:
            db.session.rollback()
            flash(f'Error al guardar el libro: {str(e)}', 'danger')
        return redirect(url_for('libros'))
    
    libros = Libro.query.filter_by(usuario_id=session['user_id']).all()
    return render_template('libros.html', libros=libros)

@app.route('/libros/editar/<int:id>', methods=['GET', 'POST'])
def editar_libro(id):
    if 'user_id' not in session:
        flash('Debe iniciar sesión primero', 'warning')
        return redirect(url_for('login'))

    libro = Libro.query.filter_by(id=id, usuario_id=session['user_id']).first_or_404()

    if request.method == 'POST':
        try:
            libro.titulo = request.form['titulo']
            libro.autor = request.form['autor']
            libro.isbn = request.form['isbn']
            db.session.commit()
            flash('Libro actualizado correctamente', 'success')
            return redirect(url_for('libros'))
        except Exception as e:
            db.session.rollback()
            flash(f'Error al actualizar el libro: {str(e)}', 'danger')

    return render_template('editar_libro.html', libro=libro)

@app.route('/libros/eliminar/<int:id>', methods=['POST'])
def eliminar_libro(id):
    if 'user_id' not in session:
        flash('Debe iniciar sesión primero', 'warning')
        return redirect(url_for('login'))

    libro = Libro.query.filter_by(id=id, usuario_id=session['user_id']).first_or_404()

    try:
        db.session.delete(libro)
        db.session.commit()
        flash('Libro eliminado correctamente', 'success')
    except Exception as e:
        db.session.rollback()
        flash(f'Error al eliminar el libro: {str(e)}', 'danger')

    return redirect(url_for('libros'))

# Ruta principal
@app.route('/')
def home():
    return redirect(url_for('login'))

# Inicialización DB
def init_db():
    with app.app_context():
        db.create_all()
        if not Usuario.query.filter_by(email='admin@biblioteca.com').first():
            admin = Usuario(
                email='admin@biblioteca.com',
                password=generate_password_hash('Admin123'),
                rol='admin'
            )
            db.session.add(admin)
            db.session.commit()

if __name__ == '__main__':
    init_db()
    app.run(debug=True)
