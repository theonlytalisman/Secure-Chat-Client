"""
Secure Multi-Client Chat Server
Handles multiple clients, message broadcasting, and encryption
Encryption in transit + Encryption at rest (JSON)
"""

import socket
import threading
import json
import hashlib
from datetime import datetime
from cryptography.fernet import Fernet
import os
import time


class ChatServer:
    def __init__(self, host='127.0.0.1', port=5555):
        self.host = host
        self.port = port
        self.server_socket = None

        self.clients = {}  # {socket: username}
        self.clients_lock = threading.Lock()

        self.users_file = 'users.json'
        self.messages_file = 'messages.json'

        # One server-wide encryption key
        self.encryption_key = Fernet.generate_key()
        self.cipher = Fernet(self.encryption_key)

        self.load_users()
        self.messages = self.load_messages()

        print(f"[SERVER] Started on {host}:{port}")
        print("[SERVER] Encryption enabled (in transit + at rest)")

    # ---------------- USERS ---------------- #

    def load_users(self):
        if os.path.exists(self.users_file):
            with open(self.users_file, 'r') as f:
                self.users = json.load(f)
        else:
            self.users = {
                'awad': self.hash_password('awad123'),
                'haadi': self.hash_password('haadi456'),
                'sohaib': self.hash_password('sohaib789')
            }
            self.save_users()

    def save_users(self):
        with open(self.users_file, 'w') as f:
            json.dump(self.users, f, indent=4)

    def hash_password(self, password):
        return hashlib.sha256(password.encode()).hexdigest()

    # ---------------- MESSAGES ---------------- #

    def load_messages(self):
        if os.path.exists(self.messages_file):
            with open(self.messages_file, 'r') as f:
                return json.load(f)
        return []

    def save_message(self, message):
        self.messages.append(message)
        with open(self.messages_file, 'w') as f:
            json.dump(self.messages, f, indent=4)

    # ---------------- CRYPTO ---------------- #

    def encrypt_data(self, data):
        return self.cipher.encrypt(json.dumps(data).encode())

    def decrypt_data(self, encrypted):
        return json.loads(self.cipher.decrypt(encrypted).decode())

    # ---------------- SERVER ---------------- #

    def start(self):
        self.server_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self.server_socket.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        self.server_socket.bind((self.host, self.port))
        self.server_socket.listen(5)

        print("[SERVER] Listening for connections...")

        while True:
            client_socket, address = self.server_socket.accept()
            print(f"[SERVER] Connection from {address}")

            threading.Thread(
                target=self.handle_client,
                args=(client_socket,),
                daemon=True
            ).start()

    def handle_client(self, client_socket):
        username = None

        try:
            # Send encryption key
            client_socket.send(self.encryption_key)

            encrypted_auth = client_socket.recv(4096)
            auth_data = self.decrypt_data(encrypted_auth)

            if auth_data['type'] == 'login':
                username = auth_data['username']
                password = auth_data['password']

                if username in self.users and self.users[username] == self.hash_password(password):
                    with self.clients_lock:
                        self.clients[client_socket] = username

                    # 🔓 DECRYPT HISTORY BEFORE SENDING
                    decrypted_history = []
                    for msg in self.messages[-50:]:
                        temp = msg.copy()
                        if msg['type'] in ['message', 'private_message']:
                            temp['message'] = self.cipher.decrypt(
                                msg['message'].encode()
                            ).decode()
                        decrypted_history.append(temp)

                    response = {
                        'status': 'success',
                        'history': decrypted_history
                    }
                else:
                    response = {'status': 'error', 'message': 'Invalid credentials'}

                client_socket.send(self.encrypt_data(response))

            else:
                client_socket.close()
                return

            self.broadcast_user_list()

            # ---------------- MESSAGE LOOP ---------------- #
            while True:
                encrypted = client_socket.recv(4096)
                if not encrypted:
                    break

                data = self.decrypt_data(encrypted)

                if data['type'] == 'message':
                    self.handle_message(username, data['message'])

                elif data['type'] == 'private_message':
                    self.handle_private_message(username, data)

                elif data['type'] == 'typing':
                    self.broadcast({
                        'type': 'typing',
                        'username': username
                    }, exclude=client_socket)

        finally:
            with self.clients_lock:
                if client_socket in self.clients:
                    del self.clients[client_socket]

            self.broadcast_user_list()
            client_socket.close()
            print(f"[SERVER] {username} disconnected")

    # ---------------- HANDLERS ---------------- #

    def handle_message(self, sender, message):
        timestamp = datetime.now().strftime('%Y-%m-%d %H:%M:%S')

        # 🔐 ENCRYPT BEFORE SAVING
        encrypted_message = self.cipher.encrypt(message.encode()).decode()

        self.save_message({
            'type': 'message',
            'sender': sender,
            'message': encrypted_message,
            'timestamp': timestamp
        })

        # Send plaintext to clients (encrypted in transit)
        self.broadcast({
            'type': 'message',
            'sender': sender,
            'message': message,
            'timestamp': timestamp
        })

        print(f"[MESSAGE] {sender}: {message}")

    def handle_private_message(self, sender, data):
        recipient = data['recipient']
        message = data['message']
        timestamp = datetime.now().strftime('%Y-%m-%d %H:%M:%S')

        encrypted_message = self.cipher.encrypt(message.encode()).decode()

        self.save_message({
            'type': 'private_message',
            'sender': sender,
            'recipient': recipient,
            'message': encrypted_message,
            'timestamp': timestamp
        })

        payload = self.encrypt_data({
            'type': 'private_message',
            'sender': sender,
            'recipient': recipient,
            'message': message,
            'timestamp': timestamp
        })

        with self.clients_lock:
            for sock, user in self.clients.items():
                if user == recipient or user == sender:
                    sock.send(payload)

        print(f"[PRIVATE] {sender} -> {recipient}: {message}")

    # ---------------- BROADCAST ---------------- #

    def broadcast(self, data, exclude=None):
        encrypted = self.encrypt_data(data)
        with self.clients_lock:
            for sock in list(self.clients.keys()):
                if sock != exclude:
                    try:
                        sock.send(encrypted)
                    except:
                        del self.clients[sock]

    def broadcast_user_list(self):
        with self.clients_lock:
            users = list(self.clients.values())

        self.broadcast({
            'type': 'user_list',
            'users': users
        })


if __name__ == "__main__":
    server = ChatServer()
    try:
        server.start()
    except KeyboardInterrupt:
        print("\n[SERVER] Shutting down...")
