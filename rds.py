import os
import boto3
from botocore.exceptions import ClientError
import mysql.connector
from mysql.connector import errorcode
from dotenv import load_dotenv

load_dotenv()

# =========================
# 1. Cliente RDS
# =========================
rds = boto3.client(
    "rds",
    aws_access_key_id=os.getenv("ACCESS_KEY"),
    aws_secret_access_key=os.getenv("SECRET_KEY"),
    aws_session_token=os.getenv("SESSION_TOKEN"),
    region_name=os.getenv("REGION")
)

DB_INSTANCE_ID = os.getenv('DB_INSTANCE_ID')
DB_NAME = os.getenv('DB_NAME')
DB_USER = os.getenv('DB_USER')
DB_PASS = os.getenv('DB_PASS')
DB_ENGINE = os.getenv('DB_ENGINE')

# =========================
# 2. Crear instancia RDS (si no existe)
# =========================
try:
    print("Creando instancia RDS...")
    response = rds.create_db_instance(
        DBInstanceIdentifier=DB_INSTANCE_ID,
        AllocatedStorage=20,
        DBName=DB_NAME,
        Engine=DB_ENGINE,
        MasterUsername=DB_USER,
        MasterUserPassword=DB_PASS,
        DBInstanceClass="db.t3.micro",
        PubliclyAccessible=True,
        BackupRetentionPeriod=1
    )

except ClientError as e:
    code = e.response["Error"]["Code"]
    if code == "DBInstanceAlreadyExists":
        print("La instancia RDS ya existe.")
    else:
        print("Error creando la instancia RDS:", e)
        raise

waiter = rds.get_waiter("db_instance_available")
waiter.wait(DBInstanceIdentifier=DB_INSTANCE_ID)
print("Instancia RDS disponible.")

response = rds.describe_db_instances(DBInstanceIdentifier=DB_INSTANCE_ID)
endpoint = response["DBInstances"][0]["Endpoint"]["Address"]
print(f"Endpoint RDS: {endpoint}")

config = {
    "user": DB_USER,
    "password": DB_PASS,
    "host": endpoint,
    "database": DB_NAME,
    "port": 3306
}

TABLAS = {}

TABLAS["Usuario"] = """
CREATE TABLE IF NOT EXISTS Usuario (
    id INT AUTO_INCREMENT PRIMARY KEY,
    nombre VARCHAR(100) NOT NULL,
    correo VARCHAR(100) UNIQUE NOT NULL,
    telefono VARCHAR(20),
    direccion VARCHAR(150),
    fechaDeRegistro DATETIME DEFAULT CURRENT_TIMESTAMP
);
"""

TABLAS["Zona"] = """
CREATE TABLE IF NOT EXISTS Zona (
    id INT AUTO_INCREMENT PRIMARY KEY,
    nombre VARCHAR(100) NOT NULL,
    categoria VARCHAR(50),
    numeroIncidencias INT DEFAULT 0,
    coordenadas VARCHAR(255)
);
"""

TABLAS["Comentario"] = """
CREATE TABLE IF NOT EXISTS Comentario (
    id INT AUTO_INCREMENT PRIMARY KEY,
    id_usuario INT,
    id_reporte INT,
    texto TEXT,
    fecha DATETIME DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (id_usuario) REFERENCES Usuario(id) ON DELETE CASCADE
);
"""

TABLAS["Multimedia"] = """
CREATE TABLE IF NOT EXISTS Multimedia (
    id INT AUTO_INCREMENT PRIMARY KEY,
    id_reporte INT,
    tipoArchivo VARCHAR(50),
    rutaArchivo VARCHAR(255)
);
"""

TABLAS["Sensor"] = """
CREATE TABLE IF NOT EXISTS Sensor (
    id INT AUTO_INCREMENT PRIMARY KEY,
    id_zona INT,
    tipo VARCHAR(50),
    ubicacion VARCHAR(150),
    fechaInstalacion DATE,
    modelo VARCHAR(50),
    estado VARCHAR(50),
    FOREIGN KEY (id_zona) REFERENCES Zona(id) ON DELETE CASCADE
);
"""

TABLAS["Indicador"] = """
CREATE TABLE IF NOT EXISTS Indicador (
    id INT AUTO_INCREMENT PRIMARY KEY,
    id_zona INT,
    id_registro_sensor INT,
    nombre VARCHAR(100),
    descripcion TEXT,
    valor DECIMAL(10,2),
    fecha DATETIME DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (id_zona) REFERENCES Zona(id) ON DELETE CASCADE
);
"""

TABLAS["Informe"] = """
CREATE TABLE IF NOT EXISTS Informe (
    id INT AUTO_INCREMENT PRIMARY KEY,
    id_indicador INT,
    titulo VARCHAR(100),
    descripcion TEXT,
    fecha DATETIME DEFAULT CURRENT_TIMESTAMP,
    tipo VARCHAR(50),
    fuentes TEXT,
    FOREIGN KEY (id_indicador) REFERENCES Indicador(id) ON DELETE CASCADE
);
"""

def crear_tablas(cursor):
    for nombre, ddl in TABLAS.items():
        try:
            cursor.execute(ddl)
            print(f"Tabla {nombre} lista.")
        except mysql.connector.Error as err:
            print(f"Error creando tabla {nombre}: {err}")

def insertar_datos(cursor):
    cursor.execute("""
        INSERT INTO Usuario(nombre, correo, telefono, direccion)
        VALUES
        ('Ana Torres','ana@example.com','611223344','Calle Sol 21'),
        ('Jose Pérez','jose@example.com','600112233','Av. Luna 10')
    """)

    cursor.execute("""
        INSERT INTO Zona(nombre, categoria, coordenadas)
        VALUES
        ('Zona Norte', 'Residencial', '40.123,-3.554'),
        ('Zona Centro', 'Comercial', '40.415,-3.707')
    """)

    cursor.execute("""
        INSERT INTO Sensor(id_zona, tipo, ubicacion, fechaInstalacion, modelo, estado)
        VALUES
        (1,'Temperatura','Edificio A','2024-02-10','TX-100','Activo'),
        (2,'Humedad','Plaza Mayor','2023-10-03','HX-22','Activo')
    """)

    cursor.execute("""
        INSERT INTO Indicador(id_zona, nombre, valor)
        VALUES
        (1,'Temperatura media',22.5),
        (2,'Humedad ambiente',60.3)
    """)

    cursor.execute("""
        INSERT INTO Informe(id_indicador, titulo, descripcion, tipo)
        VALUES
        (1,'Informe clima','Reporte de temperatura mensual','clima'),
        (2,'Informe humedad','Reporte de humedad','clima')
    """)

    print("Datos insertados correctamente.")

def consultas(cursor):
    print("1 Usuarios registrados")
    cursor.execute("SELECT nombre, correo FROM Usuario")
    print(cursor.fetchall())

    print("2 Sensores por zona")
    cursor.execute("""
        SELECT Zona.nombre, Sensor.tipo, Sensor.estado
        FROM Sensor
        JOIN Zona ON Sensor.id_zona = Zona.id
    """)
    print(cursor.fetchall())

    print("3 Informes generados")
    cursor.execute("""
        SELECT Informe.titulo, Indicador.nombre, Informe.fecha
        FROM Informe
        JOIN Indicador ON Informe.id_indicador = Indicador.id
    """)
    print(cursor.fetchall())

conn = None
cursor = None

try:
    conn = mysql.connector.connect(**config)
    cursor = conn.cursor()

    cursor.execute(f"USE {DB_NAME}")

    crear_tablas(cursor)
    insertar_datos(cursor)
    conn.commit()
    consultas(cursor)

except mysql.connector.Error as err:
    print('Error: ', err)

except Exception as e:
    print("Error general:", e)

finally:
    if cursor:
        cursor.close()
    if conn:
        conn.close()