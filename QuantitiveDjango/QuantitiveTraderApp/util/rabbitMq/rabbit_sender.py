import pika
import json

credentials = pika.PlainCredentials('admin', 'admin')
connection = pika.BlockingConnection(pika.ConnectionParameters(host = '146.56.104.26',port = 5672,virtual_host = '/',credentials = credentials))
channel = connection.channel()

channel.queue_declare(queue = 'pickup_que', durable = True)


channel.basic_publish(exchange='',
                      routing_key='pickup_que',
                      body='Hello World!')
print(" [x] Sent 'Hello World!'")

connection.close()