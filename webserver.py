import socket
import threading
import time
import os
import argparse

HOST = "127.0.0.1"

HTTP_PORT = 8000
UDP_PORT = 9000

SIMULATE_LOAD = True

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

INDEX_HTML_PATH = os.path.join(BASE_DIR, "index.html")

DEFAULT_INDEX_HTML = """\
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <title>Welcome</title>
</head>
<body>
    <h1>Welcome to the Web Server</h1>
    <p>This page was auto-generated because index.html was not found.</p>
</body>
</html>
"""


def ensure_index_html():
    if not os.path.exists(INDEX_HTML_PATH):
        with open(INDEX_HTML_PATH, "w") as f:
            f.write(DEFAULT_INDEX_HTML)
        log(f"Auto-created index.html at {INDEX_HTML_PATH}")


def log(msg):
    print(f"[{threading.current_thread().name}] {msg}")


def handle_http_client(client_socket, addr):
    start_time = time.time()

    try:
        request = client_socket.recv(4096).decode(errors="ignore")

        if not request:
            return

        first_line = request.splitlines()[0]

        log(f"Request from {addr} -> {first_line}")

        if SIMULATE_LOAD:
            time.sleep(1)

        path = first_line.split()[1]

        if path == "/":
            path = "/index.html"

        file_path = os.path.join(BASE_DIR, path.lstrip("/"))

        if os.path.exists(file_path):

            try:

                with open(file_path, "rb") as f:
                    body = f.read()

                header = (
                    "HTTP/1.1 200 OK\r\n"
                    f"Content-Length: {len(body)}\r\n"
                    "Content-Type: text/html\r\n"
                    "Connection: close\r\n\r\n"
                ).encode()

                client_socket.sendall(header + body)

                log("200 OK")

            except Exception as read_err:

                log(f"500 Internal Server Error: {read_err}")

                body = (
                    b"<h1>500 Internal Server Error</h1>"
                    b"<p>The server encountered an unexpected error.</p>"
                )

                header = (
                    "HTTP/1.1 500 Internal Server Error\r\n"
                    f"Content-Length: {len(body)}\r\n"
                    "Content-Type: text/html\r\n"
                    "Connection: close\r\n\r\n"
                ).encode()

                client_socket.sendall(header + body)

        else:

            body = b"<h1>404 Not Found</h1>"

            header = (
                "HTTP/1.1 404 Not Found\r\n"
                f"Content-Length: {len(body)}\r\n"
                "Content-Type: text/html\r\n"
                "Connection: close\r\n\r\n"
            ).encode()

            client_socket.sendall(header + body)

            log("404 NOT FOUND")

    except Exception as e:

        log(f"500 Internal Server Error: {e}")

        try:

            body = (
                b"<h1>500 Internal Server Error</h1>"
                b"<p>The server encountered an unexpected error.</p>"
            )

            header = (
                "HTTP/1.1 500 Internal Server Error\r\n"
                f"Content-Length: {len(body)}\r\n"
                "Content-Type: text/html\r\n"
                "Connection: close\r\n\r\n"
            ).encode()

            client_socket.sendall(header + body)

        except Exception:
            pass

    finally:
        elapsed = (time.time() - start_time) * 1000

        log(f"Process Time: {elapsed:.2f} ms")

        client_socket.close()


def start_http_server(mode):

    server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)

    server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)

    server.bind((HOST, HTTP_PORT))

    server.listen(5)

    log(f"HTTP SERVER running on {HTTP_PORT} [mode={mode}]")

    while True:

        client_socket, addr = server.accept()

        if mode == "single":
            handle_http_client(client_socket, addr)

        else:
            thread = threading.Thread(
                target=handle_http_client,
                args=(client_socket, addr)
            )

            thread.start()


def start_udp_server():

    udp_server = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)

    udp_server.bind((HOST, UDP_PORT))

    log(f"UDP SERVER running on {UDP_PORT}")

    while True:

        data, addr = udp_server.recvfrom(1024)

        log(f"UDP Packet from {addr}")

        udp_server.sendto(data, addr)


if __name__ == "__main__":

    parser = argparse.ArgumentParser(description="HTTP Web Server")

    parser.add_argument(
        "--mode",
        choices=["single", "threaded"],
        default="threaded",
        help="Connection handling mode: single or threaded (default: threaded)"
    )

    args = parser.parse_args()

    ensure_index_html()

    udp_thread = threading.Thread(
        target=start_udp_server,
        daemon=True
    )

    udp_thread.start()

    start_http_server(args.mode)