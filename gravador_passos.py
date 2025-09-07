import tkinter as tk
from tkinter import filedialog, messagebox
import threading
import base64
import io
import zipfile
from datetime import datetime
import os
import shutil
import subprocess

# Bibliotecas de terceiros (instalar com: pip install pynput pyautogui Pillow)
from pynput import mouse, keyboard
import pyautogui

print('gnome tenttatiiva correcao')
try:
    from PIL import Image
    print("✅ Pillow incluído")
except ImportError:
    print("❌ Pillow NÃO incluído")

# Ajusta PATH para o AppImage (para encontrar gnome-screenshot)
APPIMAGE_BIN_DIR = os.path.join(os.path.dirname(os.path.realpath(__file__)), "usr/bin")
os.environ["PATH"] = APPIMAGE_BIN_DIR + os.pathsep + os.environ.get("PATH", "")

def check_screenshot_tool():
    """Verifica se existe gnome-screenshot ou scrot disponível"""
    if shutil.which("gnome-screenshot"):
        return "gnome-screenshot"
    elif shutil.which("scrot"):
        return "scrot"
    else:
        return None

SCREENSHOT_TOOL = check_screenshot_tool()
if not SCREENSHOT_TOOL:
    messagebox.showerror(
        "Erro",
        "Nenhuma ferramenta de screenshot encontrada.\n"
        "Instale 'gnome-screenshot' ou 'scrot'."
    )
    exit(1)

class StepsRecorderApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Gravador de Passos (Python Clone)")
        self.root.geometry("350x120")
        self.root.resizable(False, False)

        # Estado da aplicação
        self.is_recording = False
        self.recorded_steps = []
        self.mouse_listener = None
        self.keyboard_listener = None

        # --- Interface Gráfica ---
        self.status_label = tk.Label(root, text="Pronto para gravar.", font=("Arial", 10), pady=10)
        self.status_label.pack()

        button_frame = tk.Frame(root)
        button_frame.pack(pady=5)

        self.start_button = tk.Button(button_frame, text="Iniciar Gravação", command=self.start_recording)
        self.start_button.pack(side=tk.LEFT, padx=5)

        self.stop_button = tk.Button(button_frame, text="Parar Gravação", command=self.stop_recording, state=tk.DISABLED)
        self.stop_button.pack(side=tk.LEFT, padx=5)

        self.save_button = tk.Button(button_frame, text="Salvar Relatório", command=self.save_report, state=tk.DISABLED)
        self.save_button.pack(side=tk.LEFT, padx=5)

        # Lidar com o fechamento da janela
        self.root.protocol("WM_DELETE_WINDOW", self.on_closing)

    def start_recording(self):
        self.is_recording = True
        self.recorded_steps = []

        self.status_label.config(text="Gravando...", fg="red")
        self.start_button.config(state=tk.DISABLED)
        self.stop_button.config(state=tk.NORMAL)
        self.save_button.config(state=tk.DISABLED)

        thread = threading.Thread(target=self._run_listeners, daemon=True)
        thread.start()
        print("Gravação iniciada.")

    def _run_listeners(self):
        """Roda os listeners de mouse e teclado sem travar a GUI."""
        with mouse.Listener(on_click=self.on_click) as ml, keyboard.Listener(on_press=self.on_press) as kl:
            self.mouse_listener = ml
            self.keyboard_listener = kl
            ml.join()
            kl.join()

    def stop_recording(self):
        if self.is_recording:
            self.is_recording = False
            if self.mouse_listener:
                self.mouse_listener.stop()
            if self.keyboard_listener:
                self.keyboard_listener.stop()

            self.status_label.config(text=f"{len(self.recorded_steps)} passos gravados.", fg="black")
            self.start_button.config(state=tk.NORMAL)
            self.stop_button.config(state=tk.DISABLED)
            if self.recorded_steps:
                self.save_button.config(state=tk.NORMAL)

            print("Gravação parada.")

    def on_click(self, x, y, button, pressed):
        if self.is_recording and pressed:
            action_text = f"Clique do mouse com o botão '{button.name}' em (X={int(x)}, Y={int(y)})"
            self.capture_step(action_text)

    def on_press(self, key):
        if self.is_recording:
            try:
                action_text = f"Tecla pressionada: '{key.char}'"
            except AttributeError:
                action_text = f"Tecla especial pressionada: '{key.name}'"
            self.capture_step(action_text)

    def capture_step(self, action_text):
        """Tira screenshot usando pyautogui (ou fallback) e armazena os bytes."""
        try:
            screenshot = pyautogui.screenshot()
        except Exception:
            # fallback: gnome-screenshot ou scrot
            tmp_path = "/tmp/temp_screenshot.png"
            if SCREENSHOT_TOOL == "gnome-screenshot":
                subprocess.run([SCREENSHOT_TOOL, "-f", tmp_path])
            elif SCREENSHOT_TOOL == "scrot":
                subprocess.run([SCREENSHOT_TOOL, tmp_path])
            screenshot = Image.open(tmp_path)

        img_bytes = io.BytesIO()
        screenshot.save(img_bytes, format="PNG")
        img_bytes.seek(0)

        timestamp = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        step_data = {
            "action": action_text,
            "image_bytes": img_bytes.getvalue(),
            "timestamp": timestamp
        }
        self.recorded_steps.append(step_data)
        print(f"Passo capturado: {action_text}")

    def generate_html_report(self):
        html = """
        <!DOCTYPE html>
        <html lang="pt-br">
        <head>
            <meta charset="UTF-8">
            <title>Relatório de Passos</title>
            <style>
                body { font-family: sans-serif; margin: 2em; }
                .step { border: 1px solid #ccc; margin-bottom: 20px; padding: 15px; border-radius: 5px; }
                h2 { background-color: #f0f0f0; padding: 10px; border-radius: 3px; font-size: 1.2em; }
                p { font-size: 0.9em; color: #555; }
                img { max-width: 100%; border: 1px solid #ddd; }
            </style>
        </head>
        <body>
            <h1>Relatório de Passos Gravados</h1>
        """
        for i, step in enumerate(self.recorded_steps):
            b64_img = base64.b64encode(step['image_bytes']).decode('utf-8')
            html += f"""
            <div class="step">
                <h2>Passo {i+1}: {step['action']}</h2>
                <p>Registrado em: {step['timestamp']}</p>
                <img src="data:image/png;base64,{b64_img}" alt="Screenshot do passo {i+1}">
            </div>
            """
        html += "</body></html>"
        return html

    def save_report(self):
        if not self.recorded_steps:
            messagebox.showwarning("Aviso", "Nenhum passo foi gravado para salvar.")
            return

        filepath = filedialog.asksaveasfilename(
            defaultextension=".zip",
            filetypes=[("Arquivo Zip", "*.zip")],
            title="Salvar relatório como..."
        )
        if not filepath:
            return

        try:
            html_content = self.generate_html_report()
            with zipfile.ZipFile(filepath, 'w') as zf:
                zf.writestr("relatorio_de_passos.html", html_content)
            messagebox.showinfo("Sucesso", f"Relatório salvo com sucesso em:\n{filepath}")
        except Exception as e:
            messagebox.showerror("Erro", f"Ocorreu um erro ao salvar o arquivo:\n{e}")

    def on_closing(self):
        if self.is_recording:
            self.stop_recording()
        self.root.destroy()


if __name__ == "__main__":
    root = tk.Tk()
    app = StepsRecorderApp(root)
    root.mainloop()
