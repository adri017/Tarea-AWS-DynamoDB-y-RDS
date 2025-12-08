import boto3
from boto3.dynamodb.conditions import Key, Attr
from datetime import datetime
from dotenv import load_dotenv
import uuid
import os
from decimal import Decimal


load_dotenv()

session = boto3.session.Session(
    aws_access_key_id=os.getenv("ACCESS_KEY"),
    aws_secret_access_key=os.getenv("SECRET_KEY"),
    aws_session_token=os.getenv("SESSION_TOKEN"),
    region_name=os.getenv("REGION")
)

dynamodb = session.resource('dynamodb')
dynamodb_client = session.client('dynamodb')



def crear_tablas_dynamo():

    def esperar(tabla_nombre):
        tabla = dynamodb.Table(tabla_nombre)
        tabla.wait_until_exists()
        print(f"Tabla {tabla_nombre} activa.")

    try:
        dynamodb.create_table(
            TableName='RegistroSensor',
            AttributeDefinitions=[
                {'AttributeName': 'id_sensor', 'AttributeType': 'N'},
                {'AttributeName': 'fecha', 'AttributeType': 'S'},
                {'AttributeName': 'valor', 'AttributeType': 'N'}
            ],
            KeySchema=[
                {'AttributeName': 'id_sensor', 'KeyType': 'HASH'},
                {'AttributeName': 'fecha', 'KeyType': 'RANGE'}
            ],
            GlobalSecondaryIndexes=[
                {
                    'IndexName': 'ValorIndex',
                    'KeySchema': [
                        {'AttributeName': 'valor', 'KeyType': 'HASH'},
                        {'AttributeName': 'fecha', 'KeyType': 'RANGE'}
                    ],
                    'Projection': {'ProjectionType': 'ALL'},
                    'ProvisionedThroughput': {'ReadCapacityUnits': 5, 'WriteCapacityUnits': 5}
                }
            ],
            ProvisionedThroughput={'ReadCapacityUnits': 5, 'WriteCapacityUnits': 5}
        )
        print("Tabla RegistroSensor creada.")
    except Exception as e:
        print("RegistroSensor:", e)
    esperar("RegistroSensor")

    try:
        dynamodb.create_table(
            TableName='Alerta',
            KeySchema=[
                {'AttributeName': 'id_alerta', 'KeyType': 'HASH'},
                {'AttributeName': 'fecha', 'KeyType': 'RANGE'}
            ],
            AttributeDefinitions=[
                {'AttributeName': 'id_alerta', 'AttributeType': 'S'},
                {'AttributeName': 'fecha', 'AttributeType': 'S'},
                {'AttributeName': 'prioridad', 'AttributeType': 'S'}
            ],
            GlobalSecondaryIndexes=[
                {
                    'IndexName': 'PrioridadIndex',
                    'KeySchema': [
                        {'AttributeName': 'prioridad', 'KeyType': 'HASH'},
                        {'AttributeName': 'fecha', 'KeyType': 'RANGE'}
                    ],
                    'Projection': {'ProjectionType': 'ALL'},
                    'ProvisionedThroughput': {'ReadCapacityUnits': 5, 'WriteCapacityUnits': 5}
                }
            ],
            ProvisionedThroughput={'ReadCapacityUnits': 5, 'WriteCapacityUnits': 5}
        )
        print("Tabla Alerta creada.")
    except Exception as e:
        print("Alerta:", e)
    esperar("Alerta")

    try:
        dynamodb.create_table(
            TableName='Reporte',
            KeySchema=[
                {'AttributeName': 'id_reporte', 'KeyType': 'HASH'},
                {'AttributeName': 'fechaHora', 'KeyType': 'RANGE'}
            ],
            AttributeDefinitions=[
                {'AttributeName': 'id_reporte', 'AttributeType': 'S'},
                {'AttributeName': 'fechaHora', 'AttributeType': 'S'},
                {'AttributeName': 'tipoIncidencia', 'AttributeType': 'S'}
            ],
            GlobalSecondaryIndexes=[
                {
                    'IndexName': 'TipoIncidenciaIndex',
                    'KeySchema': [
                        {'AttributeName': 'tipoIncidencia', 'KeyType': 'HASH'},
                        {'AttributeName': 'fechaHora', 'KeyType': 'RANGE'}
                    ],
                    'Projection': {'ProjectionType': 'ALL'},
                    'ProvisionedThroughput': {'ReadCapacityUnits': 5, 'WriteCapacityUnits': 5}
                }
            ],
            ProvisionedThroughput={'ReadCapacityUnits': 5, 'WriteCapacityUnits': 5}
        )
        print("Tabla Reporte creada.")
    except Exception as e:
        print("Reporte:", e)
    esperar("Reporte")

def insertar_registro_sensor(id_sensor, valor, unidad):
    tabla = dynamodb.Table('RegistroSensor')
    fecha = datetime.now().isoformat()

    tabla.put_item(Item={
        'id_sensor': id_sensor,
        'fecha': fecha,
        'valor': Decimal(str(valor)),
        'unidad': unidad
    })
    return fecha


def insertar_alerta(mensaje, prioridad):
    tabla = dynamodb.Table('Alerta')
    id_alerta = str(uuid.uuid4())
    fecha = datetime.now().isoformat()

    tabla.put_item(Item={
        'id_alerta': id_alerta,
        'fecha': fecha,
        'mensaje': mensaje,
        'prioridad': prioridad
    })
    return id_alerta, fecha


def insertar_reporte(id_usuario, id_zona, tipoIncidencia, estado, prioridad):
    tabla = dynamodb.Table('Reporte')
    id_reporte = str(uuid.uuid4())
    fechaHora = datetime.now().isoformat()

    tabla.put_item(Item={
        'id_reporte': id_reporte,
        'fechaHora': fechaHora,
        'id_usuario': Decimal(id_usuario),
        'id_zona': Decimal(id_zona),
        'tipoIncidencia': tipoIncidencia,
        'estado': estado,
        'prioridad': prioridad
    })
    return id_reporte, fechaHora



def obtener_item(tabla, key):
    tabla = dynamodb.Table(tabla)
    response = tabla.get_item(Key=key)
    return response.get('Item')


def actualizar_item(tabla, key, update_expression, attr_values):
    tabla = dynamodb.Table(tabla)
    tabla.update_item(
        Key=key,
        UpdateExpression=update_expression,
        ExpressionAttributeValues=attr_values
    )


def eliminar_item(tabla, key):
    tabla = dynamodb.Table(tabla)
    tabla.delete_item(Key=key)


def scan_filtrado(tabla, filtro_attr, operador, valor):
    tabla = dynamodb.Table(tabla)

    if operador == '>=':
        filter_exp = Attr(filtro_attr).gte(valor)
    elif operador == '<=':
        filter_exp = Attr(filtro_attr).lte(valor)
    else:
        filter_exp = Attr(filtro_attr).eq(valor)

    response = tabla.scan(FilterExpression=filter_exp)
    print('Scan filtrado: ', response['Items'])

def partiql_query(query):
    response = dynamodb_client.execute_statement(Statement=query)
    print('Partial query: ', response['Items'])

crear_tablas_dynamo()

registro1 = insertar_registro_sensor(1, 23.5, 'C')
registro2 = insertar_registro_sensor(2, 45.2, 'C')
registro3 = insertar_registro_sensor(3, 12.1, 'C')

id_a1, a1 = insertar_alerta("Alerta de temperatura alta", "Alta")
id_a2, a2 = insertar_alerta("Alerta de sensor desconectado", "Media")
id_a3, a3 = insertar_alerta("Alerta de intrusión detectada", "Alta")

id_r1, r1 = insertar_reporte(1, 1, "Robo", "Pendiente", "Alta")
id_r2, r2 = insertar_reporte(2, 2, "Vandalismo", "Resuelto", "Media")
id_r3, r3 = insertar_reporte(3, 3, "Ruido", "Pendiente", "Baja")

print('Obtener item: ',obtener_item("Reporte", {"id_reporte": id_r1, "fechaHora": r1}))

actualizar_item(
    "Reporte",
    {"id_reporte": id_r1, "fechaHora": r1},
    "SET estado = :e",
    {":e": "Resuelto"}
)

eliminar_item("Alerta", {"id_alerta": id_a2, "fecha": a2})

scan_filtrado("Reporte", "id_zona", ">=", 2)

partiql_query("SELECT * FROM RegistroSensor WHERE id_sensor = 1")
