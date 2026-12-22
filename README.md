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

Pika і Pydantic встановляться автоматично як залежності. Після встановлення пакет можна
імпортувати у коді:

```python
from events.connection import Connection, create_connection_parameters
from events.messages import Event, Message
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
  "event_type": "TextEvent",
  "content": {
    "event_name": "event_created",
    "data": {"text": "event-id"}
  }
}
```

`event_name` визначає, які обробники отримають повідомлення. `event_type` —
назва класу події, зареєстрованого в отримувача. Поле `data` містить дані
Pydantic-моделі події.

Формат повідомлення змінився: старі повідомлення без `event_type` потрібно
надіслати повторно. Вже втрачені під час попередньої серіалізації дані
відновити неможливо.

## Відправка повідомлення

Створіть `ConnectionParameters`, підключення та канал черги, а потім надішліть
одне або кілька повідомлень:

```python
from events.connection import Connection, create_connection_parameters
from events.messages import Message, TextData, TextEvent

connection_parameters = create_connection_parameters(
    host="localhost",
    port=5672,
    username="qsite",
    password="qsite",
)

message = Message(
    sender="my-app",
    content=TextEvent(
        event_name="event_created",
        data=TextData(text="event-123"),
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
    Message(sender="my-app", content=TextEvent(
        event_name="event_created", data=TextData(text="event-123")
    )),
    Message(sender="my-app", content=TextEvent(
        event_name="event_deleted", data=TextData(text="event-124")
    )),
]

channel.publish_messages("events", messages)
```

Той самий приклад із налаштуваннями зі змінних середовища:

```python
import os

from events.connection import Connection, create_connection_parameters
from events.messages import Message, TextData, TextEvent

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
            content=TextEvent(
                event_name="event_created", data=TextData(text="event-123")
            ),
        ),
    )
finally:
    connection.close()
```

## Прийом і обробка повідомлень

Користувач може визначити власні моделі та обробник:

```python
from logging import getLogger

from pydantic import BaseModel
from events.handlers import EventHandler
from events.messages import Event, Message

logger = getLogger(__name__)


class CreatedData(BaseModel):
    event_id: str


class CreatedEvent(Event):
    data: CreatedData


class EventCreatedHandler(EventHandler[CreatedEvent]):
    event_name = "event_created"
    event_type = CreatedEvent

    def handle(self) -> None:
        logger.info("Створено подію: %s", self.data.data.event_id)
```

Відправник створює повідомлення з `CreatedEvent`, наприклад:

```python
message = Message(
    sender="my-app",
    content=CreatedEvent(
        event_name="event_created", data=CreatedData(event_id="event-123")
    ),
)
```

На стороні отримувача `registry.register(EventCreatedHandler)` реєструє також
`CreatedEvent`. Відправник і отримувач мають використовувати узгоджені назву
класу та схему даних; два різні класи з однаковою назвою в одному реєстрі
заборонені. Кожен підклас `Event` має вказувати конкретну Pydantic-модель
для поля `data`. Для окремого відновлення повідомлень без обробника можна викликати
`registry.register_event(CreatedEvent)` і
`format_bytes_to_message(message_bytes, registry)`.

Зареєструйте обробники в `EventRegistry`, передайте реєстр у
`QueueMessageHandler` і запустіть слухач:

```python
import os

from events.main import listen, start_from_end
from events.handlers import QueueMessageHandler
from events.registry import EventRegistry

queue_name = os.getenv("QUEUE_NAME", "events")

registry = EventRegistry()
registry.register(EventCreatedHandler)

handler = QueueMessageHandler(registry=registry)
started = start_from_end()
started.start_queue(queue_name)
listen(queue_name, started.channel, handler)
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
from events.messages import TextEvent


class TestNackHandler(EventHandler[TextEvent]):
    event_name = "test_nack"
    event_type = TextEvent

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
from events.messages import Message, TextData, TextEvent

parameters = create_connection_parameters(
    host="localhost",
    port=5672,
    username="qsite",
    password="qsite",
)

message = Message(
    sender="test",
    content=TextEvent(
        event_name="test_nack", data=TextData(text="повторна спроба")
    ),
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
