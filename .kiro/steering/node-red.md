---
inclusion: always
---

# Node-RED — корпоративная сборка PrivatBank

## Кастомные ноды

HTTP-запросы делаются через кастомную ноду:
- **Тип в JSON**: `pb-http-request` (НЕ `http request`, НЕ `pb - http - request`)
- **Модуль**: `@pb-node-red/pb-http` версия `22.0.0`
- **Обязательный global-config** при экспорте:
```json
{"id": "global-config-id", "type": "global-config", "env": [], "modules": {"@pb-node-red/pb-http": "22.0.0"}}
```

### Параметры pb-http-request:
```json
{
  "type": "pb-http-request",
  "name": "",
  "method": "POST",
  "ret": "obj",
  "paytoqs": false,
  "url": "",
  "tls": "",
  "persist": false,
  "throwNot200": false,
  "proxy": "",
  "authType": "",
  "headers": "{{headers}}",
  "payload": "{{payload}}",
  "timeout": "",
  "customTimeout": false,
  "showLogs": false
}
```

## Недоступные стандартные ноды

НЕ использовать (их нет в этой сборке):
- `http in`
- `http request`
- `http response`

## Доступные ноды

### common
inject, debug, complete, catch, status, link in, link call, link out, comment

### function
switch, change, range, template, delay, trigger, filter, function, config, converter, random

### network
mqtt in, mqtt out, websocket in, websocket out, tcp in, tcp out, tcp request, udp in, udp out, **pb-http-request**

### sequence
split, join, sort, batch

### parser
csv, html, json, xml

## Правила при генерации Node-RED flow

1. Для HTTP-вызовов использовать ТОЛЬКО `pb-http-request`
2. Для входа (триггер потока) использовать `inject` или `link in`
3. Всегда включать `global-config` с модулем `@pb-node-red/pb-http`
4. Для отладки использовать `debug` (не `http response`)
