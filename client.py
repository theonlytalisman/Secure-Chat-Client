"""
Secure Chat Client with GUI and Improvements
All communications encrypted including usernames and messages
"""

import socket
import threading
import json
import tkinter as tk
from tkinter import scrolledtext, messagebox
from datetime import datetime
from cryptography.fernet import Fernet
import time

class ChatClient:
    def __init__(self):
        self.client_socket = None
        self.cipher = None
        self.username = None
        self.running = False
        self.message_count = 0
        self.last_typing_time = 0
        
        # Create main window
        self.root = tk.Tk()
        self.root.title("Secure Chat Client - Full Encryption")
        self.root.geometry("900x600")
        self.root.protocol("WM_DELETE_WINDOW", self.on_closing)
        
        # Show login screen first
        self.show_login_screen()
    
    def encrypt_data(self, data):
        """Encrypt data (dict) and return encrypted bytes"""
        json_str = json.dumps(data)
        return self.cipher.encrypt(json_str.encode())
    
    def decrypt_data(self, encrypted_data):
        """Decrypt bytes and return dict"""
        decrypted = self.cipher.decrypt(encrypted_data)
        return json.loads(decrypted.decode())
    
    def show_login_screen(self):
        """Display login/register screen"""
        self.login_frame = tk.Frame(self.root, bg='#2c3e50')
        self.login_frame.pack(fill=tk.BOTH, expand=True)
        
        # Title
        title_label = tk.Label(
            self.login_frame,
            text="🔒 Secure Chat",
            font=('Arial', 28, 'bold'),
            bg='#2c3e50',
            fg='white'
        )
        title_label.pack(pady=30)
        
        # Subtitle
        subtitle_label = tk.Label(
            self.login_frame,
            text="Full Encryption - Usernames & Messages",
            font=('Arial', 12),
            bg='#2c3e50',
            fg='#95a5a6'
        )
        subtitle_label.pack(pady=5)
        
        # Login container
        login_container = tk.Frame(self.login_frame, bg='white', padx=40, pady=40)
        login_container.pack()
        
        # Server settings
        tk.Label(login_container, text="Server:", font=('Arial', 10), bg='white').grid(row=0, column=0, sticky='w', pady=5)
        self.server_entry = tk.Entry(login_container, font=('Arial', 10), width=30)
        self.server_entry.insert(0, "127.0.0.1")
        self.server_entry.grid(row=0, column=1, pady=5)
        
        tk.Label(login_container, text="Port:", font=('Arial', 10), bg='white').grid(row=1, column=0, sticky='w', pady=5)
        self.port_entry = tk.Entry(login_container, font=('Arial', 10), width=30)
        self.port_entry.insert(0, "5555")
        self.port_entry.grid(row=1, column=1, pady=5)
        
        # Username (will be encrypted)
        tk.Label(login_container, text="Username:", font=('Arial', 10), bg='white').grid(row=2, column=0, sticky='w', pady=5)
        self.username_entry = tk.Entry(login_container, font=('Arial', 10), width=30)
        self.username_entry.grid(row=2, column=1, pady=5)
        
        # Password (will be encrypted)
        tk.Label(login_container, text="Password:", font=('Arial', 10), bg='white').grid(row=3, column=0, sticky='w', pady=5)
        self.password_entry = tk.Entry(login_container, font=('Arial', 10), width=30, show='*')
        self.password_entry.grid(row=3, column=1, pady=5)
        
        # Buttons
        button_frame = tk.Frame(login_container, bg='white')
        button_frame.grid(row=4, column=0, columnspan=2, pady=20)
        
        login_btn = tk.Button(
            button_frame,
            text="Login",
            font=('Arial', 12, 'bold'),
            bg='#3498db',
            fg='white',
            width=12,
            command=self.login
        )
        login_btn.pack(side=tk.LEFT, padx=5)
        
        register_btn = tk.Button(
            button_frame,
            text="Register",
            font=('Arial', 12, 'bold'),
            bg='#2ecc71',
            fg='white',
            width=12,
            command=self.register
        )
        register_btn.pack(side=tk.LEFT, padx=5)
        
        # Demo accounts info
        info_frame = tk.Frame(login_container, bg='#ecf0f1', padx=10, pady=10)
        info_frame.grid(row=5, column=0, columnspan=2, pady=10, sticky='ew')
        tk.Label(
            info_frame,
            text="Demo accounts:\nawad/awad123 | haadi/haadi456 | sohaib/sohaib789\n\n🔐 All credentials encrypted during transmission",
            font=('Arial', 8),
            bg='#ecf0f1',
            fg='#7f8c8d',
            justify=tk.CENTER
        ).pack()
        
        # Bind Enter key
        self.password_entry.bind('<Return>', lambda e: self.login())
    
    def connect_to_server(self):
        """Establish connection to server"""
        try:
            host = self.server_entry.get()
            port = int(self.port_entry.get())
            
            self.client_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            self.client_socket.settimeout(10)
            self.client_socket.connect((host, port))
            self.client_socket.settimeout(None)
            
            # Receive encryption key from server
            encryption_key = self.client_socket.recv(1024)
            self.cipher = Fernet(encryption_key)
            
            print(f"[CLIENT] Connected to server, encryption key received")
            return True
        except Exception as e:
            messagebox.showerror("Connection Error", f"Could not connect to server:\n{e}")
            return False
    
    def login(self):
        """Handle login - encrypts both username and password"""
        username = self.username_entry.get().strip()
        password = self.password_entry.get().strip()
        
        if not username or not password:
            messagebox.showwarning("Input Error", "Please enter username and password")
            return
        
        if not self.connect_to_server():
            return
        
        # Create auth data with username and password (both will be encrypted)
        auth_data = {
            'type': 'login',
            'username': username,  # Will be encrypted
            'password': password   # Will be encrypted
        }
        
        try:
            # Encrypt entire auth data (username AND password)
            encrypted_data = self.encrypt_data(auth_data)
            self.client_socket.send(encrypted_data)
            
            print(f"[CLIENT] Sent encrypted login request for user: {username}")
            
            # Wait for encrypted response
            response_data = self.client_socket.recv(4096)
            response = self.decrypt_data(response_data)
            
            if response['status'] == 'success':
                self.username = username
                self.show_chat_screen()
                
                # Load message history (already decrypted)
                if 'history' in response:
                    for msg in response['history']:
                        self.display_message(msg)
                
                # Start receiving encrypted messages
                self.running = True
                receive_thread = threading.Thread(target=self.receive_messages)
                receive_thread.daemon = True
                receive_thread.start()
                
                print(f"[CLIENT] {username} logged in successfully")
            else:
                messagebox.showerror("Login Failed", response['message'])
                self.client_socket.close()
        except Exception as e:
            messagebox.showerror("Login Error", f"Login failed: {e}")
            if self.client_socket:
                self.client_socket.close()
    
    def register(self):
        """Handle registration - encrypts both username and password"""
        username = self.username_entry.get().strip()
        password = self.password_entry.get().strip()
        
        if not username or not password:
            messagebox.showwarning("Input Error", "Please enter username and password")
            return
        
        if not self.connect_to_server():
            return
        
        # Create auth data (both username and password will be encrypted)
        auth_data = {
            'type': 'register',
            'username': username,  # Will be encrypted
            'password': password   # Will be encrypted
        }
        
        try:
            # Encrypt entire auth data (username AND password)
            encrypted_data = self.encrypt_data(auth_data)
            self.client_socket.send(encrypted_data)
            
            print(f"[CLIENT] Sent encrypted registration request for user: {username}")
            
            # Wait for encrypted response
            response_data = self.client_socket.recv(4096)
            response = self.decrypt_data(response_data)
            
            if response['status'] == 'success':
                messagebox.showinfo("Success", "Registration successful! Please login.")
            else:
                messagebox.showerror("Registration Failed", response['message'])
        except Exception as e:
            messagebox.showerror("Registration Error", f"Registration failed: {e}")
        finally:
            if self.client_socket:
                self.client_socket.close()
    
    def show_chat_screen(self):
        """Display main chat interface"""
        # Remove login screen
        self.login_frame.destroy()
        
        # Main container
        main_frame = tk.Frame(self.root)
        main_frame.pack(fill=tk.BOTH, expand=True)
        
        # Header
        header_frame = tk.Frame(main_frame, bg='#3498db', height=60)
        header_frame.pack(fill=tk.X)
        header_frame.pack_propagate(False)
        
        # Left side - title
        tk.Label(
            header_frame,
            text=f"🔒 Secure Chat - Connected as: {self.username}",
            font=('Arial', 14, 'bold'),
            bg='#3498db',
            fg='white'
        ).pack(side=tk.LEFT, padx=20, pady=15)
        
        # Right side - buttons and counter
        button_container = tk.Frame(header_frame, bg='#3498db')
        button_container.pack(side=tk.RIGHT, padx=20, pady=15)
        
        # Message counter
        self.message_counter_label = tk.Label(
            button_container,
            text="Messages: 0",
            font=('Arial', 11),
            bg='#3498db',
            fg='white'
        )
        self.message_counter_label.pack(side=tk.LEFT, padx=10)
        
        # Clear chat button
        clear_btn = tk.Button(
            button_container,
            text="🗑️ Clear",
            font=('Arial', 10),
            bg='#e74c3c',
            fg='white',
            command=self.clear_chat
        )
        clear_btn.pack(side=tk.LEFT)
        
        # Content area
        content_frame = tk.Frame(main_frame)
        content_frame.pack(fill=tk.BOTH, expand=True)
        
        # Left sidebar - Online users
        sidebar_frame = tk.Frame(content_frame, bg='#ecf0f1', width=200)
        sidebar_frame.pack(side=tk.LEFT, fill=tk.Y)
        sidebar_frame.pack_propagate(False)
        
        tk.Label(
            sidebar_frame,
            text="👥 Online Users",
            font=('Arial', 12, 'bold'),
            bg='#ecf0f1',
            fg='#2c3e50'
        ).pack(pady=10)
        
        self.users_listbox = tk.Listbox(
            sidebar_frame,
            font=('Arial', 10),
            bg='white',
            selectmode=tk.SINGLE
        )
        self.users_listbox.pack(fill=tk.BOTH, expand=True, padx=10, pady=5)
        
        # Typing indicator
        self.typing_label = tk.Label(
            sidebar_frame,
            text="",
            font=('Arial', 9, 'italic'),
            bg='#ecf0f1',
            fg='#7f8c8d'
        )
        self.typing_label.pack(pady=5)
        
        # Info labels
        info_frame = tk.Frame(sidebar_frame, bg='#2ecc71', padx=10, pady=10)
        info_frame.pack(fill=tk.X, padx=10, pady=10)
        tk.Label(
            info_frame,
            text="🔒 Full Encryption\nUsernames & Messages\nAll Encrypted",
            font=('Arial', 8),
            bg='#2ecc71',
            fg='white',
            justify=tk.LEFT
        ).pack()
        
        tip_frame = tk.Frame(sidebar_frame, bg='#f39c12', padx=10, pady=10)
        tip_frame.pack(fill=tk.X, padx=10, pady=5)
        tk.Label(
            tip_frame,
            text="💡 Tip\nUse @username for\nprivate messages",
            font=('Arial', 8),
            bg='#f39c12',
            fg='white',
            justify=tk.LEFT
        ).pack()
        
        # Right side - Chat area
        chat_frame = tk.Frame(content_frame)
        chat_frame.pack(side=tk.RIGHT, fill=tk.BOTH, expand=True)
        
        # Messages display
        self.messages_text = scrolledtext.ScrolledText(
            chat_frame,
            font=('Arial', 10),
            wrap=tk.WORD,
            state=tk.DISABLED,
            bg='#ffffff'
        )
        self.messages_text.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        # Configure text tags for styling
        self.messages_text.tag_config('system', foreground='gray', justify='center')
        self.messages_text.tag_config('timestamp', foreground='#95a5a6', font=('Arial', 8))
        self.messages_text.tag_config('private', foreground='#9b59b6', font=('Arial', 10, 'bold'))
        
        # Auto-scroll checkbox
        scroll_frame = tk.Frame(chat_frame, bg='white')
        scroll_frame.pack(fill=tk.X, padx=10)
        
        self.auto_scroll_var = tk.BooleanVar(value=True)
        auto_scroll_check = tk.Checkbutton(
            scroll_frame,
            text="Auto-scroll to new messages",
            variable=self.auto_scroll_var,
            font=('Arial', 9),
            bg='white'
        )
        auto_scroll_check.pack(side=tk.LEFT)
        
        # Message input area
        input_frame = tk.Frame(chat_frame, bg='white')
        input_frame.pack(fill=tk.X, padx=10, pady=10)
        
        self.message_entry = tk.Entry(
            input_frame,
            font=('Arial', 11),
            bg='#ecf0f1'
        )
        self.message_entry.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=(0, 10))
        self.message_entry.bind('<Return>', lambda e: self.send_message())
        self.message_entry.bind('<KeyRelease>', self.update_char_counter)
        self.message_entry.bind('<KeyPress>', self.on_typing)
        
        # Character counter
        self.char_counter_label = tk.Label(
            input_frame,
            text="0/500",
            font=('Arial', 9),
            bg='white',
            fg='#7f8c8d'
        )
        self.char_counter_label.pack(side=tk.RIGHT, padx=5)
        
        send_btn = tk.Button(
            input_frame,
            text="📤 Send",
            font=('Arial', 11, 'bold'),
            bg='#3498db',
            fg='white',
            width=10,
            command=self.send_message
        )
        send_btn.pack(side=tk.RIGHT)
        
        # Status label
        self.status_label = tk.Label(
            self.root,
            text="",
            font=('Arial', 9),
            bg='#ecf0f1',
            fg='#27ae60'
        )
        self.status_label.pack(side=tk.BOTTOM, pady=2)
    
    def receive_messages(self):
        """Receive encrypted messages from server"""
        print(f"[CLIENT] {self.username} - Starting encrypted message receiver thread")
        while self.running:
            try:
                encrypted_data = self.client_socket.recv(4096)
                if not encrypted_data:
                    print(f"[CLIENT] {self.username} - No data received, connection closed")
                    break
                
                # Decrypt message data
                data = self.decrypt_data(encrypted_data)
                print(f"[CLIENT] {self.username} - Received encrypted: {data['type']}")
                
                if data['type'] == 'user_list':
                    self.root.after(0, self.update_user_list, data['users'])
                elif data['type'] == 'typing':
                    self.root.after(0, self.show_typing_indicator, data['username'])
                else:
                    self.root.after(0, self.display_message, data)
                    # Play notification sound for received messages
                    if data['type'] in ['message', 'private_message']:
                        if data.get('sender') != self.username:
                            self.play_notification()
                    
            except Exception as e:
                if self.running:
                    print(f"[CLIENT] {self.username} - Error receiving message: {e}")
                break
        
        print(f"[CLIENT] {self.username} - Receiver thread stopped")
    
    def send_message(self):
        """Send encrypted message to server"""
        message = self.message_entry.get().strip()
        if not message:
            return
        
        # Check for private message format
        if message.startswith('@'):
            parts = message.split(' ', 1)
            if len(parts) == 2:
                recipient = parts[0][1:]  # Remove @
                msg_content = parts[1]
                
                data = {
                    'type': 'private_message',
                    'recipient': recipient,
                    'message': msg_content
                }
            else:
                messagebox.showwarning("Format Error", "Private message format: @username message")
                return
        else:
            data = {
                'type': 'message',
                'message': message
            }
        
        try:
            # Encrypt entire message data
            encrypted_data = self.encrypt_data(data)
            self.client_socket.send(encrypted_data)
            self.message_entry.delete(0, tk.END)
            
            # Update message counter
            self.message_count += 1
            self.message_counter_label.config(text=f"Messages: {self.message_count}")
            
            # Show status
            self.show_status("Message sent (encrypted) ✓")
            
            print(f"[CLIENT] Sent encrypted message")
            
        except Exception as e:
            messagebox.showerror("Error", f"Failed to send message: {e}")
    
    def on_typing(self, event=None):
        """Send encrypted typing indicator"""
        current_time = time.time()
        if current_time - self.last_typing_time > 2:
            self.last_typing_time = current_time
            data = {'type': 'typing'}
            try:
                encrypted_data = self.encrypt_data(data)
                self.client_socket.send(encrypted_data)
            except:
                pass
    
    def update_char_counter(self, event=None):
        """Update character counter"""
        current_length = len(self.message_entry.get())
        max_length = 500
        
        self.char_counter_label.config(text=f"{current_length}/{max_length}")
        
        if current_length > 450:
            self.char_counter_label.config(fg='#e74c3c')
        elif current_length > 400:
            self.char_counter_label.config(fg='#f39c12')
        else:
            self.char_counter_label.config(fg='#7f8c8d')
    
    def format_timestamp(self, timestamp_str):
        """Format timestamp to be more readable"""
        try:
            ts = datetime.strptime(timestamp_str, '%Y-%m-%d %H:%M:%S')
            now = datetime.now()
            
            if ts.date() == now.date():
                return ts.strftime('%I:%M %p')
            elif (now - ts).days == 1:
                return f"Yesterday {ts.strftime('%I:%M %p')}"
            else:
                return ts.strftime('%b %d, %I:%M %p')
        except:
            return timestamp_str
    
    def get_user_color(self, username):
        """Generate consistent color for each username"""
        colors = [
            '#e74c3c', '#3498db', '#2ecc71', '#f39c12',
            '#9b59b6', '#1abc9c', '#e67e22', '#34495e',
        ]
        color_index = hash(username) % len(colors)
        return colors[color_index]
    
    def display_message(self, data):
        """Display message in chat window (already decrypted)"""
        self.messages_text.config(state=tk.NORMAL)
        
        if data['type'] == 'system':
            self.messages_text.insert(tk.END, f"\n{data['message']}\n", 'system')
        
        elif data['type'] == 'message':
            sender = data['sender']
            message = data['message']
            timestamp = data.get('timestamp', '')
            
            color = self.get_user_color(sender)
            tag_name = f'user_{sender}'
            
            if tag_name not in self.messages_text.tag_names():
                self.messages_text.tag_config(tag_name, foreground=color, font=('Arial', 10, 'bold'))
            
            formatted_time = self.format_timestamp(timestamp)
            
            self.messages_text.insert(tk.END, f"\n{sender}", tag_name)
            self.messages_text.insert(tk.END, f" [{formatted_time}]\n", 'timestamp')
            self.messages_text.insert(tk.END, f"{message}\n")
        
        elif data['type'] == 'private_message':
            sender = data['sender']
            recipient = data['recipient']
            message = data['message']
            timestamp = data.get('timestamp', '')
            
            formatted_time = self.format_timestamp(timestamp)
            
            if sender == self.username:
                self.messages_text.insert(tk.END, f"\n[Private to {recipient}]", 'private')
            else:
                self.messages_text.insert(tk.END, f"\n[Private from {sender}]", 'private')
            
            self.messages_text.insert(tk.END, f" [{formatted_time}]\n", 'timestamp')
            self.messages_text.insert(tk.END, f"{message}\n")
        
        self.messages_text.config(state=tk.DISABLED)
        
        if self.auto_scroll_var.get():
            self.messages_text.see(tk.END)
    
    def update_user_list(self, users):
        """Update online users list (already decrypted)"""
        print(f"[CLIENT] {self.username} - Updating user list: {users}")
        self.users_listbox.delete(0, tk.END)
        
        self.users_listbox.insert(tk.END, "━━━ ONLINE ━━━")
        
        for user in users:
            if user == self.username:
                self.users_listbox.insert(tk.END, f"  🟢 {user} (You)")
            else:
                self.users_listbox.insert(tk.END, f"  🟢 {user}")
    
    def show_typing_indicator(self, username):
        """Show typing indicator"""
        self.typing_label.config(text=f"{username} is typing...")
        self.root.after(2000, lambda: self.typing_label.config(text=""))
    
    def show_status(self, text):
        """Show temporary status message"""
        self.status_label.config(text=text)
        self.root.after(2000, lambda: self.status_label.config(text=""))
    
    def clear_chat(self):
        """Clear chat display"""
        response = messagebox.askyesno(
            "Clear Chat",
            "Are you sure you want to clear the chat display?\n(Messages will still be saved on server)"
        )
        if response:
            self.messages_text.config(state=tk.NORMAL)
            self.messages_text.delete(1.0, tk.END)
            self.messages_text.config(state=tk.DISABLED)
            self.show_status("Chat cleared")
    
    def play_notification(self):
        """Cross-platform notification sound"""
        try:
            print('\a')
        except:
            pass
    
    def on_closing(self):
        """Handle window closing"""
        print(f"[CLIENT] {self.username} - Closing application")
        self.running = False
        if self.client_socket:
            try:
                self.client_socket.close()
            except:
                pass
        self.root.destroy()
    
    def run(self):
        """Start the client application"""
        self.root.mainloop()

if __name__ == "__main__":
    client = ChatClient()
    client.run()