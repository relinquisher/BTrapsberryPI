"""PC通知サーバー - ラズパイからのWebhookを受信してWindows通知を表示する

使い方:
    python pc_notify_server.py

ラズパイの config.yaml で以下を設定:
    notify:
      webhook:
        enabled: true
        url: "http://<このPCのIP>:8765/notify"
"""

import json
import subprocess
import sys
import textwrap
from http.server import HTTPServer, BaseHTTPRequestHandler

POPUP_SCRIPT = textwrap.dedent('''\
    import tkinter as tk
    import sys
    message = sys.argv[1]
    root = tk.Tk()
    root.title("Homecoming Detector")
    root.attributes("-topmost", True)
    root.geometry("400x200+100+100")
    root.configure(bg="#2d2d2d")
    root.resizable(False, False)
    tk.Label(root, text="\\U0001F3E0", font=("Segoe UI Emoji", 36), bg="#2d2d2d").pack(pady=(20, 0))
    tk.Label(root, text=message, font=("Meiryo UI", 16), fg="white", bg="#2d2d2d", wraplength=360).pack(pady=15)
    tk.Button(root, text="\\u9589\\u3058\\u308b", font=("Meiryo UI", 12), fg="white", bg="#555555",
              activebackground="#777777", activeforeground="white", relief="flat", padx=30, pady=5,
              command=root.destroy).pack(pady=(0, 20))
    root.mainloop()
''')


class NotifyHandler(BaseHTTPRequestHandler):
    def do_POST(self):
        content_length = int(self.headers.get("Content-Length", 0))
        body = self.rfile.read(content_length)
        try:
            data = json.loads(body)
            message = data.get("message", "通知")
        except (json.JSONDecodeError, KeyError):
            message = body.decode("utf-8", errors="replace")

        print(f"[通知受信] {message}")
        # 別プロセスでポップアップを表示
        subprocess.Popen(
            [sys.executable, "-c", POPUP_SCRIPT, message],
            creationflags=subprocess.CREATE_NO_WINDOW if sys.platform == "win32" else 0,
        )

        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.end_headers()
        self.wfile.write(b'{"status":"ok"}')

    def log_message(self, format, *args):
        pass


def main():
    port = 8765

    print("=== Homecoming Detector PC通知サーバー ===")
    print(f"待受中: http://0.0.0.0:{port}/notify")
    print(f"ラズパイの config.yaml に以下を設定してください:")
    print(f'  notify:')
    print(f'    webhook:')
    print(f'      enabled: true')
    print(f'      url: "http://192.168.2.90:{port}/notify"')
    print()
    print("Ctrl+C で終了")
    print()

    server = HTTPServer(("0.0.0.0", port), NotifyHandler)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\n終了")
        server.server_close()


if __name__ == "__main__":
    main()
