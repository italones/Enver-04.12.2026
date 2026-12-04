import socket
import json

HOST = '127.0.0.1'
PORT = 9090


def main():
    sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    sock.connect((HOST, PORT))
    print(f"Подключено к {HOST}:{PORT}")

    try:
        while True:
            raw = input("Введите продукты через запятую (или 'quit'): ").strip()
            if raw.lower() == "quit":
                sock.sendall(json.dumps(
                    {"command": "quit"}, ensure_ascii=False).encode())
                print(sock.recv(4096).decode('utf-8'))
                break

            products = [p.strip() for p in raw.split(",") if p.strip()]
            request = {"command": "search", "products": products}
            sock.sendall(json.dumps(request, ensure_ascii=False).encode())

            response = json.loads(sock.recv(65536).decode('utf-8'))

            if "error" in response:
                print("Ошибка:", response["error"])
                continue

            recipes = response.get("recipes", [])
            if not recipes:
                print("Рецептов с такими продуктами не найдено.")
            else:
                print(f"Найдено рецептов: {len(recipes)}")
                for r in recipes:
                    print(f"  • {r['name']}: {', '.join(r['products'])}")
    finally:
        sock.close()


if __name__ == "__main__":
    main()