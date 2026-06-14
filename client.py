import socket
import time
import threading
import csv
import statistics

PROXY_HOST = "127.0.0.1"
PROXY_PORT = 8080

UDP_PROXY_PORT = 9090


def tcp_test():

    client = socket.socket(socket.AF_INET, socket.SOCK_STREAM)

    client.connect((PROXY_HOST, PROXY_PORT))

    request = (
        "GET /index.html HTTP/1.1\r\n"
        "Host: localhost\r\n"
        "Connection: close\r\n\r\n"
    )

    client.sendall(request.encode())

    response = b""

    while True:

        data = client.recv(4096)

        if not data:
            break

        response += data

    print(response.decode(errors="ignore"))

    client.close()


def udp_qos_test():

    client = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)

    client.settimeout(1)

    rtts = []

    packet_sent = 10
    packet_received = 0

    total_bytes = 0

    csv_file = open("qos_result.csv", "w", newline="")

    writer = csv.writer(csv_file)

    writer.writerow(["Packet", "RTT(ms)"])

    start_total = time.time()

    for i in range(packet_sent):

        send_time = time.time()

        message = f"Ping {i} timestamp={send_time:.6f}"

        try:

            client.sendto(
                message.encode(),
                (PROXY_HOST, UDP_PROXY_PORT)
            )

            data, _ = client.recvfrom(1024)

            recv_time = time.time()

            rtt = (recv_time - send_time) * 1000

            rtts.append(rtt)

            packet_received += 1

            total_bytes += len(data)

            writer.writerow([i, round(rtt, 2)])

            print(f"Packet {i} RTT = {rtt:.2f} ms")

        except socket.timeout:

            writer.writerow([i, "TIMEOUT"])

            print(f"Packet {i} Timeout")

        time.sleep(0.5)

    end_total = time.time()

    csv_file.close()

    throughput = total_bytes / (end_total - start_total)

    packet_loss = (
        (packet_sent - packet_received)
        / packet_sent
    ) * 100

    jitter = 0

    if len(rtts) > 1:

        diffs = []

        for i in range(1, len(rtts)):
            diffs.append(abs(rtts[i] - rtts[i - 1]))

        jitter = statistics.mean(diffs)

    print("\n===== QoS RESULT =====")

    print(f"Min RTT      : {min(rtts):.2f} ms")
    print(f"Avg RTT      : {statistics.mean(rtts):.2f} ms")
    print(f"Max RTT      : {max(rtts):.2f} ms")

    print(f"Throughput   : {throughput:.2f} Bps")

    print(f"Packet Loss  : {packet_loss:.2f}%")

    print(f"Jitter       : {jitter:.2f} ms")

    print("CSV saved -> qos_result.csv")


def multi_client_test():

    threads = []

    for i in range(5):

        t = threading.Thread(target=tcp_test)

        t.start()

        threads.append(t)

    for t in threads:
        t.join()


if __name__ == "__main__":

    while True:

        print("\n=== MENU ===")
        print("1. TCP Test")
        print("2. UDP QoS Test")
        print("3. Multi Client")
        print("4. Exit")

        choice = input("Choose: ")

        if choice == "1":
            tcp_test()

        elif choice == "2":
            udp_qos_test()

        elif choice == "3":
            multi_client_test()

        elif choice == "4":
            break