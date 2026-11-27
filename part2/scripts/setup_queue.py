"""Declare the exchange SeaweedFS publishes to, our queue, and the binding.

SeaweedFS (through Go CDK) publishes to an existing fanout exchange and never
creates it, so run this once before uploading anything.
"""
import os

import pika

url = os.environ.get("RABBIT_URL", "amqp://admin:admin123@localhost:5672/")

with pika.Connection(pika.URLParameters(url)) as conn:
    ch = conn.channel()
    ch.exchange_declare("seaweed-events", exchange_type="fanout", durable=True)
    ch.queue_declare("seaweed-events-q", durable=True)
    ch.queue_bind("seaweed-events-q", "seaweed-events")
    print("exchange seaweed-events (fanout) -> queue seaweed-events-q")
