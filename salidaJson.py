import os
import json
from decimal import Decimal
from datetime import datetime, date
import boto3
from boto3.dynamodb.conditions import Key, Attr
import mysql.connector
from mysql.connector import errorcode
from dotenv import load_dotenv

load_dotenv()

session = boto3.session.Session(
    aws_access_key_id=os.getenv("ACCESS_KEY"),
    aws_secret_access_key=os.getenv("SECRET_KEY"),
    aws_session_token=os.getenv("SESSION_TOKEN"),
    region_name=os.getenv("REGION")
)

dynamodb = session.resource("dynamodb")
dynamodb_client = session.client("dynamodb")
rds_client = session.client("rds")

DB_INSTANCE_ID = os.getenv('DB_INSTANCE_ID')
DB_NAME = os.getenv('DB_NAME')


def obtener_endpoint_rds():
    resp = rds_client.describe_db_instances(DBInstanceIdentifier=DB_INSTANCE_ID)
    endpoint = resp["DBInstances"][0]["Endpoint"]["Address"]
    return endpoint


def conectar_rds():
    host = obtener_endpoint_rds()

    config = {
        "user": os.getenv("RDS_USER") or "admin",
        "password": os.getenv("RDS_PASS") or "admin1234",
        "host": host,
        "database": DB_NAME,
        "port": 3306,
    }

    conn = mysql.connector.connect(**config)
    return conn


def obtener_datos_dynamodb():
    datos = {}

    tabla_registro = dynamodb.Table("RegistroSensor")
    resp_reg = tabla_registro.scan(
        FilterExpression=Attr("valor").gte(Decimal("20"))
    )
    datos["registro_sensor_valor_mayor_20"] = resp_reg.get("Items", [])

    tabla_alerta = dynamodb.Table("Alerta")
    resp_alerta = tabla_alerta.scan(
        FilterExpression=Attr("prioridad").eq("Alta")
    )
    datos["alertas_prioridad_alta"] = resp_alerta.get("Items", [])

    tabla_reporte = dynamodb.Table("Reporte")
    resp_reporte = tabla_reporte.scan(
        FilterExpression=Attr("prioridad").eq("Alta") & Attr("id_zona").gte(Decimal("2"))
    )
    datos["reportes_prioridad_alta_zona_ge_2"] = resp_reporte.get("Items", [])

    partiql_resp = dynamodb_client.execute_statement(
        Statement="SELECT * FROM RegistroSensor WHERE id_sensor = 1"
    )
    datos["partiql_registro_sensor_id_1"] = partiql_resp.get("Items", [])

    return datos


def obtener_datos_rds():
    datos = {}
    conn = None
    cursor = None

    try:
        conn = conectar_rds()
        cursor = conn.cursor(dictionary=True)

        cursor.execute("""
            SELECT id, id_zona, tipo, ubicacion, modelo, estado
            FROM Sensor
            WHERE estado = 'Activo'
        """)
        datos["sensores_activos"] = cursor.fetchall()

        cursor.execute("""
            SELECT Informe.id, Informe.titulo, Informe.descripcion,
                   Informe.fecha, Informe.tipo, Indicador.nombre AS indicador
            FROM Informe
            JOIN Indicador ON Informe.id_indicador = Indicador.id
            WHERE Informe.tipo = 'clima'
        """)
        datos["informes_clima"] = cursor.fetchall()

        cursor.execute("""
            SELECT DISTINCT Zona.id, Zona.nombre, Zona.categoria, Zona.coordenadas
            FROM Zona
            JOIN Sensor ON Zona.id = Sensor.id_zona
        """)
        datos["zonas_con_sensores"] = cursor.fetchall()

    except mysql.connector.Error as err:
        print('Error: ', err)
    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()

    return datos


def decimal_default(obj):
    if isinstance(obj, Decimal):
        return float(obj)
    if isinstance(obj, (datetime, date)):
        return obj.isoformat()
    return str(obj)


def main():
    print("Obteniendo datos de DynamoDB...")
    datos_dynamo = obtener_datos_dynamodb()

    print("Obteniendo datos de RDS...")
    datos_rds = obtener_datos_rds()

    combinado = {
        "dynamodb": datos_dynamo,
        "rds": datos_rds
    }

    salida = "datos_combinados.json"
    with open(salida, "w", encoding="utf-8") as f:
        json.dump(combinado, f, ensure_ascii=False, indent=2, default=decimal_default)

    print(f"Fichero JSON generado: {salida}")


if __name__ == "__main__":
    main()
