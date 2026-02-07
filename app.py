import streamlit as st
from fpdf import FPDF
import json
import os
from datetime import datetime, timedelta
import pandas as pd

# --- CONFIGURAÇÕES DE ARQUIVO ---
DATA_FILE = "config_laser_final.json"

def carregar_dados():
    if os.path.exists(DATA_FILE):
        with open(DATA_FILE, "r") as f:
            data = json.load(f)
            if "produtos_cadastrados" not in data: data["produtos_cadastrados"] = {}
            for v in data.get("vendas", []):
                if "itens" not in v: v["itens"] = []
            return data
    return {"valor_hora": 80.0, "energia_hora": 5.0, "tubo_hora": 2.0, "materiais": {}, "vendas": [], "produtos_cadastrados": {}}

def salvar_dados(dados):
    with open(DATA_FILE, "w") as f:
        json.dump(dados, f)

if 'dados' not in st.session_state: st.session_state.dados = carregar_dados()
if 'carrinho' not in st.session_state: st.session_state.carrinho = []
if 'insumos_do_produto' not in st.session_state: st.session_state.insumos_do_produto = []

st.set_page_config(page_title="LaserMaster Pro", layout="wide")
st.markdown("<style>.stApp { background-color: #ffffff; color: #31333F; } .custo-box { background-color: #f8f9fa; padding: 20px; border-radius: 10px; border: 1px solid #dee2e6; margin-bottom: 20px; }</style>", unsafe_allow_html=True)

def gerar_pdf_premium(dados, itens):
    pdf = FPDF()
    pdf.add_page()
    pdf.set_font("Arial", 'B', 18); pdf.cell(0, 15, "ORCAMENTO PROFISSIONAL", ln=True, align='C')
    pdf.set_font("Arial", size=10); pdf.ln(5)
    pdf.cell(0, 7, f"Cliente: {dados['cliente']}", ln=True)
    if dados['fone']: pdf.cell(0, 7, f"Telefone: {dados['fone']}", ln=True)
    pdf.cell(0, 7, f"Data: {dados['data']} | Validade: {dados['validade']}", ln=True); pdf.ln(10)
    pdf.set_fill_color(240, 240, 240); pdf.set_font("Arial", 'B', 11)
    pdf.cell(130, 10, " Produto", 1, 0, 'L', True); pdf.cell(30, 10, " Qtd", 1, 0, 'C', True); pdf.cell(30, 10, " Total", 1, 1, 'C', True)
    pdf.set_font("Arial", size=10)
    for p in itens:
        pdf.cell(130, 10, f" {p['nome']}", 1); pdf.cell(30, 10, f" {p['qtd']}", 1, 0, 'C'); pdf.cell(30, 10, f" R$ {p['total_item']:.2f}", 1, 1, 'C')
    pdf.ln(10); pdf.set_font("Arial", 'B', 14); pdf.cell(0, 10, f"VALOR TOTAL: R$ {dados['total']:.2f}", ln=True, align='R')
    return pdf.output(dest='S').encode('latin-1', 'ignore')

st.title("💎 LaserMaster Pro")
st.write("---")
tab1, tab2, tab3, tab4, tab_cat, tab5 = st.tabs(["📋 Criar Orçamento", "💰 Controle de Caixa", "📈 Lucratividade", "📦 Meus Insumos", "🏷️ Catálogo", "⚙️ Configurações"])

# --- TAB 1: ORÇAMENTO ---
with tab1:
    col_cli, col_prod = st.columns([1, 1.5])
    with col_cli:
        st.markdown('<div class="custo-box">', unsafe_allow_html=True)
        st.subheader("👤 Dados do Cliente")
        cli = st.text_input("Nome do Cliente"); fone = st.text_input("Telefone")
        st.markdown('</div>', unsafe_allow_html=True)
    
    with col_prod:
        st.markdown('<div class="custo-box">', unsafe_allow_html=True)
        st.subheader("🛠️ Adicionar Produto")
        tipo_insercao = st.radio("Como deseja adicionar?", ["Produto Cadastrado", "Calcular na Hora"], horizontal=True)
        
        custo_unitario = 0.0
        nome_final = ""
        salvar_no_catalogo = False
        
        if tipo_insercao == "Produto Cadastrado":
            if st.session_state.dados["produtos_cadastrados"]:
                nome_final = st.selectbox("Selecione o Produto", list(st.session_state.dados["produtos_cadastrados"].keys()))
                custo_unitario = st.session_state.dados["produtos_cadastrados"][nome_final]
                st.info(f"Custo base: R$ {custo_unitario:.2f}")
            else: st.warning("Nenhum produto no catálogo.")
        else:
            nome_final = st.text_input("Nome do Novo Produto")
            col_m1, col_m2 = st.columns(2)
            with col_m1:
                if st.session_state.dados["materiais"]:
                    sel_m = st.selectbox("Material", list(st.session_state.dados["materiais"].keys()))
                    area_i = st.number_input("Área (m²)", min_value=0.0, format="%.4f")
                    tempo_i = st.number_input("Tempo Laser (min)", min_value=0)
                    if st.button("➕ Somar Corte"):
                        c_op_min = (st.session_state.dados["valor_hora"] + st.session_state.dados["energia_hora"] + st.session_state.dados["tubo_hora"]) / 60
                        custo_m = (area_i * st.session_state.dados["materiais"][sel_m]) + (tempo_i * c_op_min)
                        st.session_state.insumos_do_produto.append({"nome": f"{sel_m}", "valor": custo_m})
            with col_m2:
                ex_n = st.text_input("Extra"); ex_v = st.number_input("Valor R$", min_value=0.0)
                if st.button("➕ Somar Extra"): st.session_state.insumos_do_produto.append({"nome": ex_n, "valor": ex_v})
            custo_unitario = sum(item['valor'] for item in st.session_state.insumos_do_produto)
            salvar_no_catalogo = st.checkbox("💾 Salvar este novo produto no catálogo")

        p_qtd = st.number_input("Quantidade", min_value=1, value=1)
        markup = st.slider("Margem de Lucro (%)", 0, 500, 100)
        venda_sugerida = custo_unitario * (1 + markup/100)
        st.metric("Venda Unitária", f"R$ {venda_sugerida:.2f}")

        if st.button("🛒 ADICIONAR AO ORÇAMENTO"):
            if nome_final and custo_unitario > 0:
                if salvar_no_catalogo:
                    st.session_state.dados["produtos_cadastrados"][nome_final] = custo_unitario
                    salvar_dados(st.session_state.dados)
                st.session_state.carrinho.append({"nome": nome_final, "qtd": p_qtd, "custo_total": custo_unitario * p_qtd, "unitario": venda_sugerida, "total_item": venda_sugerida * p_qtd})
                st.session_state.insumos_do_produto = []; st.rerun()
        st.markdown('</div>', unsafe_allow_html=True)

    if st.session_state.carrinho:
        st.subheader("📋 Resumo")
        st.table(pd.DataFrame(st.session_state.carrinho)[['nome', 'qtd', 'unitario', 'total_item']])
        total_orc = sum(p['total_item'] for p in st.session_state.carrinho)
        custo_total_v = sum(p['custo_total'] for p in st.session_state.carrinho)
        c_b1, c_b2, c_b3 = st.columns(3)
        if c_b1.button("🗑️ Limpar"): st.session_state.carrinho = []; st.rerun()
        if c_b2.button("✅ SALVAR NO CAIXA"):
            venda = {"cliente": cli, "total": total_orc, "custo": custo_total_v, "lucro": total_orc - custo_total_v, "status": "Pendente", "data": datetime.now().strftime("%d/%m/%Y %H:%M"), "itens": list(st.session_state.carrinho)}
            st.session_state.dados["vendas"].append(venda); salvar_dados(st.session_state.dados); st.session_state.carrinho = []; st.success("Salvo!")
        if c_b3.button("🚀 GERAR PDF"):
            d_pdf = {"cliente": cli, "fone": fone, "total": total_orc, "data": datetime.now().strftime("%d/%m/%Y"), "validade": (datetime.now() + timedelta(days=7)).strftime("%d/%m/%Y")}
            p_bytes = gerar_pdf_premium(d_pdf, st.session_state.carrinho); st.download_button("📥 Baixar PDF", p_bytes, f"Orcamento_{cli}.pdf", "application/pdf")

# --- TAB 2: CONTROLE DE CAIXA ---
with tab2:
    st.header("💰 Controle de Pagamentos")
    col_p1, col_p2 = st.columns(2)
    with col_p1:
        st.subheader("🔴 Pendentes")
        for i, v in enumerate(st.session_state.dados["vendas"]):
            if v["status"] == "Pendente":
                with st.expander(f"{v['cliente']} - R$ {v['total']:.2f}"):
                    for item in v.get("itens", []): st.write(f"- {item['nome']} (x{item['qtd']})")
                    if st.button("Pagar", key=f"pay_{i}"):
                        st.session_state.dados["vendas"][i]["status"] = "Pago"
                        salvar_dados(st.session_state.dados); st.rerun()
    with col_p2:
        st.subheader("🟢 Pagos")
        for i, v in enumerate(st.session_state.dados["vendas"]):
            if v["status"] == "Pago":
                with st.expander(f"{v['cliente']} - R$ {v['total']:.2f}"):
                    for item in v.get("itens", []): st.write(f"- {item['nome']} (x{item['qtd']})")
                    if st.button("Estornar", key=f"rev_{i}"):
                        st.session_state.dados["vendas"][i]["status"] = "Pendente"
                        salvar_dados(st.session_state.dados); st.rerun()

# --- TAB 3: LUCRATIVIDADE ---
with tab3:
    st.header("📈 Dashboard")
    if st.session_state.dados["vendas"]:
        df = pd.DataFrame(st.session_state.dados["vendas"])
        df['data_dt'] = pd.to_datetime(df['data'], dayfirst=True, errors='coerce')
        filtro_tipo = st.radio("Filtro:", ["Tudo", "Hoje", "Últimos 7 Dias", "Por Mês Específico"], horizontal=True)
        hoje = datetime.now().date()
        if filtro_tipo == "Hoje": df_f = df[df['data_dt'].dt.date == hoje]
        elif filtro_tipo == "Últimos 7 Dias": df_f = df[df['data_dt'].dt.date > (hoje - timedelta(days=7))]
        elif filtro_tipo == "Por Mês Específico":
            meses = ["Janeiro", "Fevereiro", "Março", "Abril", "Maio", "Junho", "Julho", "Agosto", "Setembro", "Outubro", "Novembro", "Dezembro"]
            m_sel = st.selectbox("Mês:", meses, index=hoje.month - 1)
            df_f = df[df['data_dt'].dt.month == meses.index(m_sel) + 1]
        else: df_f = df
        c_r1, c_r2 = st.columns([1, 2])
        c_r1.metric("Faturamento", f"R$ {df_f['total'].sum():.2f}")
        c_r1.metric("Lucro", f"R$ {df_f['lucro'].sum():.2f}")
        with c_r2:
            if not df_f.empty: st.bar_chart(df_f.groupby('cliente')[['custo', 'lucro']].sum())
    else: st.info("Sem vendas.")

# --- TAB INSUMOS ---
with tab4:
    st.header("📦 Materiais")
    n_m = st.text_input("Material"); p_m = st.number_input("Preço m²", min_value=0.0)
    if st.button("Salvar Material"): st.session_state.dados["materiais"][n_m] = p_m; salvar_dados(st.session_state.dados); st.rerun()
    for m, p in list(st.session_state.dados["materiais"].items()):
        c_m1, c_m2, c_m3 = st.columns([3, 2, 1]); c_m1.write(m); c_m2.write(f"R$ {p:.2f}")
        if c_m3.button("X", key=f"d_m_{m}"): del st.session_state.dados["materiais"][m]; salvar_dados(st.session_state.dados); st.rerun()

# --- TAB: CATÁLOGO DE PRODUTOS ---
with tab_cat:
    st.header("🏷️ Cadastro de Produtos")
    col_c1, col_c2 = st.columns(2)
    with col_c1:
        nome_p = st.text_input("Nome do Produto"); valor_p = st.number_input("Custo de Produção (R$)", min_value=0.0)
        if st.button("💾 Cadastrar"):
            if nome_p:
                st.session_state.dados["produtos_cadastrados"][nome_p] = valor_p
                salvar_dados(st.session_state.dados); st.success("Cadastrado!"); st.rerun()
    with col_c2:
        for p, v in list(st.session_state.dados["produtos_cadastrados"].items()):
            cc1, cc2, cc3 = st.columns([3, 2, 1])
            cc1.write(p); cc2.write(f"R$ {v:.2f}")
            if cc3.button("Excluir", key=f"d_p_{p}"): del st.session_state.dados["produtos_cadastrados"][p]; salvar_dados(st.session_state.dados); st.rerun()

with tab5:
    st.header("⚙️ Configurações Fixas")
    cf1, cf2, cf3 = st.columns(3)
    st.session_state.dados["valor_hora"] = cf1.number_input("Sua Hora", value=st.session_state.dados["valor_hora"])
    st.session_state.dados["energia_hora"] = cf2.number_input("Energia/H", value=st.session_state.dados["energia_hora"])
    st.session_state.dados["tubo_hora"] = cf3.number_input("Tubo/H", value=st.session_state.dados["tubo_hora"])
    if st.button("Salvar Tudo"): salvar_dados(st.session_state.dados); st.success("Salvo!")