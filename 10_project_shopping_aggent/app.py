import traceback
from pathlib import Path
from tempfile import TemporaryDirectory

import streamlit as st

from shopping_agent import agent

st.set_page_config(
    page_title="AI Shopping Assistant",
    page_icon="🛒",
    layout="centered",
    initial_sidebar_state="expanded",
)

st.title("🛒 AI Shopping Assistant")
st.caption(
    "Tell me what you want — I'll search, rate, and order the best match for you."
)

if "messages" not in st.session_state:
    st.session_state.messages = []


def ask_agent(user_message: str):
    return agent.invoke(
        {
            "messages": [
                *st.session_state.messages,
                {"role": "user", "content": user_message},
            ]
        }
    )


with st.sidebar:
    st.header("Shop by Image")
    st.caption(
        "Upload a photo of a product and I'll find similar items in our store."
    )

    uploaded_file = st.file_uploader(
        "Upload product image",
        type=["jpg", "jpeg", "png", "webp"],
    )

    find_by_image = False

    if uploaded_file is not None:
        st.image(uploaded_file, width="stretch")
        find_by_image = st.button(
            "Find similar products",
            width="stretch",
        )

for message in st.session_state.messages:
    with st.chat_message(message["role"]):
        st.markdown(message["content"].replace("$", r"\$"))

prompt = st.chat_input(
    "e.g. I want organic honey under $15 with 4+ rating"
)

if prompt or find_by_image:
    user_text = prompt
    spinner_text = "Thinking…"

    if find_by_image:
        user_text = f"Searching by image: **{uploaded_file.name}**"
        spinner_text = "Analyzing image and searching…"

    with st.chat_message("user"):
        st.markdown(user_text.replace("$", r"\$"))

    with st.chat_message("assistant"):
        try:
            with st.spinner(spinner_text):
                if find_by_image:
                    suffix = Path(uploaded_file.name).suffix.lower()

                    with TemporaryDirectory() as temp_dir:
                        image_path = Path(temp_dir) / f"product{suffix}"
                        image_path.write_bytes(uploaded_file.getvalue())

                        result = ask_agent(
                            f"I uploaded a product image at this local path: {image_path}\n"
                            "Use describe_product_image with this exact path, "
                            "then find similar products in the store. "
                            "This request is for browsing only."
                        )
                else:
                    result = ask_agent(prompt)

                last_message = result["messages"][-1]
                response = last_message.text.replace("`", "").strip()

        except Exception as error:
            st.error(f"Request failed ({type(error).__name__}).")

            body = getattr(error, "body", None)
            details = body.get("error", body) if isinstance(body, dict) else None

            if isinstance(details, dict) and details.get("message"):
                print("Groq error code:", details.get("code"), flush=True)
                print("Groq error message:", details["message"], flush=True)
            else:
                traceback.print_exc()

        else:
            if response:
                st.markdown(response.replace("$", r"\$"))
                st.session_state.messages.extend(
                    [
                        {"role": "user", "content": user_text},
                        {"role": "assistant", "content": response},
                    ]
                )
            else:
                reason = last_message.response_metadata.get(
                    "finish_reason", "unknown"
                )
                st.warning(
                    f"The agent returned no text. Finish reason: {reason}."
                )