
import tkinter as tk

from tkinter import ttk, filedialog, messagebox
from pathlib import Path
from app import database, file_service, usb_service
from app.chat_window import ChatWindow
from app.config import APP_NAME


class AnaliseRaioX:

    def open_ai_assistant(self):
        ChatWindow(self.root)

    def __init__(self, root):
        self.root = root

        self.root.title(APP_NAME)
        self.root.geometry("1000x600")
        self.root.minsize(850, 450)

        self.search_var = tk.StringVar()

        self.create_interface()
        self.refresh_files()

    # ==========================================
    # INTERFACE PRINCIPAL
    # ==========================================

    def create_interface(self):

        # Cabeçalho
        header = ttk.Frame(self.root, padding=15)
        header.pack(fill="x")

        title = ttk.Label(
            header,
            text=APP_NAME,
            font=("Segoe UI", 20, "bold")
        )
        title.pack(anchor="w")

        subtitle = ttk.Label(
            header,
            text="Gerenciamento local de exames de Raio X DICOM (.DCM)"
        )
        subtitle.pack(anchor="w", pady=(3, 0))

        # Área de pesquisa
        search_frame = ttk.Frame(
            self.root,
            padding=(15, 5)
        )
        search_frame.pack(fill="x")

        ttk.Label(
            search_frame,
            text="Pesquisar arquivo:"
        ).pack(side="left", padx=(0, 8))

        search_entry = ttk.Entry(
            search_frame,
            textvariable=self.search_var
        )

        search_entry.pack(
            side="left",
            fill="x",
            expand=True
        )

        # Tabela
        table_frame = ttk.Frame(
            self.root,
            padding=15
        )
        table_frame.pack(fill="both", expand=True)

        columns = ("name", "size", "date")

        self.tree = ttk.Treeview(
            table_frame,
            columns=columns,
            show="headings",
            selectmode="extended"
        )

        self.tree.heading(
            "name",
            text="Nome do arquivo"
        )

        self.tree.heading(
            "size",
            text="Tamanho"
        )

        self.tree.heading(
            "date",
            text="Data de importação"
        )

        self.tree.column("name", width=400)
        self.tree.column(
            "size",
            width=120,
            anchor="center"
        )
        self.tree.column(
            "date",
            width=180,
            anchor="center"
        )

        scrollbar = ttk.Scrollbar(
            table_frame,
            orient="vertical",
            command=self.tree.yview
        )

        self.tree.configure(
            yscrollcommand=scrollbar.set
        )

        self.tree.pack(
            side="left",
            fill="both",
            expand=True
        )

        scrollbar.pack(
            side="right",
            fill="y"
        )

        # Botões
        buttons = ttk.Frame(
            self.root,
            padding=(15, 5, 15, 15)
        )

        buttons.pack(fill="x")

        ttk.Button(
            buttons,
            text="Importar arquivos",
            command=self.import_files
        ).pack(side="left", padx=5)

        ttk.Button(
            buttons,
            text="Exportar arquivos",
            command=self.export_file
        ).pack(side="left", padx=5)

        ttk.Button(
            buttons,
            text="Selecionar todos",
            command=self.select_all
        ).pack(side="left", padx=5)

        ttk.Button(
            buttons,
            text="Preparar pendrive",
            command=self.open_usb_window
        ).pack(side="left", padx=5)

        ttk.Button(
            buttons,
            text="Atualizar lista",
            command=self.refresh_files
        ).pack(side="left", padx=5)

        ttk.Button(
            buttons,
            text="Histórico",
            command=self.show_history
        ).pack(side="right", padx=5)

        ttk.Button(
            buttons,
            text="🤖 Assistente IA",
            command=self.open_ai_assistant
        ).pack(side="right", padx=5)

        # Rodapé
        self.status = ttk.Label(
            self.root,
            text="Pronto",
            relief="sunken",
            anchor="w",
            padding=5
        )

        self.status.pack(
            fill="x",
            side="bottom"
        )

        # Eventos
        self.search_var.trace_add(
            "write",
            lambda *_: self.refresh_files()
        )

        self.tree.bind(
            "<<TreeviewSelect>>",
            self.update_selection
        )

    # ==========================================
    # FORMATAÇÃO DE TAMANHO
    # ==========================================

    def format_size(self, size):

        if size < 1024:
            return f"{size} B"

        if size < 1024 ** 2:
            return f"{size / 1024:.2f} KB"

        if size < 1024 ** 3:
            return f"{size / (1024 ** 2):.2f} MB"

        return f"{size / (1024 ** 3):.2f} GB"

    # ==========================================
    # ATUALIZAR LISTA
    # ==========================================

    def refresh_files(self):

        for item in self.tree.get_children():
            self.tree.delete(item)

        files = database.list_files(
            self.search_var.get()
        )

        for file in files:

            self.tree.insert(
                "",
                "end",
                iid=str(file["id"]),
                values=(
                    file["name"],
                    self.format_size(file["size"]),
                    file["created_at"]
                )
            )

        self.status.config(
            text=f"{len(files)} arquivo(s) encontrado(s)"
        )

    # ==========================================
    # SELECIONAR ARQUIVOS
    # ==========================================

    def select_all(self):

        self.tree.selection_set(
            self.tree.get_children()
        )

        self.update_selection()

    def update_selection(self, event=None):

        total = len(self.tree.get_children())
        selected = len(self.tree.selection())

        self.status.config(
            text=(
                f"{total} arquivo(s) encontrado(s) | "
                f"{selected} selecionado(s)"
            )
        )

    # ==========================================
    # IMPORTAR ARQUIVOS
    # ==========================================

    def import_files(self):

        selected_files = filedialog.askopenfilenames(
            title="Selecionar exames de Raio X",
            filetypes=[
            ("Arquivos DICOM", "*.dcm *.DCM"),
            ("Todos os arquivos", "*.*")
            ]
        )

        if not selected_files:
            return

        imported = 0
        errors = []

        for file_path in selected_files:

            try:

                file_service.import_file(file_path)
                imported += 1

            except Exception as error:

                errors.append(
                    f"{Path(file_path).name}: {error}"
                )

        self.refresh_files()

        message = (
            f"{imported} arquivo(s) "
            "importado(s) com sucesso."
        )

        if errors:

            message += "\n\nProblemas encontrados:\n"
            message += "\n".join(errors[:10])

            if len(errors) > 10:

                message += (
                    f"\n... e mais "
                    f"{len(errors) - 10} erro(s)."
                )

            messagebox.showwarning(
                "Importação concluída",
                message
            )

        else:

            messagebox.showinfo(
                "Importação concluída",
                message
            )

    # ==========================================
    # EXPORTAR ARQUIVOS
    # ==========================================

    def export_file(self):

        selection = self.tree.selection()

        if not selection:

            messagebox.showwarning(
                "Atenção",
                "Selecione os arquivos para exportar."
            )

            return

        destination = filedialog.askdirectory(
            title="Escolher pasta de destino"
        )

        if not destination:
            return

        exported = 0
        errors = []

        for item in selection:

            try:

                file_service.export_file(
                    int(item),
                    destination
                )

                exported += 1

            except Exception as error:

                errors.append(str(error))

        message = (
            f"{exported} arquivo(s) "
            "exportado(s) com sucesso."
        )

        if errors:

            message += "\n\nErros:\n"
            message += "\n".join(errors[:10])

            messagebox.showwarning(
                "Exportação concluída",
                message
            )

        else:

            messagebox.showinfo(
                "Exportação concluída",
                message
            )

    # ==========================================
    # PREPARAR PENDRIVE
    # ==========================================

    def open_usb_window(self):

        selected_files = list(
            self.tree.selection()
        )

        window = tk.Toplevel(self.root)

        window.title(
            f"{APP_NAME} - Preparar pendrive"
        )

        window.geometry("650x450")
        window.minsize(550, 400)

        window.transient(self.root)
        window.grab_set()

        # Cabeçalho
        ttk.Label(
            window,
            text="Unidades removíveis",
            font=("Segoe UI", 18, "bold")
        ).pack(pady=(15, 5))

        ttk.Label(
            window,
            text=(
                f"{len(selected_files)} "
                "arquivo(s) selecionado(s)"
            )
        ).pack(pady=5)

        # Lista de dispositivos
        drive_list = tk.Listbox(
            window,
            font=("Segoe UI", 11),
            height=8,
            exportselection=False
        )

        drive_list.pack(
            fill="both",
            expand=True,
            padx=20,
            pady=10
        )

        drive_status = ttk.Label(
            window,
            text="Procurando dispositivos..."
        )

        drive_status.pack(pady=5)

        drives = []

        # Atualizar dispositivos
        def refresh_drives():

            drives.clear()
            drive_list.delete(0, tk.END)

            try:

                drives.extend(
                    usb_service.list_removable_drives()
                )

                for drive in drives:

                    total = self.format_size(
                        drive["total"]
                    )

                    free = self.format_size(
                        drive["free"]
                    )

                    drive_list.insert(
                        tk.END,
                        f"{drive['path']} - "
                        f"{drive['label']} | "
                        f"{total} | "
                        f"Livre: {free}"
                    )

                drive_status.config(
                    text=(
                        f"{len(drives)} unidade(s) "
                        "removível(is) encontrada(s)"
                    )
                )

                if not drives:

                    drive_status.config(
                        text=(
                            "Nenhum dispositivo "
                            "removível encontrado."
                        )
                    )

                update_prepare_button()

            except Exception as error:

                update_prepare_button()

                messagebox.showerror(
                    "Erro",
                    str(error),
                    parent=window
                )

        # Habilitar botão somente com seleção válida
        def update_prepare_button(event=None):

            enabled = bool(
                selected_files
                and drive_list.curselection()
                and drives
            )

            prepare_button.config(
                state="normal" if enabled else "disabled"
            )

        # Limpar e copiar arquivos
        def prepare():

            if not selected_files:

                messagebox.showwarning(
                    "Atenção",
                    "Selecione os exames DICOM primeiro.",
                    parent=window
                )

                return

            selection = drive_list.curselection()

            if not selection:

                messagebox.showwarning(
                    "Atenção",
                    "Selecione uma unidade removível.",
                    parent=window
                )

                return

            drive = drives[selection[0]]

            # Confirmação de segurança
            confirmed = messagebox.askyesno(
                "Confirmar limpeza do dispositivo",
                f"Unidade: {drive['path']}\n"
                f"Nome: {drive['label']}\n\n"
                "ATENÇÃO!\n\n"
                "Os arquivos e pastas existentes "
                "serão apagados permanentemente, "
                "exceto pastas reservadas do Windows.\n\n"
                "A unidade não será formatada.\n\n"
                f"Serão copiados "
                f"{len(selected_files)} arquivos DICOM.\n\n"
                "Deseja continuar?",
                icon="warning",
                parent=window
            )

            if not confirmed:
                return

            prepare_button.config(state="disabled")
            refresh_button.config(state="disabled")
            cancel_button.config(state="disabled")
            drive_list.config(state="disabled")

            window.protocol("WM_DELETE_WINDOW", lambda: None)

            window.config(cursor="watch")

            drive_status.config(
                text="Preparando dispositivo. Aguarde..."
            )

            window.update_idletasks()

            try:

                copied = usb_service.prepare_drive(
                    drive["path"],
                    drive["serial"],
                    selected_files
                )

                messagebox.showinfo(
                    "Operação concluída",
                    f"{copied} arquivo(s) "
                    "transferido(s) com sucesso!\n\n"
                    f"Unidade: {drive['path']}\n\n"
                    "Pendrive preparado.",
                    parent=window
                )

                self.status.config(
                    text=(
                        f"Pendrive {drive['path']} "
                        f"preparado com {copied} arquivo(s)."
                    )
                )

                window.destroy()

            except Exception as error:

                messagebox.showerror(
                    "Erro na preparação",
                    f"{error}\n\n"
                    "O dispositivo pode ter sido "
                    "parcialmente limpo ou preenchido.",
                    parent=window
                )

                window.config(cursor="")

                refresh_button.config(state="normal")
                cancel_button.config(state="normal")
                drive_list.config(state="normal")

                window.protocol(
                    "WM_DELETE_WINDOW",
                    window.destroy
                )

                drive_status.config(
                    text="Falha na operação."
                )

                refresh_drives()

        # Botões da janela USB
        usb_buttons = ttk.Frame(
            window,
            padding=10
        )

        usb_buttons.pack(fill="x")

        refresh_button = ttk.Button(
            usb_buttons,
            text="Atualizar dispositivos",
            command=refresh_drives
        )

        refresh_button.pack(
            side="left",
            padx=5
        )

        prepare_button = ttk.Button(
            usb_buttons,
            text="Limpar e transferir",
            command=prepare,
            state="disabled"
        )

        prepare_button.pack(
            side="left",
            padx=5
        )

        cancel_button = ttk.Button(
            usb_buttons,
            text="Cancelar",
            command=window.destroy
        )

        cancel_button.pack(
            side="right",
            padx=5
        )

        drive_list.bind(
            "<<ListboxSelect>>",
            update_prepare_button
        )

        refresh_drives()

    # ==========================================
    # HISTÓRICO
    # ==========================================

    def show_history(self):

        history = database.list_history()

        window = tk.Toplevel(self.root)

        window.title("Histórico de operações")
        window.geometry("750x400")

        columns = ("file", "action", "date")

        tree = ttk.Treeview(
            window,
            columns=columns,
            show="headings"
        )

        tree.heading("file", text="Arquivo")
        tree.heading("action", text="Operação")
        tree.heading("date", text="Data")

        tree.column("file", width=300)

        tree.column(
            "action",
            width=160,
            anchor="center"
        )

        tree.column(
            "date",
            width=200,
            anchor="center"
        )

        tree.pack(
            fill="both",
            expand=True,
            padx=10,
            pady=10
        )

        for item in history:

            tree.insert(
                "",
                "end",
                values=(
                    item["file_name"],
                    item["action"],
                    item["created_at"]
                )
            )


# ==========================================
# INICIALIZAÇÃO DO APLICATIVO
# ==========================================

def run_app():

    root = tk.Tk()

    AnaliseRaioX(root)

    root.mainloop()
