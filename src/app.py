from flask import Flask
import pymysql
import os
import time

app = Flask(__name__)

# Configuración de la base de datos desde variables de entorno
db_host = os.environ.get('DB_HOST', 'db-mysql')
db_user = os.environ.get('DB_USER', 'root')
db_password = os.environ.get('DB_PASSWORD', 'password')
db_name = os.environ.get('DB_NAME', 'mydb')

def wait_for_db(max_retries=30, retry_interval=5):
    """Espera a que la base de datos esté disponible"""
    for i in range(max_retries):
        try:
            connection = pymysql.connect(
                host=db_host,
                user=db_user,
                password=db_password,
                charset='utf8mb4',
                cursorclass=pymysql.cursors.DictCursor
            )
            print("✅ Conectado a MySQL exitosamente!")
            connection.close()
            return True
        except Exception as e:
            print(f"⏳ Intento {i+1}/{max_retries}: Esperando por MySQL... ({e})")
            time.sleep(retry_interval)
    
    print("❌ No se pudo conectar a MySQL después de todos los intentos")
    return False

def get_db_connection():
    """Establece conexión con la base de datos MySQL"""
    try:
        connection = pymysql.connect(
            host=db_host,
            user=db_user,
            password=db_password,
            database=db_name,
            charset='utf8mb4',
            cursorclass=pymysql.cursors.DictCursor
        )
        return connection
    except Exception as e:
        print(f"Error conectando a MySQL: {e}")
        return None

def init_database():
    """Inicializa la base de datos creando la base de datos y tabla si no existen"""
    # Primero, esperar a que MySQL esté disponible
    if not wait_for_db():
        return False
    
    # Crear la base de datos si no existe
    try:
        connection = pymysql.connect(
            host=db_host,
            user=db_user,
            password=db_password,
            charset='utf8mb4',
            cursorclass=pymysql.cursors.DictCursor
        )
        
        with connection.cursor() as cursor:
            cursor.execute(f"CREATE DATABASE IF NOT EXISTS {db_name}")
            print(f"✅ Base de datos '{db_name}' creada/verificada")
        
        connection.commit()
        connection.close()
    except Exception as e:
        print(f"Error creando base de datos: {e}")
        return False
    
    # Ahora crear la tabla en la base de datos específica
    connection = get_db_connection()
    if connection:
        try:
            with connection.cursor() as cursor:
                # Crear tabla si no existe
                cursor.execute("""
                    CREATE TABLE IF NOT EXISTS mensajes (
                        id INT AUTO_INCREMENT PRIMARY KEY,
                        mensaje TEXT NOT NULL,
                        fecha_creacion TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                    )
                """)
                print("✅ Tabla 'mensajes' creada/verificada")
                
                # Verificar si ya hay mensajes
                cursor.execute("SELECT COUNT(*) as count FROM mensajes")
                result = cursor.fetchone()
                
                # Insertar un mensaje de ejemplo solo si la tabla está vacía
                if result['count'] == 0:
                    cursor.execute("INSERT INTO mensajes (mensaje) VALUES ('¡Hola Mundo desde Docker y MySQL!')")
                    print("✅ Mensaje inicial insertado")
                
            connection.commit()
            print("✅ Base de datos inicializada correctamente")
            return True
        except Exception as e:
            print(f"❌ Error inicializando la base de datos: {e}")
            return False
        finally:
            connection.close()
    return False

@app.route('/')
def hola_mundo():
    """Ruta principal que muestra el mensaje desde la base de datos"""
    connection = get_db_connection()
    if connection:
        try:
            with connection.cursor() as cursor:
                cursor.execute("SELECT mensaje FROM mensajes ORDER BY id DESC LIMIT 1")
                resultado = cursor.fetchone()
                if resultado:
                    mensaje = resultado['mensaje']
                    return f'''
                    <html>
                        <head>
                            <title>Hola Mundo App</title>
                            <style>
                                body {{ font-family: Arial, sans-serif; text-align: center; margin-top: 50px; }}
                                .success {{ color: green; font-size: 24px; }}
                                .info {{ color: blue; margin-top: 20px; }}
                            </style>
                        </head>
                        <body>
                            <div class="success">{mensaje}</div>
                            <div class="info">Esta aplicación funciona con Python, Flask, MySQL y Docker!</div>
                        </body>
                    </html>
                    '''
                else:
                    return '<h1>No hay mensajes en la base de datos</h1>'
        except Exception as e:
            return f'''
            <html>
                <body>
                    <h1 style="color: red;">Error obteniendo el mensaje: {str(e)}</h1>
                    <p>Es posible que la base de datos aún se esté inicializando. Recarga la página en unos segundos.</p>
                </body>
            </html>
            '''
        finally:
            connection.close()
    else:
        return '<h1 style="color: red;">Error conectando a la base de datos</h1>'

@app.route('/health')
def health_check():
    """Endpoint para verificar el estado de la aplicación y base de datos"""
    connection = get_db_connection()
    if connection:
        try:
            with connection.cursor() as cursor:
                cursor.execute("SELECT 1 as status")
                result = cursor.fetchone()
            connection.close()
            return {
                'status': 'healthy',
                'database': 'connected',
                'message': 'Aplicación y base de datos funcionando correctamente'
            }
        except Exception as e:
            return {
                'status': 'unhealthy',
                'database': 'error',
                'message': str(e)
            }, 500
    else:
        return {
            'status': 'unhealthy',
            'database': 'disconnected',
            'message': 'No se pudo conectar a la base de datos'
        }, 500

if __name__ == '__main__':
    print("🚀 Iniciando aplicación Hola Mundo...")
    
    # Inicializar la base de datos al iniciar la aplicación
    if init_database():
        print("✅ Base de datos inicializada correctamente")
    else:
        print("❌ Error inicializando la base de datos")
    
    # Ejecutar la aplicación Flask
    print("🌐 Iniciando servidor web en http://0.0.0.0:5000")
    app.run(host='0.0.0.0', port=5000, debug=True)