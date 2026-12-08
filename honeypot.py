import socket
import datetime
from urllib.parse import unquote

HOST = '0.0.0.0'
PORT = 8080
LOG_FILE = 'local_honeypot_logs.txt'

def get_html_page(error_msg=""):
    error_html = f"<div style='color:#ff4d4d; background:#331111; padding:10px; border-radius:5px; margin-bottom:15px; font-size:13px;'>{error_msg}</div>" if error_msg else ""
    
    html = f"""<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <title>Gateway Admin Console - Login</title>
    <style>
        body {{ background-color: #0f172a; color: #e2e8f0; font-family: 'Segoe UI', Tahoma, sans-serif; display: flex; justify-content: center; align-items: center; height: 100vh; margin: 0; }}
        .login-box {{ background-color: #1e293b; padding: 35px; border-radius: 10px; box-shadow: 0 10px 25px rgba(0,0,0,0.5); width: 320px; border: 1px solid #334155; }}
        .logo {{ text-align: center; font-size: 20px; font-weight: bold; color: #38bdf8; margin-bottom: 5px; letter-spacing: 1px; }}
        .subtitle {{ text-align: center; font-size: 12px; color: #94a3b8; margin-bottom: 25px; }}
        input {{ width: 100%; padding: 12px; margin: 8px 0 16px 0; background: #0f172a; border: 1px solid #334155; border-radius: 6px; color: white; box-sizing: border-box; }}
        input:focus {{ outline: none; border-color: #38bdf8; }}
        button {{ width: 100%; padding: 12px; background-color: #0284c7; border: none; border-radius: 6px; color: white; font-weight: bold; cursor: pointer; font-size: 14px; }}
        button:hover {{ background-color: #0369a1; }}
        .footer {{ text-align: center; font-size: 11px; color: #64748b; margin-top: 20px; }}
    </style>
</head>
<body>
    <div class="login-box">
        <div class="logo">NETGATE OS v4.2</div>
        <div class="subtitle">Enterprise Router & Firewall Management</div>
        {error_html}
        <form method="POST" action="/login">
            <label style="font-size:12px;">Administrator Username</label>
            <input type="text" name="username" placeholder="admin" required>
            <label style="font-size:12px;">Password</label>
            <input type="password" name="password" placeholder="••••••••" required>
            <button type="submit">Sign In</button>
        </form>
        <div class="footer">System Status: Protected | Authorized Access Only</div>
    </div>
</body>
</html>"""
    
    headers = (
        "HTTP/1.1 200 OK\r\n"
        "Server: nginx/1.18.0 (Ubuntu)\r\n"
        "Content-Type: text/html; charset=utf-8\r\n"
        f"Content-Length: {len(html.encode('utf-8'))}\r\n"
        "Connection: close\r\n\r\n"
    )
    return headers + html

def start_realistic_honeypot():
    server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    server.bind((HOST, PORT))
    server.listen(10)

    local_ip = socket.gethostbyname(socket.gethostname())
    print(f"[*] Honeypot running on: http://{local_ip}:{PORT}")

    while True:
        try:
            client, addr = server.accept()
            attacker_ip = addr[0]
            request = client.recv(4096).decode('utf-8', errors='ignore')
            
            if not request:
                client.close()
                continue

            user_agent = "Unknown"
            for line in request.split("\r\n"):
                if line.startswith("User-Agent:"):
                    user_agent = line.replace("User-Agent:", "").strip()

            time_now = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")

            if request.startswith("POST"):
                body = request.split("\r\n\r\n")[-1]
                decoded_creds = unquote(body)
                
                log_entry = (
                    f"[{time_now}] [!] Attack Attempt (POST)\n"
                    f"    ├── Attacker IP : {attacker_ip}\n"
                    f"    ├── User-Agent  : {user_agent}\n"
                    f"    └── Payload     : {decoded_creds}\n"
                )
                print(log_entry.strip())
                with open(LOG_FILE, "a", encoding="utf-8") as f:
                    f.write(log_entry + "-"*40 + "\n")

                response = get_html_page("Authentication failed: Invalid username or password.")
                client.sendall(response.encode('utf-8'))

            else:
                log_entry = f"[{time_now}] [i] Probe/Visit from {attacker_ip} | User-Agent: {user_agent}\n"
                print(log_entry.strip())
                with open(LOG_FILE, "a", encoding="utf-8") as f:
                    f.write(log_entry)

                response = get_html_page()
                client.sendall(response.encode('utf-8'))

            client.close()

        except KeyboardInterrupt:
            print("\n[!] Honeypot stopped.")
            break
        except Exception:
            pass

if __name__ == "__main__":
    start_realistic_honeypot()
