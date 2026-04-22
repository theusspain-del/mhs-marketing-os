import streamlit as st
from orchestrator.orchestrator import MasterOrchestrator
from schemas.task_envelope import TaskType

st.set_page_config(page_title="MHS Marketing OS", layout="wide")
st.title("MHS Marketing OS")

if "messages" not in st.session_state:
    st.session_state.messages = []

if not st.session_state.messages:
    with st.chat_message("assistant"):
        st.markdown("Você está falando com o time de marketing da MHS. Descreva o que você quer criar.")

for msg in st.session_state.messages:
    with st.chat_message(msg["role"]):
        if msg["role"] == "assistant":
            parts = msg["content"].split("\n\n")
            with st.container(border=True):
                st.markdown("<div style='padding: 10px 6px;'>", unsafe_allow_html=True)
                if parts:
                    st.markdown(f"""
                    <div style="margin-bottom: 12px;">
                        <h3>{parts[0]}</h3>
                    </div>
                    """, unsafe_allow_html=True)
                    for part in parts[1:]:
                        st.markdown(f"""
                        <div style="
                            padding: 12px 0;
                            border-top: 1px solid #e5e5e5;
                            margin-top: 12px;
                            line-height: 1.5;
                        ">
                        {part}
                        </div>
                        """, unsafe_allow_html=True)
                st.markdown("</div>", unsafe_allow_html=True)
        else:
            st.markdown(msg["content"])

user_input = st.chat_input("Digite sua solicitação de marketing...")

st.caption("Exemplos: 'Criar carrossel sobre redução de custos na importação' | 'Post LinkedIn sobre auditoria na China' | 'Proposta comercial para importação B2B'")

if user_input:
    st.session_state.messages.append({"role": "user", "content": user_input})
    with st.chat_message("user"):
        st.markdown(user_input)
    
    with st.chat_message("assistant"):
        st.write("🔎 Time MHS analisando estratégia...")
        with st.spinner("Gerando conteúdo..."):
            orch = MasterOrchestrator()
            result = orch.run(
                user_request=user_input,
                content="",
                task_type=TaskType.INSTAGRAM_CAMPAIGN
            )
            response = result.content
            
            st.session_state.messages.append({"role": "assistant", "content": response})
            st.rerun()
