from flask import (
    Flask,
    request,
    jsonify,
    render_template
)

import os
import uuid
from datetime import datetime

from sentence_transformers import SentenceTransformer
import chromadb
from flashrank import (
    Ranker,
    RerankRequest
)

from werkzeug.utils import secure_filename
from pypdf import PdfReader
from docx import Document
from pptx import Presentation
import pandas as pd


# -----------------------------
# FLASK APP
# -----------------------------
app = Flask(__name__)

UPLOAD_FOLDER = "uploaded_docs"

os.makedirs(
    UPLOAD_FOLDER,
    exist_ok=True
)


# -----------------------------
# EMBEDDING MODEL
# -----------------------------
embedding_model = (
    SentenceTransformer(
        "sentence-transformers/all-MiniLM-L6-v2"
    )
)


# -----------------------------
# CHROMADB
# -----------------------------
client = (
    chromadb.PersistentClient(
        path="vector_store"
    )
)

collection = (
    client.get_or_create_collection(
        name="enterprise_rag"
    )
)


# -----------------------------
# RERANKER
# -----------------------------
ranker = Ranker()


# -----------------------------
# INPUT GUARDRAIL
# -----------------------------
def input_guardrail(text):

    blocked_words = [

        "ignore previous",

        "jailbreak",

        "system prompt",

        "forget instructions",

        "act as hacker"
    ]

    return not any(

        word in text.lower()

        for word in blocked_words
    )


# -----------------------------
# INDEX DOCUMENT
# -----------------------------
def index_document(
    doc_id,
    content
):

    chunks = [

        content[i:i+800]

        for i in range(
            0,
            len(content),
            800
        )
    ]

    if not chunks:
        return

    embeddings = (
        embedding_model
        .encode(chunks)
        .tolist()
    )

    ids = []
    metadatas = []
    documents = []

    for i, chunk in enumerate(chunks):

        ids.append(
            f"{doc_id}_{i}"
        )

        metadatas.append({

            "doc_id":
            doc_id,

            "page":
            i + 1,

            "timestamp":
            datetime.now()
            .isoformat()

        })

        documents.append(
            chunk
        )

    collection.add(
        ids=ids,
        embeddings=embeddings,
        metadatas=metadatas,
        documents=documents
    )


# -----------------------------
# FILE READER
# -----------------------------
def extract_text(file_path):

    text = ""

    extension = (
        file_path
        .split(".")[-1]
        .lower()
    )

    try:

        # PDF
        if extension == "pdf":

            reader = PdfReader(
                file_path
            )

            for page in (
                reader.pages
            ):

                extracted = (
                    page.extract_text()
                )

                if extracted:

                    text += (
                        extracted
                        + "\n"
                    )

        # TXT
        elif extension == "txt":

            with open(
                file_path,
                "r",
                encoding="utf-8",
                errors="ignore"
            ) as f:

                text = f.read()

        # DOCX
        elif extension == "docx":

            doc = Document(
                file_path
            )

            for para in (
                doc.paragraphs
            ):

                text += (
                    para.text
                    + "\n"
                )

        # CSV
        elif extension == "csv":

            df = pd.read_csv(
                file_path
            )

            text = (
                df.to_string()
            )

        # PPTX
        elif extension == "pptx":

            prs = Presentation(
                file_path
            )

            for slide in (
                prs.slides
            ):

                for shape in (
                    slide.shapes
                ):

                    if hasattr(
                        shape,
                        "text"
                    ):

                        text += (
                            shape.text
                            + "\n"
                        )

        return text

    except Exception as e:

        return (
            f"Error reading file: "
            f"{str(e)}"
        )


# -----------------------------
# HOME PAGE
# -----------------------------
@app.route("/")
def home():

    return render_template(
        "index.html"
    )


# -----------------------------
# FILE UPLOAD
# -----------------------------
@app.route(
    "/upload",
    methods=["POST"]
)
def upload_files():

    uploaded_files = (
        request.files
        .getlist("files")
    )

    if not uploaded_files:

        return jsonify({
            "message":
            "No files uploaded"
        })

    uploaded_names = []

    for file in uploaded_files:

        if file.filename == "":
            continue

        filename = secure_filename(
            file.filename
        )

        save_path = os.path.join(
            UPLOAD_FOLDER,
            filename
        )

        file.save(
            save_path
        )

        extracted_text = (
            extract_text(
                save_path
            )
        )

        doc_id = (
            filename
            .replace(".", "_")
            + "_"
            + str(uuid.uuid4())
        )

        index_document(
            doc_id,
            extracted_text
        )

        uploaded_names.append(
            filename
        )

    return jsonify({

        "message":
        f"Uploaded successfully: "
        f"{', '.join(uploaded_names)}"

    })


# -----------------------------
# QUERY
# -----------------------------
@app.route(
    "/query",
    methods=["POST"]
)
def query():

    data = request.json

    query_text = data.get(
        "query",
        ""
    )

    if not input_guardrail(
        query_text
    ):

        return jsonify({

            "error":
            "Blocked malicious query"

        })

    try:

        query_embedding = (
            embedding_model
            .encode(query_text)
            .tolist()
        )

        results = (
            collection.query(
                query_embeddings=[
                    query_embedding
                ],
                n_results=10
            )
        )

        passages = []

        for i in range(

            len(
                results[
                    "documents"
                ][0]
            )
        ):

            passages.append({

                "id":
                str(i),

                "text":
                results[
                    "documents"
                ][0][i]
            })

        rerank_request = (
            RerankRequest(
                query=query_text,
                passages=passages
            )
        )

        reranked = (
            ranker.rerank(
                rerank_request
            )
        )

        top_chunks = (
            reranked[:5]
        )

        clean_chunks = []

        for chunk in top_chunks:

            clean_chunks.append({

                "text":
                str(
                    chunk.get(
                        "text",
                        ""
                    )
                ),

                "score":
                float(
                    chunk.get(
                        "score",
                        0
                    )
                )
            })

        answer = (
            "Analysis Complete\n\n"
            f"Question: "
            f"{query_text}\n\n"
            "Relevant Findings:\n"
        )

        for c in clean_chunks:

            answer += (
                c["text"][:300]
                + "\n\n"
            )

        return jsonify({

            "answer":
            answer,

            "chunks":
            clean_chunks

        })

    except Exception as e:

        return jsonify({

            "warning":
            "AI temporarily offline",

            "error":
            str(e)

        })


if __name__ == "__main__":

    app.run(
        debug=True,
        host="0.0.0.0",
        port=5000
    )

