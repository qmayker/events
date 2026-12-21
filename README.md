# Events

Невеликий RabbitMQ-клієнт для відправки та обробки подій.

## Зміст

- [Встановлення](#встановлення)
- [Налаштування RabbitMQ](#налаштування-rabbitmq)
- [Формат повідомлення](#формат-повідомлення)
- [Відправка повідомлення](#відправка-повідомлення)
- [Прийом і обробка повідомлень](#прийом-i-обробка-повідомлень)
- [Поведінка ACK і NACK](#поведінка-ack-i-nack)
- [Тестові скрипти](#тестові-скрипти)
- [Локальний запуск RabbitMQ](#локальний-запуск-rabbitmq)

## Встановлення

Встановіть пакет напряму з GitHub у своєму проєкті:

```powershell
python -m pip install "git+https://github.com/qmayker/events.git"
```

Pika встановиться автоматично як залежність. Після встановлення пакет можна
імпортувати у коді:

```python
from events.connection import Connection, create_connection_parameters
from events.messages import EventDict, Message
```

Для відтворюваних збірок рекомендується встановлювати конкретний Git-тег,
наприклад:

```powershell
python -m pip install "git+https://github.com/qmayker/events.git@v0.1.0"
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

Назви змінних і значення за замовчуванням:

| Змінна | Призначення | За замовчуванням |
| --- | --- | --- |
| `MQ_HOST` | Адреса RabbitMQ-сервера | `localhost` |
| `MQ_PORT` | Порт RabbitMQ AMQP | `5672` |
| `RABBITMQ_DEFAULT_USER` | Ім'я користувача RabbitMQ | `qsite` |
| `RABBITMQ_DEFAULT_PASS` | Пароль RabbitMQ | `qsite` |
| `QUEUE_NAME` | Назва черги для тестових скриптів | `events` |

Для Linux або macOS значення середовища задаються через `export` замість
змінних PowerShell.

## Формат повідомлення

Повідомлення кодується у JSON і містить відправника та вміст події:

```json
{
  "sender": "cms",
  "content": {
    "event_name": "event_created",
    "data": ["event-id"]
  }
}
```

`event_name` визначає, які обробники мають отримати повідомлення. `data` —
довільний список значень для обробника.

## Відправка повідомлення

Створіть `ConnectionParameters`, підключення та канал черги, а потім надішліть
одне або кілька повідомлень:

```python
from events.connection import Connection, create_connection_parameters
from events.messages import EventDict, Message

connection_parameters = create_connection_parameters(
    host="localhost",
    port=5672,
    username="qsite",
    password="qsite",
)

message = Message(
    sender="my-app",
    content=EventDict(
        event_name="event_created",
        data=["event-123", {"source": "api"}],
    ),
)

connection = Connection(connection_parameters)
connection.connect()
try:
    channel = connection.start_queue("events")
    channel.publish("events", message)
finally:
    connection.close()
```

`start_queue()` оголошує чергу як durable. Для відправки групи повідомлень
можна передати кортеж або список у `publish_messages()`:

```python
messages = [
    Message("my-app", EventDict(event_name="event_created", data=["event-123"])),
    Message("my-app", EventDict(event_name="event_deleted", data=["event-124"])),
]

channel.publish_messages("events", messages)
```

Той самий приклад із налаштуваннями зі змінних середовища:

```python
import os

from events.connection import Connection, create_connection_parameters
from events.messages import EventDict, Message

parameters = create_connection_parameters(
    host=os.getenv("MQ_HOST", "localhost"),
    port=int(os.getenv("MQ_PORT", "5672")),
    username=os.getenv("RABBITMQ_DEFAULT_USER", "qsite"),
    password=os.getenv("RABBITMQ_DEFAULT_PASS", "qsite"),
)

connection = Connection(parameters)
connection.connect()
try:
    channel = connection.start_queue(os.getenv("QUEUE_NAME", "events"))
    channel.publish(
        os.getenv("QUEUE_NAME", "events"),
        Message(
            sender="my-app",
            content=EventDict(event_name="event_created", data=["event-123"]),
        ),
    )
finally:
    connection.close()
```

## Прийом і обробка повідомлень

Для кожного `event_name` створюється окремий обробник. Він має успадковувати
`EventHandler`, містити `event_name` і реалізувати метод `handle()`:

```python
from logging import getLogger

from events.handlers import EventHandler

logger = getLogger(__name__)


class EventCreatedHandler(EventHandler):
    event_name = "event_created"

    def handle(self) -> None:
        event_id = self.data["data"][0]
        logger.info("Створено подію: %s", event_id)
```

Зареєструйте обробники в `EventRegistry`, передайте реєстр у
`QueueMessageHandler` і запустіть слухач:

```python
import os

from events.main import (
    connection_parameters_from_env,
    listen,
    start,
)
from events.handlers import QueueMessageHandler
from events.registry import EventRegistry

queue_name = os.getenv("QUEUE_NAME", "events")

registry = EventRegistry()
registry.register(EventCreatedHandler)

handler = QueueMessageHandler(registry=registry)
channel = start(queue_name, connection_parameters_from_env())
listen(queue_name, channel, handler)
```

Слухач працює до переривання процесу та споживає повідомлення з черги
`QUEUE_NAME` або з `events`, якщо змінна не задана.

Щоб зареєструвати кілька обробників одного типу події, викличте `register()`
для кожного класу. Всі зареєстровані обробники типу події будуть запущені.

Тестовий слухач реєструє вбудовані обробники подій `test_event`, `test_nack`,
`event_created` і `event_deleted`:

```powershell
python -m events._listen
```

Для запуску напряму з каталога пакета можна використати:

```powershell
python _listen.py
```

## Поведінка ACK і NACK

- Успішна обробка завершується автоматично викликом `basic_ack`.
- Відсутній обробник для `event_name` приводить до NACK із повторним
  поверненням повідомлення в чергу.
- Якщо обробник викликає `self.nack()`, повідомлення повертається в чергу.
- Помилка всередині обробника також приводить до NACK із повторним
  поверненням повідомлення в чергу.

Приклад обробки помилкової ситуації:

```python
from events.handlers import EventHandler


class TestNackHandler(EventHandler):
    event_name = "test_nack"

    def handle(self) -> None:
        # Повідомлення буде повернуте до черги для повторної спроби.
        self.nack()
```

Через автоматичне повторне повернення NACK повідомленням із тимчасовими
помилками має бути забезпечено обробку повторів у власному коді або використано
зовнішній механізм повторних спроб.

## Тестові скрипти

У другому терміналі запустіть тестове відправлення:

```powershell
python -m events.test
```

Або напряму з каталога пакета:

```powershell
python test.py
```

Тестовий відправник надсилає до черги три події:

- `test_event` — записує отримані дані в лог;
- `event_created` — записує створену подію в лог;
- `event_deleted` — записує видалену подію в лог.

Для перевірки NACK окремо відправте `test_nack` через власний скрипт або
подібний приклад:

```python
from events.connection import Connection, create_connection_parameters
from events.messages import EventDict, Message

parameters = create_connection_parameters(
    host="localhost",
    port=5672,
    username="qsite",
    password="qsite",
)

message = Message(
    sender="test",
    content=EventDict(event_name="test_nack", data=["повторна спроба"]),
)

connection = Connection(parameters)
connection.connect()
try:
    channel = connection.start_queue("events")
    channel.publish("events", message)
finally:
    connection.close()
```

## Локальний запуск RabbitMQ

Для локальної перевірки можна запустити офіційний образ RabbitMQ з web UI:

```powershell
docker run --name events-rabbitmq `
  -e RABBITMQ_DEFAULT_USER=qsite `
  -e RABBITMQ_DEFAULT_PASS=qsite `
  -p 5672:5672 `
  -p 15672:15672 `
  -d rabbitmq:3-management
```

Після запуску:

- AMQP-сервер доступний за адресою `localhost:5672`;
- management UI доступний за адресою `http://localhost:15672`;
- логін і пароль за замовчуванням у прикладі: `qsite` / `qsite`.

У другому терміналі запустіть слухача, а потім у третьому — тестове
відправлення:

```powershell
$env:MQ_HOST = "localhost"
$env:MQ_PORT = "5672"
$env:RABBITMQ_DEFAULT_USER = "qsite"
$env:RABBITMQ_DEFAULT_PASS = "qsite"
$env:QUEUE_NAME = "events"

python -m events._listen
```

```powershell
$env:MQ_HOST = "localhost"
$env:MQ_PORT = "5672"
$env:RABBITMQ_DEFAULT_USER = "qsite"
$env:RABBITMQ_DEFAULT_PASS = "qsite"
$env:QUEUE_NAME = "events"

python -m events.test
```
