import tkinter as tk
from tkinter import messagebox, filedialog, scrolledtext
import json
from pathlib import Path
import threading

# Importação dos módulos do nosso sistema
from bd import consultar_pedido
from boleto import gerar_pdf_boleto
from arquivos import verificar_arquivos_pedido
from envio_email import enviar_email_cobranca
from envio_whatsapp import enviar_whatsapp_cobranca

# Configuração do arquivo de caminhos persistente
CONFIG_DIR = Path.home() / "Documents" / "RemessaDocumentos"
CONFIG_FILE = CONFIG_DIR / "config_caminhos.json"

def carregar_caminhos_salvos():
    if CONFIG_FILE.exists():
        try:
            with open(CONFIG_FILE, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            pass
    return {
        "DIR_PEDIDO": "",
        "DIR_NFS_PDF": "",
        "DIR_NFS_XML": "",
        "DIR_NFE_PDF": "",
        "DIR_NFE_XML": "",
        "DIR_PDF_BOLETO": str(Path.home() / "Documents" / "BoletosGerados"),
        "LOGO_BANCO": "",
        "ASSINATURA_EMAIL": "",
        "SMTP_HOST": "smtp.hostinger.com",
        "SMTP_PORT": "465",
        "IMAP_HOST": "imap.hostinger.com",
        "IMAP_PORT": "993",
        "EMAIL_REMETENTE": "financeiro@rondochassis.com.br",
        "EMAIL_SENHA": "rondoCh@ss1s",
        "WHATSAPP_URL": "http://servidor:8080",
        "WHATSAPP_INSTANCE": "rondochassis",
        "WHATSAPP_APIKEY": "RondoChassis2026*"
    }

def salvar_caminhos_no_disco(caminhos):
    CONFIG_DIR.mkdir(parents=True, exist_ok=True)
    with open(CONFIG_FILE, "w", encoding="utf-8") as f:
        json.dump(caminhos, f, indent=4, ensure_ascii=False)


class AppRemessa:
    def __init__(self, root):
        self.root = root
        # Versão 1.0.1 aplicada no título da aplicação
        self.root.title("Rondochassis - Central de Remessa de Documentos (Versão 1.0.2)")
        self.root.geometry("750x660")
        self.root.minsize(700, 580)

        self.caminhos = carregar_caminhos_salvos()
        self.log_detalhado_texto = ""

        self.criar_widgets()

    def registrar_log(self, texto):
        print(texto)
        self.log_detalhado_texto += texto + "\n"

    def criar_widgets(self):
        # --- TÍTULO PRINCIPAL ---
        lbl_titulo = tk.Label(self.root, text="AUTOMAÇÃO DE COBRANÇA E REMESSA", font=("Arial", 14, "bold"), fg="#333")
        lbl_titulo.pack(pady=10)

        # --- FRAME DE ENTRADA DE DADOS ---
        frame_inputs = tk.LabelFrame(self.root, text=" Seleção de Pedidos e Canais ", font=("Arial", 10, "bold"), padx=15, pady=15)
        frame_inputs.pack(fill="x", padx=20, pady=10)

        # E-mail
        lbl_email = tk.Label(frame_inputs, text="ENVIAR PEDIDOS VIA E-MAIL (separados por vírgula):", font=("Arial", 9))
        lbl_email.pack(anchor="w")
        self.entry_email = tk.Entry(frame_inputs, font=("Arial", 10))
        self.entry_email.pack(fill="x", pady=(2, 10))

        # WhatsApp
        lbl_zap = tk.Label(frame_inputs, text="ENVIAR PEDIDOS VIA WHATSAPP (separados por vírgula):", font=("Arial", 9))
        lbl_zap.pack(anchor="w")
        self.entry_zap = tk.Entry(frame_inputs, font=("Arial", 10))
        self.entry_zap.pack(fill="x", pady=(2, 10))

        # --- FRAME DE BOTÕES DE AÇÃO ---
        frame_acoes = tk.Frame(self.root, pady=10)
        frame_acoes.pack(fill="x", padx=20)

        self.btn_executar = tk.Button(frame_acoes, text="▶ EXECUTAR DISPAROS", font=("Arial", 11, "bold"), bg="#28a745", fg="white", padx=20, pady=8, command=self.iniciar_processamento_thread)
        self.btn_executar.pack(side="left", expand=True, fill="x", padx=(0, 10))

        btn_config = tk.Button(frame_acoes, text="⚙ Configurar Pastas", font=("Arial", 10), padx=10, pady=8, command=self.abrir_janela_configuracoes)
        btn_config.pack(side="right")

        # --- RODAPÉ DISCRETO (LOG TÉCNICO E VERSÕES) ---
        frame_rodape = tk.Frame(self.root, pady=10)
        frame_rodape.pack(side="bottom", fill="x", padx=20)

        self.btn_log = tk.Button(frame_rodape, text="🔍 Log Técnico", font=("Arial", 8), fg="#666", relief="flat", command=self.abrir_janela_log)
        self.btn_log.pack(side="right", padx=(5, 0))

        # Novo botão de Histórico de Versões ao lado do Log Técnico
        self.btn_versoes = tk.Button(frame_rodape, text="📋 Versões", font=("Arial", 8, "bold"), fg="#0056b3", relief="flat", command=self.abrir_janela_versoes)
        self.btn_versoes.pack(side="right")

    def abrir_janela_configuracoes(self):
        janela_cfg = tk.Toplevel(self.root)
        janela_cfg.title("Configuração de Diretórios, E-mail e WhatsApp")
        janela_cfg.geometry("620x680")
        janela_cfg.grab_set()

        entries = {}
        chaves = [
            ("DIR_PEDIDO", "Pasta de Pedidos (PDF):"),
            ("DIR_NFS_PDF", "Pasta Nota Fiscal de Serviço (PDF):"),
            ("DIR_NFS_XML", "Pasta Nota Fiscal de Serviço (XML):"),
            ("DIR_NFE_PDF", "Pasta Nota Fiscal de Produto (PDF):"),
            ("DIR_NFE_XML", "Pasta Nota Fiscal de Produto (XML):"),
            ("DIR_PDF_BOLETO", "Pasta de Saída dos Boletos (PDF):"),
            ("LOGO_BANCO", "Arquivo da Logo do Banco (756.bmp):"),
            ("ASSINATURA_EMAIL", "Imagem de Assinatura do E-mail (PNG/JPG):"),
            ("EMAIL_REMETENTE", "E-mail Remetente (Financeiro):"),
            ("EMAIL_SENHA", "Senha do E-mail:"),
            ("WHATSAPP_URL", "URL Base do WhatsApp (Evolution API):"),
            ("WHATSAPP_INSTANCE", "Instância do WhatsApp:"),
            ("WHATSAPP_APIKEY", "API Key do WhatsApp:")
        ]

        for idx, (chave, label_txt) in enumerate(chaves):
            lbl = tk.Label(janela_cfg, text=label_txt, font=("Arial", 9))
            lbl.grid(row=idx*2, column=0, sticky="w", padx=15, pady=(4, 0))

            show_char = "*" if chave in ("EMAIL_SENHA", "WHATSAPP_APIKEY") else None
            ent = tk.Entry(janela_cfg, width=55, font=("Arial", 9), show=show_char)
            ent.insert(0, self.caminhos.get(chave, ""))
            ent.grid(row=idx*2+1, column=0, padx=15, pady=(0, 2))
            entries[chave] = ent

            if chave in ("DIR_PEDIDO", "DIR_NFS_PDF", "DIR_NFS_XML", "DIR_NFE_PDF", "DIR_NFE_XML", "DIR_PDF_BOLETO", "LOGO_BANCO", "ASSINATURA_EMAIL"):
                def escolher_destino(e=ent, chave_atual=chave):
                    if chave_atual == "ASSINATURA_EMAIL":
                        caminho = filedialog.askopenfilename(
                            title="Selecione a imagem de assinatura",
                            filetypes=[("Imagens", "*.png *.jpg *.jpeg")]
                        )
                    elif chave_atual == "LOGO_BANCO":
                        caminho = filedialog.askopenfilename(
                            title="Selecione o arquivo da logo do banco",
                            filetypes=[("Arquivos BMP", "*.bmp"), ("Todos os arquivos", "*.*")]
                        )
                    else:
                        caminho = filedialog.askdirectory()
                    
                    if caminho:
                        e.delete(0, tk.END)
                        e.insert(0, caminho)

                btn_browse = tk.Button(janela_cfg, text="Procurar...", command=escolher_destino)
                btn_browse.grid(row=idx*2+1, column=1, padx=5)

        def salvar():
            for chave, ent in entries.items():
                self.caminhos[chave] = ent.get().strip()
            salvar_caminhos_no_disco(self.caminhos)
            messagebox.showinfo("Sucesso", "Configurações e credenciais salvas com sucesso!", parent=janela_cfg)
            janela_cfg.destroy()

        btn_salvar = tk.Button(janela_cfg, text="Salvar Configurações", font=("Arial", 10, "bold"), bg="#007bff", fg="white", command=salvar)
        btn_salvar.grid(row=len(chaves)*2, column=0, columnspan=2, pady=15)

    def abrir_janela_log(self):
        janela_log = tk.Toplevel(self.root)
        janela_log.title("Log Técnico de Execução (Programador)")
        janela_log.geometry("700x450")
        janela_log.grab_set()

        txt_log = scrolledtext.ScrolledText(janela_log, wrap=tk.WORD, font=("Courier New", 9))
        txt_log.pack(fill="both", expand=True, padx=10, pady=10)
        txt_log.insert(tk.END, self.log_detalhado_texto if self.log_detalhado_texto else "Nenhum log registrado nesta sessão.")
        txt_log.config(state=tk.DISABLED)

    def abrir_janela_versoes(self):
        janela_ver = tk.Toplevel(self.root)
        janela_ver.title("Histórico de Alterações e Versões")
        janela_ver.geometry("600x400")
        janela_ver.grab_set()

        txt_ver = scrolledtext.ScrolledText(janela_ver, wrap=tk.WORD, font=("Arial", 10))
        txt_ver.pack(fill="both", expand=True, padx=15, pady=15)
        
        # Texto descritivo das versões (fácil de atualizar futuramente)
        historico = (
            "========================================\n"
            "   HISTÓRICO DE VERSÕES - RONDOCHASSIS\n"
            "========================================\n\n"
            "• Versão 1.0.2 (Data: 11/11/2026)\n"
            "  - Corrigido erro na data da emissão do boleto.\n"
            "• Versão 1.0.1 (Data: 04/11/2026)\n"
            "  - Atualização estrutural para suporte à NFS-e Nacional (série 005 e associação por Recibo).\n"
            "  - Formatação 100% dinâmica de textos e assuntos de E-mail e WhatsApp por documento.\n"
            "  - Isolamento de credenciais e API Keys na pasta local (Meus Documentos) por segurança.\n\n"
            "• Versão 1.0.0\n"
            "  - Lançamento inicial da Central de Automação e Remessa (Tkinter + Firebird + Sicoob).\n"
        )
        
        txt_ver.insert(tk.END, historico)
        txt_ver.config(state=tk.DISABLED)

    def iniciar_processamento_thread(self):
        self.btn_executar.config(state=tk.DISABLED, text="PROCESSANDO...")
        self.log_detalhado_texto = ""
        threading.Thread(target=self.processar_lotes, daemon=True).start()

    def processar_lotes(self):
        pedidos_email_raw = self.entry_email.get().strip()
        pedidos_zap_raw = self.entry_zap.get().strip()

        lista_emails = [p.strip() for p in pedidos_email_raw.split(",") if p.strip()]
        lista_zaps = [p.strip() for p in pedidos_zap_raw.split(",") if p.strip()]

        if not lista_emails and not lista_zaps:
            self.root.after(0, lambda: messagebox.showwarning("Aviso", "Informe ao menos um número de pedido para E-mail ou WhatsApp."))
            self.root.after(0, lambda: self.btn_executar.config(state=tk.NORMAL, text="▶ EXECUTAR DISPAROS"))
            return

        config_email = {
            "smtp_host": self.caminhos.get("SMTP_HOST", "smtp.hostinger.com"),
            "smtp_port": int(self.caminhos.get("SMTP_PORT", 465)),
            "imap_host": self.caminhos.get("IMAP_HOST", "imap.hostinger.com"),
            "imap_port": int(self.caminhos.get("IMAP_PORT", 993)),
            "remetente": self.caminhos.get("EMAIL_REMETENTE", ""),
            "senha": self.caminhos.get("EMAIL_SENHA", ""),
            "assinatura_path": self.caminhos.get("ASSINATURA_EMAIL", "")
        }

        config_whatsapp = {
            "url_base": self.caminhos.get("WHATSAPP_URL", "http://servidor:8080"),
            "instance": self.caminhos.get("WHATSAPP_INSTANCE", "rondochassis"),
            "apikey": self.caminhos.get("WHATSAPP_APIKEY", "")
        }

        resultados_email = []
        resultados_zap = []

        if lista_emails:
            self.registrar_log("=== INICIANDO LOTE DE E-MAILS ===")
            for num_pedido in lista_emails:
                self.registrar_log(f"\n[E-mail] Processando pedido: {num_pedido}")
                try:
                    dados_pedido = consultar_pedido(num_pedido)
                    if not dados_pedido:
                        raise ValueError(f"Pedido {num_pedido} não encontrado no banco de dados Firebird.")

                    if not dados_pedido.get("EMAIL"):
                        raise ValueError(f"Cliente '{dados_pedido.get('CLIENTE_NOME')}' não possui e-mail cadastrado.")

                    pasta_boletos = self.caminhos.get("DIR_PDF_BOLETO")
                    if not pasta_boletos:
                        raise ValueError("Diretório de saída dos boletos não configurado.")
                    caminhos_boletos = gerar_pdf_boleto(dados_pedido, pasta_boletos, self.caminhos)

                    arquivos = verificar_arquivos_pedido(dados_pedido, self.caminhos)
                    arquivos["BOLETOS"] = caminhos_boletos

                    falhas_arquivos = []
                    if not arquivos.get("PEDIDO"):
                        falhas_arquivos.append("Pedido (PDF)")
                    if dados_pedido.get("NFS") and not arquivos.get("NFS_PDF"):
                        falhas_arquivos.append("Nota Fiscal de Serviço (PDF)")
                    if dados_pedido.get("CHAVEACESSO_NFE") and not arquivos.get("NFE_PDF"):
                        falhas_arquivos.append("Nota Fiscal de Peças (PDF)")
                    if not caminhos_boletos:
                        falhas_arquivos.append("Boleto (PDF)")

                    if falhas_arquivos:
                        detalhe_faltas = ", ".join(falhas_arquivos)
                        raise ValueError(f"Arquivos obrigatórios faltando no disco ({detalhe_faltas}). Envio cancelado.")

                    enviar_email_cobranca(dados_pedido, arquivos, config_email)
                    self.registrar_log(f"[E-mail] Sucesso para o pedido {num_pedido}")
                    resultados_email.append((num_pedido, True, "Enviado com sucesso"))

                except Exception as e:
                    erro_msg = str(e)
                    self.registrar_log(f"[E-mail] FALHA no pedido {num_pedido}: {erro_msg}")
                    resultados_email.append((num_pedido, False, erro_msg))

        if lista_zaps:
            self.registrar_log("\n=== INICIANDO LOTE DE WHATSAPP ===")
            for num_pedido in lista_zaps:
                self.registrar_log(f"\n[WhatsApp] Processando pedido: {num_pedido}")
                try:
                    dados_pedido = consultar_pedido(num_pedido)
                    if not dados_pedido:
                        raise ValueError(f"Pedido {num_pedido} não encontrado no banco de dados Firebird.")

                    telefone_raw = dados_pedido.get("WHATSAPP") or dados_pedido.get("TELEFONE")
                    if not telefone_raw:
                        raise ValueError(f"Cliente '{dados_pedido.get('CLIENTE_NOME')}' não possui número de WhatsApp válido.")

                    pasta_boletos = self.caminhos.get("DIR_PDF_BOLETO")
                    if not pasta_boletos:
                        raise ValueError("Diretório de saída dos boletos não configurado.")
                    caminhos_boletos = gerar_pdf_boleto(dados_pedido, pasta_boletos, self.caminhos)
                    
                    arquivos = verificar_arquivos_pedido(dados_pedido, self.caminhos)
                    arquivos["BOLETOS"] = caminhos_boletos

                    if not caminhos_boletos:
                        raise ValueError("Boleto não gerado. Impossível enviar dados de pagamento via WhatsApp.")

                    enviar_whatsapp_cobranca(
                        dados_pedido=dados_pedido, 
                        arquivos_encontrados=arquivos, 
                        config_whatsapp=config_whatsapp, 
                        enviar_com_anexos=True
                    )
                    
                    self.registrar_log(f"[WhatsApp] Sucesso para o pedido {num_pedido}")
                    resultados_zap.append((num_pedido, True, "Enviado com sucesso"))

                except Exception as e:
                    erro_msg = str(e)
                    self.registrar_log(f"[WhatsApp] FALHA no pedido {num_pedido}: {erro_msg}")
                    resultados_zap.append((num_pedido, False, erro_msg))

        self.root.after(0, lambda: self.exibir_relatorio_final(resultados_email, resultados_zap))
        self.root.after(0, lambda: self.btn_executar.config(state=tk.NORMAL, text="▶ EXECUTAR DISPAROS"))

    def exibir_relatorio_final(self, res_email, res_zap):
        sucessos = []
        falhas = []

        for ped, status, motivo in res_email:
            if status:
                sucesss_str = f"• E-mail — Pedido {ped}"
                if sucesss_str not in sucessos:
                    sucessos.append(sucesss_str)
            else:
                falhas.append(f"• E-mail — Pedido {ped}: {motivo}")

        for ped, status, motivo in res_zap:
            if status:
                sucesss_str = f"• WhatsApp — Pedido {ped}"
                if sucesss_str not in sucessos:
                    sucessos.append(sucesss_str)
            else:
                falhas.append(f"• WhatsApp — Pedido {ped}: {motivo}")

        relatorio = "RELATÓRIO DE PROCESSAMENTO DO LOTE\n" + "=" * 42 + "\n\n"

        relatorio += "✅ ENVIADOS COM SUCESSO:\n"
        if sucessos:
            relatorio += "\n".join(sucessos) + "\n"
        else:
            relatorio += "Nenhum envio realizado com sucesso.\n"

        relatorio += "\n" + "-" * 42 + "\n\n"

        relatorio += "❌ NÃO ENVIADOS:\n"
        if falhas:
            relatorio += "\n".join(falhas) + "\n"
        else:
            relatorio += "Nenhuma falha registrada.\n"

        messagebox.showinfo("Processamento Concluído", relatorio)


if __name__ == "__main__":
    root = tk.Tk()
    app = AppRemessa(root)
    root.mainloop()