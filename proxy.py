import socket
import threading
import time
import argparse

HOST = "127.0.0.1"

PROXY_PORT = 8080

SERVER_HOST = "127.0.0.1"
SERVER_PORT = 8000

UDP_SERVER_PORT = 9000

cache = {}

cache_lock = threading.Lock()


def log(msg):
    print(f"[{threading.current_thread().name}] {msg}")


def handle_client(client_socket, addr):

    start_time = time.time()

    try:

        request = client_socket.recv(4096)

        if not request:
            return

        request_text = request.decode(errors="ignore")

        first_line = request_text.splitlines()[0]

        log(f"Request from {addr} -> {first_line}")

        path = first_line.split()[1]

        with cache_lock:

            if path in cache:

                log(f"CACHE HIT -> {path}")

                client_socket.sendall(cache[path])

                return

        log(f"CACHE MISS -> {path}")

        time.sleep(1)

        server_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)

        server_socket.settimeout(3)

        try:

            server_socket.connect((SERVER_HOST, SERVER_PORT))

            server_socket.sendall(request)

            response = b""

            while True:

                data = server_socket.recv(4096)

                if not data:
                    break

                response += data

            with cache_lock:
                cache[path] = response

            client_socket.sendall(response)

        except socket.timeout:

            body = b"<h1>504 Gateway Timeout</h1>"

            header = (
                "HTTP/1.1 504 Gateway Timeout\r\n"
                f"Content-Length: {len(body)}\r\n"
                "Content-Type: text/html\r\n\r\n"
            ).encode()

            client_socket.sendall(header + body)

            log("504 Gateway Timeout")

        except ConnectionRefusedError:

            body = b"<h1>502 Bad Gateway</h1><p>Cannot connect to upstream server.</p>"

            header = (
                "HTTP/1.1 502 Bad Gateway\r\n"
                f"Content-Length: {len(body)}\r\n"
                "Content-Type: text/html\r\n\r\n"
            ).encode()

            client_socket.sendall(header + body)

            log("502 Bad Gateway")

        finally:
            server_socket.close()

    except Exception as e:
        log(f"ERROR: {e}")

    finally:

        elapsed = (time.time() - start_time) * 1000

        log(f"Response Time: {elapsed:.2f} ms")

        client_socket.close()


def start_tcp_proxy(mode):

    proxy = socket.socket(socket.AF_INET, socket.SOCK_STREAM)

    proxy.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)

    proxy.bind((HOST, PROXY_PORT))

    proxy.listen(10)

    log(f"TCP Proxy running on {PROXY_PORT} [mode={mode}]")

    while True:

        client_socket, addr = proxy.accept()

        if mode == "single":

            handle_client(client_socket, addr)

        else:

            thread = threading.Thread(
                target=handle_client,
                args=(client_socket, addr)
            )

            thread.start()


def start_udp_proxy():

    udp_proxy = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)

    udp_proxy.bind((HOST, 9090))

    log("UDP Proxy running on 9090")

    while True:

        data, addr = udp_proxy.recvfrom(1024)

        server_socket = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)

        server_socket.settimeout(2)

        try:

            server_socket.sendto(data, (SERVER_HOST, UDP_SERVER_PORT))

            response, _ = server_socket.recvfrom(1024)

            udp_proxy.sendto(response, addr)

        except socket.timeout:

            log(f"UDP upstream timeout for {addr}")

        finally:

            server_socket.close()


if __name__ == "__main__":

    parser = argparse.ArgumentParser(description="HTTP Proxy Server")

    parser.add_argument(
        "--mode",
        choices=["single", "threaded"],
        default="threaded",
        help="Connection handling mode: single or threaded (default: threaded)"
    )

    args = parser.parse_args()

    udp_thread = threading.Thread(
        target=start_udp_proxy,
        daemon=True
    )

    udp_thread.start()

    start_tcp_proxy(args.mode)