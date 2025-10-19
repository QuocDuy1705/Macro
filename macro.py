import tkinter as tk
from pynput import keyboard
from pynput.keyboard import Key, Controller
import threading
import time
import json
import os

class MacroApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Auto Key Press Macro")
        self.root.geometry("550x450")
        self.root.resizable(False, False)
        
        # Đường dẫn file config
        self.config_file = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'macro_config.json')
        
        # Khởi tạo keyboard controller
        self.keyboard_controller = Controller()
        
        # Trạng thái các phím
        self.key_states = {
            'e': False,
            'f': False,
            'y': False
        }
        
        # Threads cho mỗi phím
        self.threads = {
            'e': None,
            'f': None,
            'y': None
        }
        
        # Tốc độ nhấn phím riêng cho mỗi phím (giây giữa mỗi lần nhấn)
        self.press_delays = {
            'e': 0.05,
            'f': 0.05,
            'y': 0.05
        }
        
        # Thời gian cần giữ phím để kích hoạt spam (giây)
        self.hold_threshold = 0.3
        
        # Tải cài đặt đã lưu
        self.load_settings()
        
        # Timer để kiểm tra phím có được giữ không
        self.hold_timers = {
            'e': None,
            'f': None,
            'y': None
        }
        
        # Cờ để kiểm tra xem đã xử lý sự kiện nhấn phím chưa
        self.key_pressed = {
            'e': False,
            'f': False,
            'y': False
        }
        
        # Trạng thái bật/tắt macro
        self.macro_enabled = True
        
        # Tạo GUI
        self.create_widgets()
        
        # Bắt đầu lắng nghe phím
        self.listener = keyboard.Listener(
            on_press=self.on_press,
            on_release=self.on_release
        )
        self.listener.start()
    
    def load_settings(self):
        """Tải cài đặt đã lưu từ file JSON"""
        try:
            if os.path.exists(self.config_file):
                with open(self.config_file, 'r') as f:
                    config = json.load(f)
                    # Tải tốc độ nhấn cho mỗi phím
                    if 'press_delays' in config:
                        for key in ['e', 'f', 'y']:
                            if key in config['press_delays']:
                                self.press_delays[key] = config['press_delays'][key]
                    # Tải thời gian giữ phím
                    if 'hold_threshold' in config:
                        self.hold_threshold = config['hold_threshold']
        except Exception as e:
            print(f"Lỗi khi tải cài đặt: {e}")
    
    def save_settings(self):
        """Lưu cài đặt vào file JSON"""
        try:
            config = {
                'press_delays': self.press_delays,
                'hold_threshold': self.hold_threshold
            }
            with open(self.config_file, 'w') as f:
                json.dump(config, f, indent=4)
        except Exception as e:
            print(f"Lỗi khi lưu cài đặt: {e}")
        
    def create_widgets(self):
        # Tiêu đề
        title_label = tk.Label(
            self.root,
            text="Auto Key Press Macro",
            font=("Arial", 16, "bold"),
            pady=15
        )
        title_label.pack()
        
        # Hướng dẫn
        instructions = tk.Label(
            self.root,
            text="Giữ phím E, F, hoặc Y để tự động nhấn liên tục\nNhấn phím / để bật/tắt macro",
            font=("Arial", 9),
            pady=8
        )
        instructions.pack()
        
        # Trạng thái macro
        self.macro_status_label = tk.Label(
            self.root,
            text="MACRO: ENABLED",
            font=("Arial", 12, "bold"),
            fg="green",
            pady=8
        )
        self.macro_status_label.pack()
        
        # Frame cho trạng thái và cài đặt tốc độ
        main_frame = tk.Frame(self.root, pady=10)
        main_frame.pack()
        
        # Tiêu đề cột
        header_frame = tk.Frame(main_frame)
        header_frame.pack()
        
        tk.Label(header_frame, text="Phím", font=("Arial", 10, "bold"), width=8).grid(row=0, column=0, padx=5)
        tk.Label(header_frame, text="Trạng thái", font=("Arial", 10, "bold"), width=12).grid(row=0, column=1, padx=5)
        tk.Label(header_frame, text="Tốc độ (ms)", font=("Arial", 10, "bold"), width=12).grid(row=0, column=2, padx=5)
        tk.Label(header_frame, text="", font=("Arial", 10, "bold"), width=8).grid(row=0, column=3, padx=5)
        
        # Trạng thái và cài đặt cho từng phím
        self.status_labels = {}
        self.speed_vars = {}
        
        for idx, key in enumerate(['E', 'F', 'Y'], start=1):
            key_lower = key.lower()
            frame = tk.Frame(main_frame)
            frame.pack(pady=5)
            
            # Tên phím
            label = tk.Label(
                frame,
                text=f"{key}",
                font=("Arial", 11, "bold"),
                width=8
            )
            label.grid(row=0, column=0, padx=5)
            
            # Trạng thái
            status = tk.Label(
                frame,
                text="INACTIVE",
                font=("Arial", 10, "bold"),
                fg="red",
                width=12
            )
            status.grid(row=0, column=1, padx=5)
            self.status_labels[key_lower] = status
            
            # Ô nhập tốc độ - sử dụng giá trị đã lưu
            speed_var = tk.StringVar(value=str(int(self.press_delays[key_lower] * 1000)))
            speed_entry = tk.Entry(
                frame,
                textvariable=speed_var,
                font=("Arial", 10),
                width=12,
                justify='center'
            )
            speed_entry.grid(row=0, column=2, padx=5)
            speed_entry.bind('<Return>', lambda e, k=key_lower: self.update_speed(k))
            self.speed_vars[key_lower] = speed_var
            
            # Nút cập nhật
            speed_button = tk.Button(
                frame,
                text="Cập nhật",
                font=("Arial", 9),
                width=8,
                command=lambda k=key_lower: self.update_speed(k)
            )
            speed_button.grid(row=0, column=3, padx=5)
        
        # Cài đặt thời gian giữ phím
        hold_frame = tk.Frame(self.root, pady=15)
        hold_frame.pack()
        
        hold_label = tk.Label(
            hold_frame,
            text="Thời gian giữ để kích hoạt (ms):",
            font=("Arial", 10)
        )
        hold_label.pack(side=tk.LEFT, padx=5)
        
        # Sử dụng giá trị đã lưu
        self.hold_var = tk.StringVar(value=str(int(self.hold_threshold * 1000)))
        hold_entry = tk.Entry(
            hold_frame,
            textvariable=self.hold_var,
            font=("Arial", 10),
            width=10,
            justify='center'
        )
        hold_entry.pack(side=tk.LEFT, padx=5)
        hold_entry.bind('<Return>', lambda e: self.update_hold_threshold())
        
        hold_button = tk.Button(
            hold_frame,
            text="Cập nhật",
            font=("Arial", 9),
            command=self.update_hold_threshold
        )
        hold_button.pack(side=tk.LEFT, padx=5)
    
    def update_hold_threshold(self):
        """Cập nhật thời gian cần giữ phím để kích hoạt spam"""
        try:
            hold_ms = int(self.hold_var.get())
            if hold_ms < 100:
                hold_ms = 100
            elif hold_ms > 2000:
                hold_ms = 2000
            self.hold_threshold = hold_ms / 1000.0
            self.hold_var.set(str(hold_ms))
            # Lưu cài đặt
            self.save_settings()
        except ValueError:
            self.hold_var.set(str(int(self.hold_threshold * 1000)))
        
    def update_speed(self, key):
        """Cập nhật tốc độ nhấn cho một phím cụ thể"""
        try:
            delay_ms = int(self.speed_vars[key].get())
            if delay_ms < 10:
                delay_ms = 10
            elif delay_ms > 1000:
                delay_ms = 1000
            self.press_delays[key] = delay_ms / 1000.0
            self.speed_vars[key].set(str(delay_ms))
            # Lưu cài đặt
            self.save_settings()
        except ValueError:
            self.speed_vars[key].set(str(int(self.press_delays[key] * 1000)))
    
    def auto_press_key(self, key):
        """Tự động nhấn phím liên tục"""
        while self.key_states[key]:
            self.keyboard_controller.press(key)
            self.keyboard_controller.release(key)
            time.sleep(self.press_delays[key])
    
    def toggle_macro(self):
        """Bật/tắt macro"""
        self.macro_enabled = not self.macro_enabled
        
        if self.macro_enabled:
            self.macro_status_label.config(
                text="MACRO: ENABLED",
                fg="green"
            )
        else:
            self.macro_status_label.config(
                text="MACRO: DISABLED",
                fg="red"
            )
            # Dừng tất cả các phím đang hoạt động
            for key in self.key_states:
                if self.key_states[key]:
                    self.key_states[key] = False
                    self.status_labels[key].config(
                        text="INACTIVE",
                        fg="red"
                    )
    
    def start_spam(self, key_char):
        """Bắt đầu spam phím sau khi giữ đủ lâu"""
        if self.macro_enabled and not self.key_states[key_char]:
            self.key_states[key_char] = True
            # Cập nhật giao diện
            self.status_labels[key_char].config(
                text="ACTIVE",
                fg="green"
            )
            # Bắt đầu thread nhấn phím
            self.threads[key_char] = threading.Thread(
                target=self.auto_press_key,
                args=(key_char,),
                daemon=True
            )
            self.threads[key_char].start()
    
    def on_press(self, key):
        """Xử lý khi phím được nhấn"""
        try:
            # Kiểm tra phím / để bật/tắt macro
            if hasattr(key, 'char') and key.char == '/':
                self.toggle_macro()
                return
            
            # Chỉ xử lý phím E, F, Y khi macro được bật
            if self.macro_enabled and hasattr(key, 'char') and key.char in ['e', 'f', 'y']:
                key_char = key.char
                
                # Chỉ tạo timer nếu chưa xử lý lần nhấn này
                if not self.key_pressed[key_char]:
                    self.key_pressed[key_char] = True
                    
                    # Tạo timer để kiểm tra nếu phím được giữ
                    self.hold_timers[key_char] = threading.Timer(
                        self.hold_threshold,
                        self.start_spam,
                        args=(key_char,)
                    )
                    self.hold_timers[key_char].start()
        except AttributeError:
            pass
    
    def on_release(self, key):
        """Xử lý khi phím được nhả"""
        try:
            if hasattr(key, 'char') and key.char in ['e', 'f', 'y']:
                key_char = key.char
                
                # Reset cờ đã nhấn phím
                self.key_pressed[key_char] = False
                
                # Hủy timer nếu phím được nhả trước khi đạt ngưỡng
                if self.hold_timers[key_char]:
                    self.hold_timers[key_char].cancel()
                    self.hold_timers[key_char] = None
                
                # Dừng spam nếu đang hoạt động
                if self.key_states[key_char]:
                    self.key_states[key_char] = False
                    # Cập nhật giao diện
                    self.status_labels[key_char].config(
                        text="INACTIVE",
                        fg="red"
                    )
        except AttributeError:
            pass
    
    def on_closing(self):
        """Xử lý khi đóng cửa sổ"""
        # Hủy tất cả các timer
        for key in self.hold_timers:
            if self.hold_timers[key]:
                self.hold_timers[key].cancel()
        
        # Dừng tất cả các phím
        for key in self.key_states:
            self.key_states[key] = False
        
        # Dừng listener
        self.listener.stop()
        
        # Đóng cửa sổ
        self.root.destroy()

if __name__ == "__main__":
    root = tk.Tk()
    app = MacroApp(root)
    root.protocol("WM_DELETE_WINDOW", app.on_closing)
    root.mainloop()
