"""Consume SeaweedFS filer events from RabbitMQ and handle new photos."""
import os
import signal
import sys
import threading
import time

import pika

import filer_pb2  # generated from filer.proto in the Docker build

RABBIT_URL = os.environ.get("RABBIT_URL", "amqp://admin:admin123@localhost:5672/")
QUEUE = os.environ.get("QUEUE", "seaweed-events-q")
BUCKET = os.environ.get("BUCKET", "photos")
PREFIX = f"/buckets/{BUCKET}/"
# Stand-in for real work (part 3 makes thumbnails), so the scaling is visible.
WORK_SECONDS = float(os.environ.get("WORK_SECONDS", "5"))


def handle(path: str, body: bytes) -> None:
    if not path.startswith(PREFIX):
        print(f"Skipping {path}: not in bucket {BUCKET}")
        return

    event = filer_pb2.EventNotification()
    event.ParseFromString(body)

    if not event.HasField("new_entry"):
        print(f"Skipping {path}: deleted")
        return
    entry = event.new_entry
    if entry.is_directory:
        print(f"Skipping {path}: a folder")
        return

    key = path[len(PREFIX):]
    action = "Changed" if event.HasField("old_entry") else "New"
    print(f"{action} file: {BUCKET}/{key} "
          f"({entry.attributes.file_size} bytes, {entry.attributes.mime or 'unknown type'})")
    time.sleep(WORK_SECONDS)


def on_message(ch, method, properties, body):
    key = (properties.headers or {}).get("key", "")
    path = key.decode() if isinstance(key, bytes) else str(key)
    try:
        handle(path, body)
    except Exception as error:  # a bad message must not stop the worker
        print(f"Failed on {path}: {error!r}")
    # Ack everything, skipped and failed messages too, or the queue never drains.
    ch.basic_ack(delivery_tag=method.delivery_tag)


def main() -> None:
    stop = threading.Event()
    lost = []

    def on_close(_conn, reason):
        if not stop.is_set():
            lost.append(reason)
        stop.set()

    # Python runs as PID 1 in the container, and PID 1 ignores SIGTERM unless
    # it handles it. Without this, every scale-down waits out the 30 s grace period.
    signal.signal(signal.SIGTERM, lambda *_: stop.set())

    # pika.Connection runs the network I/O on its own thread and our callback on
    # another, so heartbeats keep going while a message takes a while.
    conn = pika.Connection(pika.URLParameters(RABBIT_URL), on_close_callback=on_close)
    ch = conn.channel()
    ch.basic_qos(prefetch_count=1)  # one message at a time, so new pods get work too
    print(f"Worker started, waiting on {QUEUE}")
    ch.basic_consume(queue=QUEUE, on_message_callback=on_message)

    stop.wait()
    if lost:
        print(f"Connection lost: {lost[0]}")
        sys.exit(1)  # let Kubernetes restart us
    print("Stopping: finishing the current message")
    conn.close()  # waits for the callback in progress, then closes
    print("Stopped")


if __name__ == "__main__":
    main()
