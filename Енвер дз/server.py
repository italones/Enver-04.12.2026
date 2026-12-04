import socket
import threading
import json
import time

HOST = '0.0.0.0'
PORT = 9090

# База рецептов: название -> список продуктов
RECIPES = [
    {"name": "Омлет", "products": ["яйца", "молоко", "масло"]},
    {"name": "Блины", "products": ["мука", "молоко", "яйца", "сахар"]},
    {"name": "Паста карбонара", "products": ["макароны", "бекон", "яйца", "сыр"]},
    {"name": "Салат Цезарь", "products": ["курица", "салат", "сыр", "сухарики"]},
    {"name": "Гречка с мясом", "products": ["гречка", "мясо", "лук", "масло"]},
    {"name": "Сырники", "products": ["творог", "яйца", "мука", "сахар"]},
    {"name": "Куриный суп", "products": ["курица", "картошка", "морковь", "лук"]},
    {"name": "Пицца Маргарита", "products": ["тесто", "томат", "сыр", "базилик"]},
]

# Ограничение: не более 10 запросов в час с одного IP
MAX_REQUESTS = 10
WINDOW_SECONDS = 3600
request_log = {}      # ip -> список timestamp
log_lock = threading.Lock()


def is_allowed(ip: str) -> bool:
    """Проверяет и обновляет лимит запросов для клиента."""
    now = time.time()
    with log_lock:
        timestamps = request_log.get(ip, [])
        # оставляем только запросы за последний час
        timestamps = [t for t in timestamps if now - t < WINDOW_SECONDS]
        if len(timestamps) >= MAX_REQUESTS:
            request_log[ip] = timestamps
            return False
        timestamps.append(now)
        request_log[ip] = timestamps
        return True


def find_recipes(products):
    """Возвращает рецепты, содержащие ВСЕ указанные продукты."""
    wanted = {p.strip().lower() for p in products if p.strip()}
    if not wanted:
        return []
    result = []
    for r in RECIPES:
        rp = {p.lower() for p in r["products"]}
        if wanted.issubset(rp):
            result.append(r)
    return result


def handle_client(conn: socket.socket, addr):
    ip = addr[0]
    print(f"[+] Подключён клиент {addr}")
    try:
        while True:
            data = conn.recv(4096)
            if not data:
                break

            try:
                request = json.loads(data.decode('utf-8'))
            except json.JSONDecodeError:
                conn.sendall(json.dumps(
                    {"error": "Некорректный JSON"}, ensure_ascii=False).encode())
                continue

            if request.get("command") == "quit":
                conn.sendall(json.dumps({"bye": "До свидания!"},
                                        ensure_ascii=False).encode())
                break

            if request.get("command") != "search":
                conn.sendall(json.dumps(
                    {"error": "Неизвестная команда"}, ensure_ascii=False).encode())
                continue

            # Проверка лимита
            if not is_allowed(ip):
                conn.sendall(json.dumps({
                    "error": f"Превышен лимит: не более {MAX_REQUESTS} запросов в час"
                }, ensure_ascii=False).encode())
                continue

            products = request.get("products", [])
            recipes = find_recipes(products)
            conn.sendall(json.dumps(
                {"recipes": recipes}, ensure_ascii=False).encode())

    except ConnectionResetError:
        pass
    finally:
        conn.close()
        print(f"[-] Отключён клиент {addr}")


def main():
    srv = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    srv.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    srv.bind((HOST, PORT))
    srv.listen(100)
    print(f"Сервер запущен на {HOST}:{PORT}")

    try:
        while True:
            conn, addr = srv.accept()
            t = threading.Thread(target=handle_client, args=(conn, addr), daemon=True)
            t.start()
    except KeyboardInterrupt:
        print("\nОстановка сервера")
    finally:
        srv.close()


if __name__ == "__main__":
    main()