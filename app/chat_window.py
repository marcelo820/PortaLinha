
import tkinter as tk
from tkinter import ttk, scrolledtext
from app.ai_assistant import AIAssistant


class ChatWindow:

    def __init__(self, parent):

        self.window = tk.Toplevel(parent)
        self.window.title("Assistente Analise Raio X")
        self.window.geometry("500x600")
        self.window.minsize(400, 450)

        self.history = []
        self.ai = None

        # Cabeçalho
        header = ttk.Frame(self.window, padding=12)
        header.pack(fill="x")

        ttk.Label(
            header,
            text="Assistente Analise Raio X",
            font=("Segoe UI", 16, "bold")
        ).pack(anchor="w")

        ttk.Label(
            header,
            text="Como posso ajudar com seus exames?"
        ).pack(anchor="w", pady=5)

        # Área de conversa
        self.chat = scrolledtext.ScrolledText(
            self.window,
            wrap=tk.WORD,
            font=("Segoe UI", 10),
            state="disabled"
        )

        self.chat.pack(
            fill="both",
            expand=True,
            padx=12,
            pady=10
        )

        # Campo de mensagem
        bottom = ttk.Frame(self.window, padding=12)
        bottom.pack(fill="x")

        self.entry = ttk.Entry(bottom, font=("Segoe UI", 11))
        self.entry.pack(
            side="left",
            fill="x",
            expand=True,
            padx=(0, 8)
        )

        self.entry.bind(
            "<Return>",
            lambda event: self.send_message()
        )

        self.send_button = ttk.Button(
            bottom,
            text="Enviar",
            command=self.send_message
        )

        self.send_button.pack(side="right")

        # Inicializar IA
        try:
            self.ai = AIAssistant()

            self.add_message(
                "Assistente",
                "Olá! Sou o assistente do Analise Raio X. "
                "Como posso ajudar?"
            )

        except Exception as error:

            self.add_message(
                "Sistema",
                f"Não foi possível conectar a IA: {error}"
            )

        self.entry.focus_set()

    def add_message(self, sender, message):

        self.chat.config(state="normal")

        self.chat.insert(
            tk.END,
            f"\n{sender}:\n{message}\n"
        )

        self.chat.config(state="disabled")
        self.chat.see(tk.END)

    def send_message(self):

        message = self.entry.get().strip()

        if not message:
            return

        if self.ai is None:
            self.add_message(
                "Sistema",
                "Configure a chave da API antes de enviar mensagens."
            )
            return

        self.entry.delete(0, tk.END)

        self.add_message("Você", message)

        self.send_button.config(state="disabled")
        self.window.update_idletasks()

        try:
            response = self.ai.ask(
                message,
                self.history
            )

            self.history.extend([
                {"role": "user", "content": message},
                {"role": "assistant", "content": response}
            ])

            self.add_message("Assistente", response)

        except Exception as error:

            self.add_message(
                "Sistema",
                f"Erro: {error}"
            )

        finally:
            self.send_button.config(state="normal")
