# Events

Невеликий RabbitMQ-клієнт для відправки та обробки подій.

## Встановлення

Створіть віртуальне середовище та встановіть Pika:

```powershell
python -m venv venv
.\venv\Scripts\Activate.ps1
python -m pip install pika==1.3.2
```

## Налаштування RabbitMQ

За замовчуванням використовуються такі параметри:

- host: `localhost`
- port: `5672`
- username: `qsite`
- password: `qsite`
- queue: `events`

Їх можна перевизначити змінними середовища:

```powershell
$env:MQ_HOST = "localhost"
$env:MQ_PORT = "5672"
$env:RABBITMQ_DEFAULT_USER = "qsite"
$env:RABBITMQ_DEFAULT_PASS = "qsite"
$env:QUEUE_NAME = "events"
```

## Запуск слухача

У першому терміналі запустіть тестовий слухач черги:

```powershell
python -m events._listen
```

Для запуску напряму з каталога пакета також можна використати:

```powershell
python _listen.py
```

Слухач зареєструє обробники подій `test_event`, `test_nack`, `event_created` і `event_deleted`.

## Відправка тестових подій

У другому терміналі запустіть тестове відправлення:

```powershell
python -m events.test
```

Або напряму з каталога пакета:

```powershell
python test.py
```

Приклад коду відправлення подій:

```python
from events.connection import Connection, create_connection_parameters
from events.messages import EventDict, Message

queue_name = "events"
connection = Connection(
    create_connection_parameters(
        host="localhost",
        port=5672,
        username="qsite",
        password="qsite",
    )
)

messages = (
    Message(
        sender="test",
        content=EventDict(
            event_name="test_event",
            data=["Hello, World!"],
        ),
    ),
    Message(
        sender="test",
        content=EventDict(
            event_name="event_created",
            data=["test-event-created"],
        ),
    ),
    Message(
        sender="test",
        content=EventDict(
            event_name="event_deleted",
            data=["test-event-deleted"],
        ),
    ),
)

connection.connect()
try:
    channel = connection.start_queue(queue_name)
    channel.publish_messages(queue_name, messages)
finally:
    connection.close()
```
